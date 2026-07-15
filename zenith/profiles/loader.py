"""Loads profile definitions from disk.

Each profile lives in ``profiles/<CODE>/``. ``profile.json`` is the primary
document; optional sidecar files (``menus.json``, ``permissions.json``,
``default_settings.json``, ``seed_data.json``, ...) are merged in when present,
so a profile can be split across files or kept in a single JSON.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

from zenith.app.paths import profiles_dir
from zenith.core.errors import ConfigurationError
from zenith.profiles.models import ProfileDefinition

logger = logging.getLogger(__name__)

_SIDECARS = {
    "menus": "menus.json",
    "default_settings": "default_settings.json",
    "seed_data": "seed_data.json",
    "reports": "reports.json",
    "print_templates": "print_templates.json",
}


class ProfileLoader:
    def __init__(self, base_dir: Path | None = None) -> None:
        self._base = Path(base_dir) if base_dir else profiles_dir()

    @property
    def base_dir(self) -> Path:
        return self._base

    def available_codes(self) -> list[str]:
        if not self._base.exists():
            return []
        return sorted(
            p.name
            for p in self._base.iterdir()
            if p.is_dir() and (p / "profile.json").exists()
        )

    def _read_json(self, path: Path) -> dict:
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ConfigurationError(f"Cannot read {path}: {exc}") from exc

    def load(self, profile_code: str) -> ProfileDefinition:
        folder = self._base / profile_code
        main = folder / "profile.json"
        if not main.exists():
            raise ConfigurationError(f"Unknown profile '{profile_code}' ({main} missing).")

        data = self._read_json(main)

        # Merge optional sidecar files (they win over inline keys only if the
        # inline key is absent).
        for field, filename in _SIDECARS.items():
            sidecar = folder / filename
            if sidecar.exists() and field not in data:
                data[field] = self._read_json(sidecar)

        try:
            return ProfileDefinition.model_validate(data)
        except Exception as exc:  # pydantic ValidationError
            raise ConfigurationError(
                f"Invalid profile definition '{profile_code}': {exc}"
            ) from exc

    def load_all(self) -> dict[str, ProfileDefinition]:
        return {code: self.load(code) for code in self.available_codes()}
