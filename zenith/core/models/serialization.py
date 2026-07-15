"""Individually-tracked stock units (IMEI / serial number).

Used by mobile, computer and electronics profiles where each physical unit is
tracked separately. Uniqueness of IMEI/serial is enforced at the **database**
level (not only in the UI), so a duplicate IMEI can never be stored even under
concurrency. Belongs to the shared core because serialized tracking is generic;
profiles opt in via the ``serial_tracking`` / ``imei`` modules.
"""

from __future__ import annotations

from datetime import date

from sqlalchemy import (
    Boolean,
    Date,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from zenith.core.database.base import Base, Money, TimestampMixin


class SerialUnit(Base, TimestampMixin):
    __tablename__ = "serial_units"
    __table_args__ = (
        # Multiple NULLs are allowed by SQLite/Postgres, so un-serialized rows
        # do not collide, but any actual IMEI/serial is globally unique.
        UniqueConstraint("imei1", name="uq_serial_imei1"),
        UniqueConstraint("imei2", name="uq_serial_imei2"),
        UniqueConstraint("serial_number", name="uq_serial_serial"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    item_id: Mapped[int] = mapped_column(
        ForeignKey("items.id"), nullable=False, index=True
    )
    imei1: Mapped[str | None] = mapped_column(String(32), nullable=True)
    imei2: Mapped[str | None] = mapped_column(String(32), nullable=True)
    serial_number: Mapped[str | None] = mapped_column(String(64), nullable=True)
    condition: Mapped[str] = mapped_column(String(16), default="new", nullable=False)
    status: Mapped[str] = mapped_column(
        String(16), default="in_stock", nullable=False, index=True
    )
    warehouse_id: Mapped[int | None] = mapped_column(
        ForeignKey("warehouses.id"), nullable=True
    )
    cost_price = mapped_column(Money, default=0, nullable=False)
    sale_price = mapped_column(Money, default=0, nullable=False)
    warranty_until: Mapped[date | None] = mapped_column(Date, nullable=True)
    purchase_document_id: Mapped[int | None] = mapped_column(
        ForeignKey("documents.id"), nullable=True
    )
    sale_document_id: Mapped[int | None] = mapped_column(
        ForeignKey("documents.id"), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
