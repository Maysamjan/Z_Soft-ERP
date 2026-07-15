"""First-run setup wizard back-end (headless, fully testable).

Given a :class:`SetupRequest` it performs the twelve setup steps from the spec:
create DB, run core + profile migrations (with an automatic pre-migration
backup), register modules, seed settings/defaults, create the administrator,
persist the profile, register reports & print templates, activate a trial
licence and mark setup complete. It is transactional and recovers from
failure: a brand-new database that fails mid-setup is removed so no partial
install is left active.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone

from zenith.app.paths import AppPaths, get_app_paths
from zenith.app.version import __version__
from zenith.core.authentication import AuthService
from zenith.core.authorization.permissions import ALL_PERMISSIONS, ROLE_PERMISSIONS
from zenith.core.authorization.security_context import SecurityContext
from zenith.core.backup import BackupService
from zenith.core.database.engine import Database
from zenith.core.errors import ValidationError
from zenith.core.licensing import LicenseService
from zenith.core.migrations import MigrationRunner
from zenith.core.migrations.core_migrations import CORE_MIGRATIONS
from zenith.core.migrations.profile_migrations import migrations_for_groups
from zenith.core.models.auth import Permission, Role, User
from zenith.core.models.finance import Account, ExpenseCategory
from zenith.core.models.inventory import Warehouse
from zenith.core.models.organization import Branch, Business
from zenith.core.models.settings import Setting
from zenith.core.models.system import (
    BusinessProfileRow,
    InstalledModule,
    ProfileVersion,
)
from zenith.core.security import hash_password
from zenith.profiles.models import ProfileDefinition
from zenith.profiles.registry import ProfileRegistry

logger = logging.getLogger(__name__)

_UNIT_NAMES = {
    "piece": "Piece", "package": "Package", "carton": "Carton", "kg": "Kilogram",
    "gram": "Gram", "ton": "Ton", "liter": "Liter", "meter": "Meter",
    "sqm": "Square Meter", "cbm": "Cubic Meter", "bag": "Bag", "pair": "Pair",
    "set": "Set", "service": "Service", "plate": "Plate", "cup": "Cup",
    "term": "Term", "month": "Month", "course": "Course", "level": "Level",
    "semester": "Semester", "credit": "Credit Hour",
}


@dataclass
class SetupRequest:
    profile_code: str
    business_name: str
    admin_username: str
    admin_password: str
    owner_name: str | None = None
    phone: str | None = None
    email: str | None = None
    address: str | None = None
    logo_path: str | None = None
    language: str = "fa"
    primary_currency: str = "AFN"
    secondary_currency: str | None = None
    date_system: str = "solar_hijri"
    financial_year_start: str | None = None

    def validate(self) -> None:
        if not self.business_name.strip():
            raise ValidationError("Business name is required.")
        if not self.admin_username.strip():
            raise ValidationError("Administrator username is required.")
        if len(self.admin_password) < 4:
            raise ValidationError("Administrator password must be at least 4 characters.")


@dataclass
class SetupResult:
    database: Database
    profile: ProfileDefinition
    admin_user_id: int
    context: SecurityContext
    applied_migrations: list[str] = field(default_factory=list)


def is_setup_complete(paths: AppPaths | None = None) -> bool:
    paths = paths or get_app_paths()
    return paths.setup_state_file.exists() and paths.database_file.exists()


class SetupService:
    def __init__(
        self,
        paths: AppPaths | None = None,
        registry: ProfileRegistry | None = None,
    ) -> None:
        self._paths = (paths or get_app_paths()).ensure()
        self._registry = registry or ProfileRegistry()

    def run(self, request: SetupRequest) -> SetupResult:
        request.validate()
        profile = self._registry.require(request.profile_code)

        db_path = self._paths.database_file
        newly_created = not db_path.exists()
        database = Database(db_path)

        try:
            applied = self._run_migrations(database, profile)
            with database.unit_of_work() as session:
                admin_id, ctx = self._seed(session, request, profile)
            self._mark_complete(request, profile)
            logger.info("Setup completed for profile %s", profile.profile_code)
            return SetupResult(
                database=database,
                profile=profile,
                admin_user_id=admin_id,
                context=ctx,
                applied_migrations=applied,
            )
        except Exception:
            database.dispose()
            # Roll back a failed fresh install so nothing partial stays active.
            if newly_created and db_path.exists():
                try:
                    db_path.unlink()
                except OSError:  # pragma: no cover
                    logger.error("Could not remove partial database", exc_info=True)
            raise

    # -- steps -----------------------------------------------------------
    def _run_migrations(self, database: Database, profile: ProfileDefinition) -> list[str]:
        backup = BackupService(self._paths.database_file, self._paths.backups)
        runner = MigrationRunner(database, backup_hook=backup.create_backup)
        applied = runner.run(CORE_MIGRATIONS, backup_reason="pre-core-migration")
        profile_migs = migrations_for_groups(profile.database_migrations)
        applied += runner.run(profile_migs, backup_reason="pre-profile-migration")
        return [f"{m.group_name}/{m.version}" for m in applied]

    def _seed(
        self, session, request: SetupRequest, profile: ProfileDefinition
    ) -> tuple[int, SecurityContext]:
        sys_ctx = SecurityContext.system()

        business = Business(
            name=request.business_name.strip(),
            owner_name=request.owner_name,
            phone=request.phone,
            email=request.email,
            address=request.address,
            logo_path=request.logo_path,
            primary_currency=request.primary_currency,
            secondary_currency=request.secondary_currency,
            date_system=request.date_system,
            financial_year_start=request.financial_year_start,
        )
        session.add(business)
        session.flush()
        session.add(
            Branch(business_id=business.id, name="Main Branch", code="MAIN", is_main=True)
        )

        self._seed_permissions_and_roles(session, profile)
        admin_id = self._create_admin(session, request)
        self._seed_settings(session, request, profile)
        self._register_modules(session, profile)
        self._register_profile(session, profile)
        self._seed_units(session, profile)
        self._seed_from_profile(session, profile)
        self._register_print_templates(session, profile)
        self._register_reports(session, profile)
        LicenseService().activate_trial(session, profile_code=profile.profile_code)

        # Build the real admin context now that roles/permissions exist.
        admin = session.get(User, admin_id)
        ctx = AuthService().build_context(admin)
        return admin_id, ctx

    def _seed_permissions_and_roles(self, session, profile: ProfileDefinition) -> None:
        perms: dict[str, Permission] = {}
        for code in ALL_PERMISSIONS:
            permission = Permission(code=code)
            session.add(permission)
            perms[code] = permission
        session.flush()

        for role_name in profile.default_roles or ["Administrator"]:
            role = Role(name=role_name, is_system=True)
            granted = ROLE_PERMISSIONS.get(role_name, ("VIEW",))
            role.permissions = [perms[c] for c in granted if c in perms]
            session.add(role)
        session.flush()

    def _create_admin(self, session, request: SetupRequest) -> int:
        admin_role = session.query(Role).filter(Role.name == "Administrator").one()
        admin = User(
            username=request.admin_username.strip(),
            full_name=request.owner_name,
            password_hash=hash_password(request.admin_password),
            is_active=True,
            is_superadmin=True,
        )
        admin.roles = [admin_role]
        session.add(admin)
        session.flush()
        return admin.id

    def _seed_settings(self, session, request: SetupRequest, profile: ProfileDefinition) -> None:
        settings = dict(profile.default_settings)
        settings.update(
            {
                "business.name": request.business_name,
                "locale.primary_language": request.language,
                "locale.date_system": request.date_system,
                "currency.primary": request.primary_currency,
                "currency.secondary": request.secondary_currency or "",
                "profile.code": profile.profile_code,
                "dashboard.type": profile.dashboard,
            }
        )
        for key, value in settings.items():
            session.add(Setting(key=key, value=json.dumps(value, default=str)))
        session.flush()

    def _register_modules(self, session, profile: ProfileDefinition) -> None:
        modules = ["dashboard", *profile.enabled_modules, "reporting", "settings"]
        for code in dict.fromkeys(modules):
            session.add(InstalledModule(module_code=code, enabled=True))
        session.flush()

    def _register_profile(self, session, profile: ProfileDefinition) -> None:
        session.add(
            BusinessProfileRow(
                profile_code=profile.profile_code,
                display_name=profile.display_name,
                category=profile.category,
                version=profile.version,
                is_active=True,
            )
        )
        for group in profile.database_migrations:
            session.add(
                ProfileVersion(
                    profile_code=profile.profile_code,
                    version=profile.version,
                    applied_at=datetime.now(timezone.utc).replace(tzinfo=None),
                )
            )
            break  # one profile-version marker is enough
        session.flush()

    def _seed_units(self, session, profile: ProfileDefinition) -> None:
        from zenith.core.models.catalog import Unit

        for code in profile.default_units:
            session.add(Unit(code=code, name=_UNIT_NAMES.get(code, code.title())))
        session.flush()

    def _seed_from_profile(self, session, profile: ProfileDefinition) -> None:
        seed = profile.seed_data or {}
        for wh in seed.get("warehouses", []):
            session.add(
                Warehouse(
                    code=wh["code"], name=wh["name"], is_default=wh.get("is_default", False)
                )
            )
        for acc in seed.get("accounts", []):
            session.add(
                Account(
                    code=acc["code"],
                    name=acc["name"],
                    account_type=acc.get("account_type", "CASH"),
                )
            )
        for name in seed.get("expense_categories", []):
            session.add(ExpenseCategory(name=name))
        session.flush()

    def _register_print_templates(self, session, profile: ProfileDefinition) -> None:
        from zenith.core.models.audit import PrintTemplate

        defaults = [
            ("invoice_a4", "Invoice (A4)", "sale", "A4"),
            ("receipt_80mm", "Receipt (80mm)", "sale", "80mm"),
        ]
        language = profile.default_settings.get("locale.primary_language", "fa")
        for code, name, kind, size in defaults:
            session.add(
                PrintTemplate(
                    code=code, name=name, document_kind=kind,
                    paper_size=size, language=language,
                )
            )
        session.flush()

    def _register_reports(self, session, profile: ProfileDefinition) -> None:
        from zenith.core.models.audit import ReportDefinition

        for code in profile.reports:
            session.add(
                ReportDefinition(
                    code=code, name=code.replace("_", " ").title(),
                    category=profile.category, required_permission="VIEW",
                )
            )
        session.flush()

    def _mark_complete(self, request: SetupRequest, profile: ProfileDefinition) -> None:
        payload = {
            "completed": True,
            "profile_code": profile.profile_code,
            "app_version": __version__,
            "completed_at": datetime.now(timezone.utc).isoformat(),
        }
        self._paths.setup_state_file.write_text(
            json.dumps(payload, indent=2), encoding="utf-8"
        )
