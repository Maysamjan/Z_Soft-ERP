"""Universal document & transaction engine tables.

Every commercial transaction (sale, purchase, return, order, repair, food
order, payment, expense) is a ``documents`` row with ``document_lines``. The
behaviour of each type — whether it moves stock, cash or accounts, its stock
direction, whether approval is required — is data-driven via ``document_types``
so new document kinds do not require ``if/elif`` chains.
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from zenith.core.database.base import Base, Money, SoftDeleteMixin, TimestampMixin


class DocumentType(Base):
    """Data-driven definition of a document type's posting behaviour."""

    __tablename__ = "document_types"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    affects_stock: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    affects_accounting: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    affects_cash: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # +1 stock in, -1 stock out, 0 none.
    stock_direction: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    # +1 debit party (they owe us), -1 credit party (we owe them), 0 none.
    account_direction: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    requires_approval: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )
    editable_after_approval: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    reverses_on_cancel: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )
    number_sequence: Mapped[str | None] = mapped_column(String(32), nullable=True)


class DocumentStatus(Base):
    __tablename__ = "document_statuses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(64), nullable=False)


class Document(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "documents"
    __table_args__ = (
        # Document numbers are unique per type (guards against duplicates even
        # under concurrency, not just in the UI).
        UniqueConstraint("doc_type_code", "number", name="uq_document_type_number"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Optimistic-concurrency token: SQLAlchemy increments it on every UPDATE, so
    # a stale in-memory copy cannot silently overwrite a newer one.
    version_id: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    __mapper_args__ = {"version_id_col": version_id}
    business_id: Mapped[int | None] = mapped_column(
        ForeignKey("businesses.id"), nullable=True
    )
    branch_id: Mapped[int | None] = mapped_column(
        ForeignKey("branches.id"), nullable=True
    )
    doc_type_code: Mapped[str] = mapped_column(
        ForeignKey("document_types.code"), nullable=False, index=True
    )
    number: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    status: Mapped[str] = mapped_column(
        String(32), default="DRAFT", nullable=False, index=True
    )
    party_id: Mapped[int | None] = mapped_column(
        ForeignKey("parties.id"), nullable=True, index=True
    )
    warehouse_id: Mapped[int | None] = mapped_column(
        ForeignKey("warehouses.id"), nullable=True
    )
    doc_date: Mapped[date] = mapped_column(Date, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="AFN", nullable=False)
    subtotal = mapped_column(Money, default=0, nullable=False)
    discount_total = mapped_column(Money, default=0, nullable=False)
    tax_total = mapped_column(Money, default=0, nullable=False)
    grand_total = mapped_column(Money, default=0, nullable=False)
    paid_total = mapped_column(Money, default=0, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    approved_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    # Link to a reversing/cancelling document when applicable.
    reversal_of_id: Mapped[int | None] = mapped_column(
        ForeignKey("documents.id"), nullable=True
    )
    # Free-form JSON for profile-specific header data (repair, food order, ...).
    extra_data: Mapped[str | None] = mapped_column(Text, nullable=True)

    lines: Mapped[list["DocumentLine"]] = relationship(
        back_populates="document", cascade="all, delete-orphan"
    )


class DocumentLine(Base):
    __tablename__ = "document_lines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id"), nullable=False, index=True
    )
    item_id: Mapped[int | None] = mapped_column(ForeignKey("items.id"), nullable=True)
    variant_id: Mapped[int | None] = mapped_column(
        ForeignKey("item_variants.id"), nullable=True
    )
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    quantity = mapped_column(Money, default=1, nullable=False)
    unit_price = mapped_column(Money, default=0, nullable=False)
    discount = mapped_column(Money, default=0, nullable=False)
    tax = mapped_column(Money, default=0, nullable=False)
    line_total = mapped_column(Money, default=0, nullable=False)
    unit_cost = mapped_column(Money, default=0, nullable=False)
    batch_number: Mapped[str | None] = mapped_column(String(64), nullable=True)
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    serial_number: Mapped[str | None] = mapped_column(String(128), nullable=True)
    extra_data: Mapped[str | None] = mapped_column(Text, nullable=True)

    document: Mapped["Document"] = relationship(back_populates="lines")
