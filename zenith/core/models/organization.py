"""Business and branch tables (shared core)."""

from __future__ import annotations

from sqlalchemy import Boolean, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from zenith.core.database.base import Base, SoftDeleteMixin, TimestampMixin


class Business(Base, TimestampMixin, SoftDeleteMixin):
    """The customer's business (single primary row per installation)."""

    __tablename__ = "businesses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    owner_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(64), nullable=True)
    email: Mapped[str | None] = mapped_column(String(128), nullable=True)
    address: Mapped[str | None] = mapped_column(String(512), nullable=True)
    logo_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    primary_currency: Mapped[str] = mapped_column(String(3), default="AFN", nullable=False)
    secondary_currency: Mapped[str | None] = mapped_column(String(3), nullable=True)
    date_system: Mapped[str] = mapped_column(String(16), default="solar_hijri", nullable=False)
    financial_year_start: Mapped[str | None] = mapped_column(String(16), nullable=True)

    branches: Mapped[list["Branch"]] = relationship(back_populates="business")


class Branch(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "branches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(64), nullable=True)
    address: Mapped[str | None] = mapped_column(String(512), nullable=True)
    is_main: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    business: Mapped["Business"] = relationship(back_populates="branches")
