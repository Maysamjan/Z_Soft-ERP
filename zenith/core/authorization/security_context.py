"""The security context carried through the service layer.

Every service method that mutates data receives a :class:`SecurityContext` and
calls :meth:`require` before acting. This is the single choke point that makes
permission checks impossible to bypass by simply un-hiding a button.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from zenith.core.errors import AuthorizationError


@dataclass(frozen=True)
class SecurityContext:
    user_id: int | None
    username: str
    permissions: frozenset[str] = field(default_factory=frozenset)
    is_superadmin: bool = False

    def has(self, permission: str) -> bool:
        return self.is_superadmin or permission in self.permissions

    def require(self, permission: str) -> None:
        if not self.has(permission):
            raise AuthorizationError(
                f"User '{self.username}' lacks permission '{permission}'."
            )

    @classmethod
    def system(cls) -> "SecurityContext":
        """A full-access context for setup/migrations/tests (no real user)."""
        return cls(
            user_id=None,
            username="system",
            permissions=frozenset(),
            is_superadmin=True,
        )
