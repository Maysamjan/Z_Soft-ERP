"""Shared pytest fixtures.

Every test runs against a fresh, isolated installation created under a pytest
``tmp_path`` so nothing touches the developer's real ProgramData directory.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pytest

from zenith.app.paths import AppPaths, get_app_paths
from zenith.core.authentication import AuthService
from zenith.core.authorization.security_context import SecurityContext
from zenith.core.database.engine import Database
from zenith.setup import SetupRequest, SetupService


@dataclass
class Installation:
    paths: AppPaths
    database: Database
    context: SecurityContext
    profile_code: str

    def uow(self):
        return self.database.unit_of_work()

    def session(self):
        return self.database.session()


def install_profile(tmp_path: Path, profile_code: str) -> Installation:
    paths = get_app_paths(tmp_path).ensure()
    service = SetupService(paths)
    result = service.run(
        SetupRequest(
            profile_code=profile_code,
            business_name=f"Test {profile_code}",
            admin_username="admin",
            admin_password="admin123",
            owner_name="Tester",
        )
    )
    # Re-login to obtain a context bound to a live session's user.
    with result.database.unit_of_work() as session:
        ctx = AuthService().login(session, "admin", "admin123")
    return Installation(
        paths=paths,
        database=result.database,
        context=ctx,
        profile_code=profile_code,
    )


@pytest.fixture
def make_installation(tmp_path):
    created: list[Installation] = []

    def factory(profile_code: str = "MOBILE_SHOP") -> Installation:
        sub = tmp_path / profile_code
        sub.mkdir(parents=True, exist_ok=True)
        inst = install_profile(sub, profile_code)
        created.append(inst)
        return inst

    yield factory

    for inst in created:
        inst.database.dispose()


@pytest.fixture
def retail_install(make_installation) -> Installation:
    return make_installation("MOBILE_SHOP")
