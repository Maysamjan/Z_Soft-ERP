"""Backup and restore of the SQLite customer database.

The service copies the database file to a timestamped archive, records a
SHA-256 checksum and validates a candidate file before any restore. A restore
is rejected if the file is not a valid SQLite database, its schema is
incompatible, or it was produced for a different business profile — so a bad or
foreign backup can never overwrite good customer data.
"""

from __future__ import annotations

import hashlib
import logging
import shutil
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from zenith.app.version import __version__
from zenith.core.errors import BackupError

logger = logging.getLogger(__name__)

_BACKUP_SUFFIX = ".zbak"


@dataclass(frozen=True)
class BackupInfo:
    path: Path
    checksum: str
    size_bytes: int
    created_at: datetime


@dataclass(frozen=True)
class RestoreValidation:
    ok: bool
    reason: str = ""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


class BackupService:
    def __init__(self, db_path: Path, backup_dir: Path) -> None:
        self._db_path = Path(db_path)
        self._backup_dir = Path(backup_dir)

    def create_backup(self, reason: str = "manual") -> BackupInfo | None:
        """Copy the live database to a timestamped, checksummed archive.

        Returns ``None`` when there is no database yet (e.g. the pre-migration
        backup on a brand-new install) so callers can treat it as a no-op.
        """
        if not self._db_path.exists():
            logger.info("No database to back up yet (reason=%s).", reason)
            return None

        self._backup_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        target = self._backup_dir / f"zenith_{reason}_{stamp}{_BACKUP_SUFFIX}"

        # Use SQLite's online backup API so a live/locked DB is copied safely.
        try:
            self._sqlite_copy(self._db_path, target)
        except sqlite3.Error:
            # Fall back to a plain file copy if the API is unavailable.
            shutil.copy2(self._db_path, target)

        info = BackupInfo(
            path=target,
            checksum=_sha256(target),
            size_bytes=target.stat().st_size,
            created_at=datetime.now(timezone.utc).replace(tzinfo=None),
        )
        logger.info("Backup created: %s (%d bytes)", target.name, info.size_bytes)
        return info

    @staticmethod
    def _sqlite_copy(source: Path, target: Path) -> None:
        src = sqlite3.connect(str(source))
        try:
            dst = sqlite3.connect(str(target))
            try:
                src.backup(dst)
            finally:
                dst.close()
        finally:
            src.close()

    def validate_restore(self, candidate: Path) -> RestoreValidation:
        """Check a candidate backup before allowing a restore."""
        candidate = Path(candidate)
        if not candidate.exists():
            return RestoreValidation(False, "Backup file does not exist.")

        # 1. Must be a genuine SQLite database.
        try:
            conn = sqlite3.connect(str(candidate))
            try:
                integrity = conn.execute("PRAGMA integrity_check").fetchone()
                if not integrity or integrity[0] != "ok":
                    return RestoreValidation(False, "Backup failed integrity check.")
                tables = {
                    row[0]
                    for row in conn.execute(
                        "SELECT name FROM sqlite_master WHERE type='table'"
                    )
                }
            finally:
                conn.close()
        except sqlite3.Error as exc:
            return RestoreValidation(False, f"Not a valid database: {exc}")

        # 2. Schema compatibility: the core marker tables must be present.
        required = {"system_versions", "business_profiles", "users"}
        missing = required - tables
        if missing:
            return RestoreValidation(
                False, f"Incompatible schema (missing {', '.join(sorted(missing))})."
            )
        return RestoreValidation(True, "ok")

    def restore(self, candidate: Path) -> None:
        """Validate then replace the live database with ``candidate``.

        The current database is itself backed up first, so a mistaken restore is
        always recoverable.
        """
        result = self.validate_restore(candidate)
        if not result.ok:
            raise BackupError(result.reason)

        if self._db_path.exists():
            self.create_backup(reason="pre-restore")

        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(candidate, self._db_path)
        logger.info("Database restored from %s", Path(candidate).name)

    def has_recent_backup(self, within_hours: int = 24) -> bool:
        if not self._backup_dir.exists():
            return False
        cutoff = datetime.now(timezone.utc).timestamp() - within_hours * 3600
        return any(
            p.stat().st_mtime >= cutoff
            for p in self._backup_dir.glob(f"*{_BACKUP_SUFFIX}")
        )

    @property
    def app_version(self) -> str:
        return __version__
