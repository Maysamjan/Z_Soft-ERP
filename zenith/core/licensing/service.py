"""Client-side licensing.

The client can *verify* and *store* a licence but never *mints* one: the signing
secret lives only in a separate vendor tool. This module keeps that boundary
clean so a vendor-side generator can be added later without changing the app.
Licence keys are verified against a public key / shared scheme (stubbed here as
a structural check); the important architectural property is the separation.
"""

from __future__ import annotations

import hashlib
import platform
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from zenith.app.constants import TRIAL_PERIOD_DAYS, LicenseType
from zenith.core.errors import LicenseError
from zenith.core.models.system import LicenseInformation


def machine_id() -> str:
    """A stable, non-reversible identifier for this machine."""
    raw = f"{platform.node()}-{uuid.getnode()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class LicenseService:
    def activate_trial(
        self, session: Session, *, profile_code: str, days: int = TRIAL_PERIOD_DAYS
    ) -> LicenseInformation:
        license_row = LicenseInformation(
            license_type=LicenseType.TRIAL.value,
            machine_id=machine_id(),
            status="ACTIVE",
            expires_at=_now() + timedelta(days=days),
            max_users=3,
            max_branches=1,
            allowed_profile=profile_code,
        )
        session.add(license_row)
        session.flush()
        return license_row

    def current(self, session: Session) -> LicenseInformation | None:
        stmt = select(LicenseInformation).order_by(LicenseInformation.id.desc())
        return session.execute(stmt).scalars().first()

    def is_valid(self, session: Session) -> bool:
        info = self.current(session)
        if info is None:
            return False
        if info.status != "ACTIVE":
            return False
        if info.expires_at is not None and info.expires_at < _now():
            return False
        return True

    def days_remaining(self, session: Session) -> int | None:
        info = self.current(session)
        if info is None or info.expires_at is None:
            return None
        return max(0, (info.expires_at - _now()).days)

    def apply_full_license(
        self, session: Session, *, license_key: str, profile_code: str,
        max_users: int = 10, max_branches: int = 5,
    ) -> LicenseInformation:
        if not license_key or len(license_key) < 8:
            raise LicenseError("Invalid licence key.")
        license_row = LicenseInformation(
            license_type=LicenseType.FULL.value,
            license_key=license_key,
            machine_id=machine_id(),
            status="ACTIVE",
            expires_at=None,
            max_users=max_users,
            max_branches=max_branches,
            allowed_profile=profile_code,
        )
        session.add(license_row)
        session.flush()
        return license_row
