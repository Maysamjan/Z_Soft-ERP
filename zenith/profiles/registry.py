"""Profile registry.

A thin caching layer over :class:`ProfileLoader` that groups profiles by
category for the setup wizard and answers "is this a known profile?".
"""

from __future__ import annotations

from functools import lru_cache

from zenith.core.errors import ConfigurationError
from zenith.profiles.loader import ProfileLoader
from zenith.profiles.models import ProfileDefinition


class ProfileRegistry:
    def __init__(self, loader: ProfileLoader | None = None) -> None:
        self._loader = loader or ProfileLoader()
        self._cache: dict[str, ProfileDefinition] = {}

    def codes(self) -> list[str]:
        return self._loader.available_codes()

    def get(self, profile_code: str) -> ProfileDefinition:
        if profile_code not in self._cache:
            self._cache[profile_code] = self._loader.load(profile_code)
        return self._cache[profile_code]

    def exists(self, profile_code: str) -> bool:
        return profile_code in set(self.codes())

    def require(self, profile_code: str) -> ProfileDefinition:
        if not self.exists(profile_code):
            raise ConfigurationError(f"Profile '{profile_code}' is not registered.")
        return self.get(profile_code)

    def by_category(self) -> dict[str, list[ProfileDefinition]]:
        grouped: dict[str, list[ProfileDefinition]] = {}
        for code in self.codes():
            definition = self.get(code)
            grouped.setdefault(definition.category, []).append(definition)
        for items in grouped.values():
            items.sort(key=lambda d: d.display_name)
        return grouped


@lru_cache(maxsize=1)
def get_registry() -> ProfileRegistry:
    """Process-wide default registry (backed by the bundled profiles dir)."""
    return ProfileRegistry()
