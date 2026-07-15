"""Warehouses and the append-only stock ledger (shared core).

Stock levels are derived from ``stock_transactions`` rather than stored as a
mutable balance column. Every movement (purchase in, sale out, adjustment,
transfer, repair-part consumption) is one immutable ledger row, which keeps the
inventory auditable and correct.
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from zenith.core.database.base import Base, Money, TimestampMixin, _utcnow


class Warehouse(Base, TimestampMixin):
    __tablename__ = "warehouses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    branch_id: Mapped[int | None] = mapped_column(
        ForeignKey("branches.id"), nullable=True
    )
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class StockTransaction(Base):
    """One immutable inventory movement row."""

    __tablename__ = "stock_transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    item_id: Mapped[int] = mapped_column(
        ForeignKey("items.id"), nullable=False, index=True
    )
    variant_id: Mapped[int | None] = mapped_column(
        ForeignKey("item_variants.id"), nullable=True
    )
    warehouse_id: Mapped[int] = mapped_column(
        ForeignKey("warehouses.id"), nullable=False, index=True
    )
    # Signed quantity: positive = stock in, negative = stock out.
    quantity = mapped_column(Money, nullable=False)
    unit_cost = mapped_column(Money, default=0, nullable=False)
    # Traceability back to the document that caused the movement.
    document_id: Mapped[int | None] = mapped_column(
        ForeignKey("documents.id"), nullable=True, index=True
    )
    reason: Mapped[str] = mapped_column(String(32), default="adjustment", nullable=False)
    # Batch / expiry tracking (used by grocery, supermarket, wholesale).
    batch_number: Mapped[str | None] = mapped_column(String(64), nullable=True)
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    # Individual tracking (IMEI / serial) for mobile, computer, electronics.
    serial_number: Mapped[str | None] = mapped_column(
        String(128), nullable=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=_utcnow, nullable=False
    )
