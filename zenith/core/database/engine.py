"""Engine and session management.

A thin :class:`Database` wrapper owns the SQLAlchemy engine and a session
factory. It is deliberately free of business logic so that switching the
connection URL from SQLite to PostgreSQL / SQL Server later requires no changes
to services or repositories.
"""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker


def _sqlite_url(db_path: Path) -> str:
    return f"sqlite:///{db_path.as_posix()}"


def make_engine(url_or_path: str | Path, *, echo: bool = False) -> Engine:
    """Create an engine from either a SQLAlchemy URL or a SQLite file path."""
    if isinstance(url_or_path, Path) or "://" not in str(url_or_path):
        url = _sqlite_url(Path(url_or_path))
    else:
        url = str(url_or_path)

    engine = create_engine(url, echo=echo, future=True)

    if engine.dialect.name == "sqlite":

        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_conn, _record):  # noqa: ANN001
            cursor = dbapi_conn.cursor()
            # Enforce foreign keys (off by default in SQLite) and use a
            # write-ahead log for better concurrency / crash safety.
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.close()

    return engine


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False, future=True)


class Database:
    """Owns an engine + session factory and hands out sessions."""

    def __init__(self, url_or_path: str | Path, *, echo: bool = False) -> None:
        self.engine = make_engine(url_or_path, echo=echo)
        self.session_factory = make_session_factory(self.engine)

    def session(self) -> Session:
        return self.session_factory()

    @contextmanager
    def unit_of_work(self) -> Iterator[Session]:
        """Transactional scope: commit on success, roll back on any error.

        This is the single place financial posting flows through, guaranteeing
        atomic sales / purchases / payments and automatic rollback on failure.
        """
        session = self.session_factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def dispose(self) -> None:
        self.engine.dispose()
