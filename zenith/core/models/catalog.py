"""Item catalog: categories, units, items and per-profile variant attributes.

Profile-specific attributes (IMEI, size/colour, vehicle compatibility, ...) are
kept out of the ``items`` table. Generic variants live in ``item_variants`` and
free-form, profile-defined attributes live in ``item_attributes`` so no profile
forces unrelated columns onto every other profile.
"""

from __future__ import annotations

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from zenith.core.database.base import Base, Money, SoftDeleteMixin, TimestampMixin


class Category(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    parent_id: Mapped[int | None] = mapped_column(
        ForeignKey("categories.id"), nullable=True
    )


class Unit(Base):
    __tablename__ = "units"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    # For unit conversions (e.g. carton -> piece). NULL means it is a base unit.
    base_unit_id: Mapped[int | None] = mapped_column(
        ForeignKey("units.id"), nullable=True
    )
    factor = mapped_column(Money, default=1, nullable=False)


class Item(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sku: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    barcode: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    category_id: Mapped[int | None] = mapped_column(
        ForeignKey("categories.id"), nullable=True
    )
    unit_id: Mapped[int | None] = mapped_column(ForeignKey("units.id"), nullable=True)
    cost_price = mapped_column(Money, default=0, nullable=False)
    sale_price = mapped_column(Money, default=0, nullable=False)
    wholesale_price = mapped_column(Money, default=0, nullable=False)
    # Items that are individually tracked (IMEI/serial) or that carry stock.
    is_serialized: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    track_stock: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_service: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    reorder_level = mapped_column(Money, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    variants: Mapped[list["ItemVariant"]] = relationship(
        back_populates="item", cascade="all, delete-orphan"
    )
    attributes: Mapped[list["ItemAttribute"]] = relationship(
        back_populates="item", cascade="all, delete-orphan"
    )


class ItemVariant(Base, TimestampMixin):
    """Generic variant (size/colour/memory/model) with its own barcode/price."""

    __tablename__ = "item_variants"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("items.id"), nullable=False)
    variant_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    barcode: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    sale_price = mapped_column(Money, default=0, nullable=False)

    item: Mapped["Item"] = relationship(back_populates="variants")


class ItemAttribute(Base):
    """Profile-defined key/value attribute (brand, IMEI spec, oil grade, ...)."""

    __tablename__ = "item_attributes"
    __table_args__ = (
        UniqueConstraint("item_id", "key", name="uq_item_attribute"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("items.id"), nullable=False)
    key: Mapped[str] = mapped_column(String(64), nullable=False)
    value: Mapped[str | None] = mapped_column(Text, nullable=True)

    item: Mapped["Item"] = relationship(back_populates="attributes")
