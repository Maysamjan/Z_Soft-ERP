"""Pydantic models describing a business profile definition.

A profile is pure data (loaded from ``profiles/<CODE>/profile.json`` plus
optional sidecar files). Nothing about a profile is hard-coded in Python, which
is what lets a new business type be added without touching the core.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class MenuItem(BaseModel):
    key: str
    label: str
    label_fa: str | None = None
    module: str | None = None
    icon: str | None = None
    order: int = 100
    children: list["MenuItem"] = Field(default_factory=list)


class ProfileDefinition(BaseModel):
    profile_code: str
    display_name: str
    display_name_fa: str | None = None
    category: str
    version: str = "1.0.0"

    enabled_modules: list[str] = Field(default_factory=list)
    default_units: list[str] = Field(default_factory=list)
    default_roles: list[str] = Field(default_factory=list)
    database_migrations: list[str] = Field(default_factory=list)

    # Presentation / behaviour.
    dashboard: str = "generic"
    menus: list[MenuItem] = Field(default_factory=list)
    default_settings: dict[str, object] = Field(default_factory=dict)
    terminology: dict[str, str] = Field(default_factory=dict)
    reports: list[str] = Field(default_factory=list)
    print_templates: list[str] = Field(default_factory=list)
    seed_data: dict[str, object] = Field(default_factory=dict)

    def has_module(self, module_code: str) -> bool:
        return module_code in self.enabled_modules


MenuItem.model_rebuild()
