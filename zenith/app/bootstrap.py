"""Application bootstrap and dependency wiring.

Builds an :class:`ApplicationContext` that the UI (or a headless caller) uses to
reach the database, the active business profile, the enabled module registry
and the translator. This is the composition root — services are created here,
not inside PyQt button handlers.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from sqlalchemy import select

from zenith.app.paths import AppPaths, get_app_paths
from zenith.core.authorization.security_context import SecurityContext
from zenith.core.config import configure_logging
from zenith.core.database.engine import Database
from zenith.core.localization import Translator
from zenith.core.models.system import BusinessProfileRow
from zenith.modules.module_registry import ModuleRegistry
from zenith.profiles.models import ProfileDefinition
from zenith.profiles.registry import ProfileRegistry
from zenith.setup import is_setup_complete

logger = logging.getLogger(__name__)


@dataclass
class ApplicationContext:
    paths: AppPaths
    database: Database
    profile: ProfileDefinition
    modules: ModuleRegistry
    translator: Translator
    security: SecurityContext | None = None

    @property
    def is_authenticated(self) -> bool:
        return self.security is not None


def active_profile_code(database: Database) -> str | None:
    with database.session() as session:
        row = session.execute(
            select(BusinessProfileRow).where(BusinessProfileRow.is_active.is_(True))
        ).scalars().first()
        return row.profile_code if row else None


def bootstrap(paths: AppPaths | None = None) -> ApplicationContext | None:
    """Prepare the runtime. Returns ``None`` when first-run setup is required."""
    paths = (paths or get_app_paths()).ensure()
    configure_logging(paths.logs)

    if not is_setup_complete(paths):
        logger.info("Setup not complete; first-run wizard required.")
        return None

    database = Database(paths.database_file)
    code = active_profile_code(database)
    if code is None:
        logger.warning("No active profile found even though setup is marked complete.")
        return None

    profile = ProfileRegistry().require(code)
    modules = ModuleRegistry(profile.enabled_modules)
    language = str(profile.default_settings.get("locale.primary_language", "fa"))
    translator = Translator(language=language)

    logger.info("Bootstrapped profile '%s' (%d modules).", code, len(modules.enabled))
    return ApplicationContext(
        paths=paths,
        database=database,
        profile=profile,
        modules=modules,
        translator=translator,
    )
