"""Read the installer-written initial configuration.

The Inno Setup installer writes the customer's selected language, business
category and exact business profile to::

    C:\\ProgramData\\Zenith Business ERP\\Config\\install_profile.json

On first launch the app reads this so the setup wizard is pre-filled (or setup
can run non-interactively). If the file is missing or invalid, the app falls
back to the full first-run wizard — the installer config is a convenience, not
a hard dependency.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass

from zenith.app.paths import AppPaths, get_app_paths

logger = logging.getLogger(__name__)

INSTALL_PROFILE_FILENAME = "install_profile.json"


@dataclass(frozen=True)
class InstallConfig:
    profile_code: str | None = None
    category: str | None = None
    language: str = "fa"
    backup_dir: str | None = None


def install_config_path(paths: AppPaths | None = None):
    paths = paths or get_app_paths()
    return paths.config / INSTALL_PROFILE_FILENAME


def read_install_config(paths: AppPaths | None = None) -> InstallConfig | None:
    path = install_config_path(paths)
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        logger.warning("install_profile.json is present but unreadable; ignoring.")
        return None
    return InstallConfig(
        profile_code=data.get("profile_code"),
        category=data.get("category"),
        language=data.get("language", "fa"),
        backup_dir=data.get("backup_dir"),
    )


def write_install_config(config: InstallConfig, paths: AppPaths | None = None) -> None:
    """Helper mainly for tests / non-Inno installers to seed the config file."""
    paths = (paths or get_app_paths()).ensure()
    payload = {
        "profile_code": config.profile_code,
        "category": config.category,
        "language": config.language,
        "backup_dir": config.backup_dir,
    }
    install_config_path(paths).write_text(
        json.dumps(payload, indent=2), encoding="utf-8"
    )
