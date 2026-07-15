"""Party service: create/find parties and manage their roles."""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy.orm import Session

from zenith.core.audit import AuditService
from zenith.core.authorization import Permissions
from zenith.core.authorization.security_context import SecurityContext
from zenith.core.database.base import money
from zenith.core.errors import ValidationError
from zenith.core.models.parties import Party, PartyRole
from zenith.modules.common import BaseRepository


class PartyRepository(BaseRepository[Party]):
    model = Party


class PartyService:
    def __init__(self, audit: AuditService | None = None) -> None:
        self._audit = audit or AuditService()

    def create(
        self,
        session: Session,
        ctx: SecurityContext,
        *,
        name: str,
        roles: list[str],
        phone: str | None = None,
        email: str | None = None,
        opening_balance: Decimal | int | str = 0,
        code: str | None = None,
        is_organization: bool = False,
    ) -> Party:
        ctx.require(Permissions.CREATE)
        if not name or not name.strip():
            raise ValidationError("Party name is required.")
        if not roles:
            raise ValidationError("A party must have at least one role.")

        repo = PartyRepository(session)
        party = repo.add(
            Party(
                name=name.strip(),
                phone=phone,
                email=email,
                code=code,
                is_organization=is_organization,
                opening_balance=money(opening_balance),
            )
        )
        for role_code in dict.fromkeys(roles):
            session.add(PartyRole(party_id=party.id, role_code=role_code))
        session.flush()
        self._audit.log(session, ctx, "CREATE", "party", party.id, new_values={"name": name})
        return party

    def add_role(
        self, session: Session, ctx: SecurityContext, party_id: int, role_code: str
    ) -> None:
        ctx.require(Permissions.EDIT)
        repo = PartyRepository(session)
        party = repo.get_or_404(party_id)
        if any(r.role_code == role_code for r in party.roles):
            return
        session.add(PartyRole(party_id=party.id, role_code=role_code))
        session.flush()
        self._audit.log(session, ctx, "EDIT", "party", party.id, new_values={"role": role_code})

    def get(self, session: Session, party_id: int) -> Party:
        return PartyRepository(session).get_or_404(party_id)

    def list_by_role(
        self, session: Session, role_code: str
    ) -> list[Party]:
        return [
            role.party
            for role in session.query(PartyRole).filter(
                PartyRole.role_code == role_code
            )
            if not role.party.is_deleted
        ]
