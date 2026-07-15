"""Filesystem layout for Zenith Business ERP.

Customer data is deliberately kept OUT of the installation directory
(``Program Files``). On Windows everything writable lives under::

    C:\\ProgramData\\Zenith Business ERP\\

so that updating or uninstalling the application never touches the database,
attachments, backups or licence. On non-Windows platforms (developer machines,
CI) a platform-appropriate location is used, and the ``ZENITH_DATA_DIR``
environment variable always wins so tests can redirect everything to a temp
directory.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

from zenith.app.version import APP_NAME

_ENV_OVERRIDE = "ZENITH_DATA_DIR"


def _default_base_dir() -> Path:
    """Return the writable base directory for the current platform."""
    override = os.environ.get(_ENV_OVERRIDE)
    if override:
        return Path(override).expanduser().resolve()

    if sys.platform.startswith("win"):
        program_data = os.environ.get("PROGRAMDATA", r"C:\ProgramData")
        return Path(program_data) / APP_NAME

    # macOS / Linux developer & CI fallback.
    xdg = os.environ.get("XDG_DATA_HOME")
    root = Path(xdg) if xdg else Path.home() / ".local" / "share"
    return root / "zenith-business-erp"


@dataclass(frozen=True)
class AppPaths:
    """Resolved application paths. Directories are created on demand."""

    base: Path

    @property
    def data(self) -> Path:
        return self.base / "Data"

    @property
    def backups(self) -> Path:
        return self.base / "Backups"

    @property
    def attachments(self) -> Path:
        return self.base / "Attachments"

    @property
    def logs(self) -> Path:
        return self.base / "Logs"

    @property
    def config(self) -> Path:
        return self.base / "Config"

    @property
    def license(self) -> Path:
        return self.base / "License"

    @property
    def database_file(self) -> Path:
        return self.data / "zenith_business.db"

    @property
    def setup_state_file(self) -> Path:
        """Marker written once first-run setup has completed successfully."""
        return self.config / "setup_state.json"

    def ensure(self) -> "AppPaths":
        """Create every managed directory. Idempotent."""
        for directory in (
            self.data,
            self.backups,
            self.attachments,
            self.logs,
            self.config,
            self.license,
        ):
            directory.mkdir(parents=True, exist_ok=True)
        return self


def get_app_paths(base: Path | str | None = None) -> AppPaths:
    """Factory for :class:`AppPaths`.

    ``base`` lets callers (mainly tests) pin an explicit location; otherwise the
    platform default (respecting ``ZENITH_DATA_DIR``) is used.
    """
    resolved = Path(base).expanduser().resolve() if base else _default_base_dir()
    return AppPaths(base=resolved)


# The repository root, used to locate bundled (read-only) resources such as the
# profile definitions and migration files. When frozen by PyInstaller these live
# next to the executable via ``sys._MEIPASS``.
def resource_root() -> Path:
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        return Path(meipass)
    # zenith/app/paths.py -> repo root is two parents up from the package.
    return Path(__file__).resolve().parents[2]


def profiles_dir() -> Path:
    return resource_root() / "profiles"


def migrations_dir() -> Path:
    return resource_root() / "migrations"
