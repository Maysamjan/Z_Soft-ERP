"""Universal party system (customers, suppliers, employees, students, ...).

A single party can hold several roles, so a person who is both a customer and a
supplier is one ``parties`` row with two ``party_roles`` rows. Role-specific
detail lives in dedicated profile tables, not in a giant parties table.
"""

from __future__ import annotations

from sqlalchemy import Boolean, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from zenith.core.database.base import Base, Money, SoftDeleteMixin, TimestampMixin


class Party(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "parties"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    business_id: Mapped[int | None] = mapped_column(
        ForeignKey("businesses.id"), nullable=True
    )
    code: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    display_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_organization: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    phone: Mapped[str | None] = mapped_column(String(64), nullable=True)
    email: Mapped[str | None] = mapped_column(String(128), nullable=True)
    opening_balance = mapped_column(Money, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    roles: Mapped[list["PartyRole"]] = relationship(
        back_populates="party", cascade="all, delete-orphan"
    )
    addresses: Mapped[list["PartyAddress"]] = relationship(
        back_populates="party", cascade="all, delete-orphan"
    )
    contacts: Mapped[list["PartyContact"]] = relationship(
        back_populates="party", cascade="all, delete-orphan"
    )


class PartyRole(Base, TimestampMixin):
    __tablename__ = "party_roles"
    __table_args__ = (
        UniqueConstraint("party_id", "role_code", name="uq_party_role"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    party_id: Mapped[int] = mapped_column(ForeignKey("parties.id"), nullable=False)
    role_code: Mapped[str] = mapped_column(String(32), nullable=False, index=True)

    party: Mapped["Party"] = relationship(back_populates="roles")


class PartyAddress(Base):
    __tablename__ = "party_addresses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    party_id: Mapped[int] = mapped_column(ForeignKey("parties.id"), nullable=False)
    label: Mapped[str | None] = mapped_column(String(64), nullable=True)
    line1: Mapped[str | None] = mapped_column(String(255), nullable=True)
    city: Mapped[str | None] = mapped_column(String(128), nullable=True)
    province: Mapped[str | None] = mapped_column(String(128), nullable=True)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    party: Mapped["Party"] = relationship(back_populates="addresses")


class PartyContact(Base):
    __tablename__ = "party_contacts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    party_id: Mapped[int] = mapped_column(ForeignKey("parties.id"), nullable=False)
    kind: Mapped[str] = mapped_column(String(32), default="phone", nullable=False)
    value: Mapped[str] = mapped_column(String(128), nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    party: Mapped["Party"] = relationship(back_populates="contacts")
