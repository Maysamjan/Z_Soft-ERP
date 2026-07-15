"""A small, reliable migration engine.

Design goals (from the requirements):

* run each migration exactly once (tracked in ``migration_history``);
* deterministic order (by group then version);
* wrap each migration in a transaction and roll back on failure;
* record the execution result (success + message);
* take an automatic backup *before* applying anything;
* never destroy customer data.

Migrations are ordinary Python callables that receive a SQLAlchemy
:class:`~sqlalchemy.orm.Session`. This keeps them database-agnostic (the same
migration runs on SQLite today and PostgreSQL later) instead of embedding
SQLite-specific SQL. Reference ``.sql`` files are shipped under ``migrations/``
for operators who prefer to read the raw schema.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable, Iterable, Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from zenith.core.database.engine import Database
from zenith.core.errors import MigrationError
from zenith.core.models.system import MigrationHistory

logger = logging.getLogger(__name__)

MigrationFn = Callable[[Session], None]


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


@dataclass(frozen=True)
class Migration:
    group_name: str
    version: str
    name: str
    up: MigrationFn

    @property
    def sort_key(self) -> tuple[str, tuple[int, ...]]:
        # Version strings like "001" or "1.2.0" sort numerically part-wise.
        parts = tuple(int(p) for p in self.version.replace("_", ".").split(".") if p.isdigit())
        return (self.group_name, parts or (0,))


class MigrationRunner:
    """Applies pending migrations against a :class:`Database`."""

    def __init__(
        self,
        database: Database,
        *,
        backup_hook: Callable[[str], None] | None = None,
    ) -> None:
        self._db = database
        self._backup_hook = backup_hook

    # -- introspection ---------------------------------------------------
    def _ensure_history_table(self) -> None:
        # migration_history itself must exist before we can query it.
        MigrationHistory.__table__.create(bind=self._db.engine, checkfirst=True)

    def applied_versions(self, group_name: str) -> set[str]:
        self._ensure_history_table()
        with self._db.session() as session:
            rows = session.execute(
                select(MigrationHistory.version).where(
                    MigrationHistory.group_name == group_name,
                    MigrationHistory.success.is_(True),
                )
            ).scalars()
            return set(rows)

    def pending(self, migrations: Iterable[Migration]) -> list[Migration]:
        by_group: dict[str, set[str]] = {}
        pending: list[Migration] = []
        for mig in sorted(migrations, key=lambda m: m.sort_key):
            done = by_group.setdefault(mig.group_name, self.applied_versions(mig.group_name))
            if mig.version not in done:
                pending.append(mig)
        return pending

    # -- execution -------------------------------------------------------
    def run(
        self,
        migrations: Sequence[Migration],
        *,
        backup_reason: str = "pre-migration",
    ) -> list[Migration]:
        """Apply all pending migrations. Returns the list actually applied."""
        self._ensure_history_table()
        pending = self.pending(migrations)
        if not pending:
            logger.info("No pending migrations.")
            return []

        # Automatic backup before touching the schema. A missing DB file (fresh
        # install) simply has nothing to back up, which the hook tolerates.
        if self._backup_hook is not None:
            try:
                self._backup_hook(backup_reason)
            except Exception:  # pragma: no cover - backup must not block install
                logger.warning("Pre-migration backup hook failed", exc_info=True)

        applied: list[Migration] = []
        for mig in pending:
            self._apply_one(mig)
            applied.append(mig)
        logger.info("Applied %d migration(s).", len(applied))
        return applied

    def _apply_one(self, mig: Migration) -> None:
        logger.info("Applying migration %s/%s - %s", mig.group_name, mig.version, mig.name)
        try:
            with self._db.unit_of_work() as session:
                mig.up(session)
                session.add(
                    MigrationHistory(
                        group_name=mig.group_name,
                        version=mig.version,
                        name=mig.name,
                        applied_at=_now(),
                        success=True,
                        message="ok",
                    )
                )
        except Exception as exc:  # rollback already happened in unit_of_work
            # The whole transaction (schema change + history row) rolled back, so
            # no success row exists and the migration is retried next run. We log
            # the failure rather than persist it, to avoid a unique-key clash on
            # retry.
            logger.error(
                "Migration %s/%s failed and was rolled back: %s",
                mig.group_name,
                mig.version,
                exc,
            )
            raise MigrationError(
                f"Migration {mig.group_name}/{mig.version} failed: {exc}"
            ) from exc
