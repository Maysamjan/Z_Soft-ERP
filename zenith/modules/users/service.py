"""User administration (admin-only): create, activate, roles, password reset."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from zenith.core.audit import AuditService
from zenith.core.authorization import Permissions
from zenith.core.authorization.security_context import SecurityContext
from zenith.core.errors import NotFoundError, ValidationError
from zenith.core.models.auth import Role, User
from zenith.core.security import hash_password


class UserService:
    def __init__(self, audit: AuditService | None = None) -> None:
        self._audit = audit or AuditService()

    def list_users(self, session: Session) -> list[User]:
        return list(
            session.execute(select(User).where(User.is_deleted.is_(False))).scalars()
        )

    def list_roles(self, session: Session) -> list[Role]:
        return list(session.execute(select(Role)).scalars())

    def create_user(
        self, session: Session, ctx: SecurityContext, *,
        username: str, password: str, full_name: str | None = None,
        role_names: list[str] | None = None, is_active: bool = True,
    ) -> User:
        ctx.require(Permissions.MANAGE_USERS)
        username = (username or "").strip()
        if not username:
            raise ValidationError("Username is required.")
        if len(password) < 4:
            raise ValidationError("Password must be at least 4 characters.")
        if session.execute(select(User).where(User.username == username)).scalars().first():
            raise ValidationError(f"User '{username}' already exists.")
        # Enforce the licence's maximum-users limit at creation time.
        from zenith.core.licensing import LicenseService

        LicenseService().enforce_user_limit(session)
        user = User(
            username=username, full_name=full_name,
            password_hash=hash_password(password), is_active=is_active,
        )
        if role_names:
            user.roles = list(
                session.execute(select(Role).where(Role.name.in_(role_names))).scalars()
            )
        session.add(user)
        session.flush()
        self._audit.log(session, ctx, "CREATE", "user", user.id, new_values={"username": username})
        return user

    def set_active(self, session: Session, ctx: SecurityContext, user_id: int, active: bool) -> None:
        ctx.require(Permissions.MANAGE_USERS)
        user = session.get(User, user_id)
        if user is None:
            raise NotFoundError(f"User {user_id} not found.")
        user.is_active = active
        session.flush()
        self._audit.log(session, ctx, "EDIT", "user", user.id, new_values={"is_active": active})

    def assign_roles(self, session: Session, ctx: SecurityContext, user_id: int,
                     role_names: list[str]) -> None:
        ctx.require(Permissions.MANAGE_USERS)
        user = session.get(User, user_id)
        if user is None:
            raise NotFoundError(f"User {user_id} not found.")
        user.roles = list(
            session.execute(select(Role).where(Role.name.in_(role_names))).scalars()
        )
        session.flush()

    def reset_password(self, session: Session, ctx: SecurityContext, user_id: int,
                       new_password: str) -> None:
        ctx.require(Permissions.MANAGE_USERS)
        if len(new_password) < 4:
            raise ValidationError("Password must be at least 4 characters.")
        user = session.get(User, user_id)
        if user is None:
            raise NotFoundError(f"User {user_id} not found.")
        user.password_hash = hash_password(new_password)
        user.failed_attempts = 0
        user.locked_until = None
        session.flush()
        self._audit.log(session, ctx, "EDIT", "user", user.id, new_values={"password": "reset"})
