"""Licensing enforcement and installer-config reading tests."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from zenith.app.install_config import InstallConfig, read_install_config, write_install_config
from zenith.core.errors import LicenseError
from zenith.core.licensing import LicenseService
from zenith.core.models.system import LicenseInformation
from zenith.modules.users import UserService


def test_trial_license_active_and_status(retail_install):
    with retail_install.session() as s:
        svc = LicenseService()
        assert svc.is_valid(s)
        status = svc.status_summary(s)
    assert status["type"] == "TRIAL"
    assert status["valid"] is True
    assert status["allowed_profile"] == "MOBILE_SHOP"


def test_expired_license_is_read_only(retail_install):
    with retail_install.uow() as s:
        info = LicenseService().current(s)
        info.expires_at = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=30)
    with retail_install.session() as s:
        assert not LicenseService().is_valid(s)
        assert LicenseService().is_read_only(s)


def test_profile_enforcement(retail_install):
    with retail_install.session() as s:
        LicenseService().enforce_profile(s, "MOBILE_SHOP")  # ok
        with pytest.raises(LicenseError):
            LicenseService().enforce_profile(s, "SCHOOL")


def test_user_limit_enforced(retail_install):
    ctx = retail_install.context
    with retail_install.uow() as s:
        info = LicenseService().current(s)
        info.max_users = 1  # already have admin
    with retail_install.uow() as s:
        with pytest.raises(LicenseError):
            UserService().create_user(s, ctx, username="extra", password="pass1234")


def test_read_install_config(retail_install):
    # None when absent.
    assert read_install_config(retail_install.paths) is None
    write_install_config(
        InstallConfig(profile_code="SCHOOL", category="education", language="en"),
        retail_install.paths,
    )
    config = read_install_config(retail_install.paths)
    assert config is not None
    assert config.profile_code == "SCHOOL"
    assert config.category == "education"
    assert config.language == "en"
