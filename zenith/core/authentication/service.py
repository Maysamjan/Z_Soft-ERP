"""Authentication: login, lockout and building the security context.

Passwords are verified with bcrypt. Repeated failures lock the account for a
cool-down window. A successful login yields a :class:`SecurityContext` carrying
the user's effective permissions (the union of their roles' permissions), which
the service layer then enforces.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from zenith.core.audit import AuditService
from zenith.core.authorization.security_context import SecurityContext
from zenith.core.errors import AuthenticationError
from zenith.core.models.auth import User
from zenith.core.security import hash_password, needs_rehash, verify_password

logger = logging.getLogger(__name__)

MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 15


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class AuthService:
    def __init__(self, audit: AuditService | None = None) -> None:
        self._audit = audit or AuditService()

    def _load(self, session: Session, username: str) -> User | None:
        stmt = select(User).where(User.username == username, User.is_deleted.is_(False))
        return session.execute(stmt).scalars().first()

    def effective_permissions(self, user: User) -> frozenset[str]:
        perms: set[str] = set()
        for role in user.roles:
            for permission in role.permissions:
                perms.add(permission.code)
        return frozenset(perms)

    def build_context(self, user: User) -> SecurityContext:
        return SecurityContext(
            user_id=user.id,
            username=user.username,
            permissions=self.effective_permissions(user),
            is_superadmin=user.is_superadmin,
        )

    def login(self, session: Session, username: str, password: str) -> SecurityContext:
        user = self._load(session, username)
        if user is None:
            raise AuthenticationError("Invalid username or password.")

        if user.locked_until and user.locked_until > _now():
            raise AuthenticationError(
                "Account is temporarily locked. Please try again later."
            )
        if not user.is_active:
            raise AuthenticationError("Account is disabled.")

        if not verify_password(password, user.password_hash):
            user.failed_attempts += 1
            if user.failed_attempts >= MAX_FAILED_ATTEMPTS:
                user.locked_until = _now() + timedelta(minutes=LOCKOUT_MINUTES)
                user.failed_attempts = 0
                logger.warning("User '%s' locked out after repeated failures.", username)
            session.flush()
            raise AuthenticationError("Invalid username or password.")

        # Success: reset counters, upgrade hash if the cost changed.
        user.failed_attempts = 0
        user.locked_until = None
        user.last_login_at = _now()
        if needs_rehash(user.password_hash):
            user.password_hash = hash_password(password)
        session.flush()

        ctx = self.build_context(user)
        self._audit.log(session, ctx, "LOGIN", "user", user.id)
        return ctx

    def change_password(
        self, session: Session, ctx: SecurityContext, user_id: int,
        new_password: str, old_password: str | None = None,
    ) -> None:
        user = session.get(User, user_id)
        if user is None:
            raise AuthenticationError("User not found.")
        # A user changing their own password must prove the old one; an admin
        # (MANAGE_USERS) may reset without it.
        if ctx.user_id == user_id and not ctx.has("MANAGE_USERS"):
            if not old_password or not verify_password(old_password, user.password_hash):
                raise AuthenticationError("Current password is incorrect.")
        elif ctx.user_id != user_id:
            ctx.require("MANAGE_USERS")
        if len(new_password) < 4:
            raise AuthenticationError("Password too short.")
        user.password_hash = hash_password(new_password)
        session.flush()
        self._audit.log(session, ctx, "EDIT", "user", user.id, new_values={"password": "***"})
