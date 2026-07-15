"""Tests for first-run setup, migrations and profile selection."""

from __future__ import annotations

import pytest
from sqlalchemy import select

from zenith.core.migrations import MigrationRunner
from zenith.core.migrations.core_migrations import CORE_MIGRATIONS
from zenith.core.models.auth import User
from zenith.core.models.documents import DocumentType
from zenith.core.models.system import (
    BusinessProfileRow,
    InstalledModule,
    MigrationHistory,
)
from zenith.setup import is_setup_complete


def _modules(inst) -> set[str]:
    with inst.session() as s:
        return {m.module_code for m in s.execute(select(InstalledModule)).scalars()}


def test_new_database_and_core_migrations(make_installation):
    inst = make_installation("GROCERY_STORE")
    assert inst.paths.database_file.exists()
    assert is_setup_complete(inst.paths)
    with inst.session() as s:
        history = {(m.group_name, m.version) for m in s.execute(select(MigrationHistory)).scalars()}
    assert ("core", "001") in history
    assert ("core", "002") in history


def test_administrator_created_and_login(retail_install):
    with retail_install.session() as s:
        admin = s.execute(select(User).where(User.username == "admin")).scalars().one()
        assert admin.is_superadmin
        assert admin.password_hash != "admin123"  # never stored in plain text


def test_document_types_seeded(retail_install):
    with retail_install.session() as s:
        assert s.query(DocumentType).count() >= 16


def test_profile_selection_mobile_shop(make_installation):
    inst = make_installation("MOBILE_SHOP")
    with inst.session() as s:
        row = s.execute(select(BusinessProfileRow)).scalars().one()
    assert row.profile_code == "MOBILE_SHOP"
    assert row.is_active
    assert {"imei", "serial_tracking", "warranty"} <= _modules(inst)


def test_profile_selection_restaurant_has_food_tables(make_installation):
    inst = make_installation("RESTAURANT")
    with inst.database.engine.connect() as conn:
        from sqlalchemy import inspect

        tables = set(inspect(inst.database.engine).get_table_names())
    assert "restaurant_tables" in tables
    assert "menu_recipes" in tables
    # Education tables must NOT be present for a restaurant.
    assert "academic_classes" not in tables


def test_profile_selection_school_has_education_tables(make_installation):
    inst = make_installation("SCHOOL")
    from sqlalchemy import inspect

    tables = set(inspect(inst.database.engine).get_table_names())
    assert "academic_classes" in tables
    assert "enrollments" in tables
    # Restaurant tables must NOT be present for a school.
    assert "restaurant_tables" not in tables


def test_repair_profile_selection(make_installation):
    inst = make_installation("MOBILE_REPAIR")
    assert "repairs" in _modules(inst)


def test_irrelevant_modules_hidden(make_installation):
    grocery = _modules(make_installation("GROCERY_STORE"))
    assert "restaurant" not in grocery
    assert "education" not in grocery
    assert "repairs" not in grocery
    assert "sales" in grocery


def test_duplicate_migrations_prevented(retail_install):
    runner = MigrationRunner(retail_install.database)
    # Everything already applied during setup -> nothing new.
    applied = runner.run(CORE_MIGRATIONS)
    assert applied == []


def test_data_preserved_after_rerun(retail_install):
    """Re-running migrations (an 'update') must not disturb existing data."""
    from zenith.modules.parties import PartyService

    with retail_install.uow() as s:
        PartyService().create(s, retail_install.context, name="Persist Co", roles=["CUSTOMER"])

    runner = MigrationRunner(retail_install.database)
    runner.run(CORE_MIGRATIONS)  # no-op update

    from zenith.core.models.parties import Party

    with retail_install.session() as s:
        names = {p.name for p in s.execute(select(Party)).scalars()}
    assert "Persist Co" in names


def test_unknown_profile_rejected(tmp_path):
    from zenith.core.errors import ConfigurationError
    from zenith.setup import SetupRequest, SetupService
    from zenith.app.paths import get_app_paths

    service = SetupService(get_app_paths(tmp_path))
    with pytest.raises(ConfigurationError):
        service.run(
            SetupRequest(
                profile_code="DOES_NOT_EXIST",
                business_name="X",
                admin_username="admin",
                admin_password="admin123",
            )
        )
