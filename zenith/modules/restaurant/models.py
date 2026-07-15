"""Restaurant/food profile-specific tables.

These tables are created only when the ``food`` profile migration runs, so
non-food installations never get them. Food *orders* reuse the universal
document engine (``FOOD_ORDER``); only genuinely food-specific concepts
(tables, recipes) live here.
"""

from __future__ import annotations

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from zenith.core.database.base import Base, Money, TimestampMixin


class RestaurantTable(Base, TimestampMixin):
    __tablename__ = "restaurant_tables"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(16), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    seats: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="free", nullable=False)


class MenuRecipe(Base):
    """Maps a sellable menu item to a consumed ingredient item and quantity."""

    __tablename__ = "menu_recipes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    menu_item_id: Mapped[int] = mapped_column(
        ForeignKey("items.id"), nullable=False, index=True
    )
    ingredient_item_id: Mapped[int] = mapped_column(
        ForeignKey("items.id"), nullable=False
    )
    quantity = mapped_column(Money, nullable=False)


FOOD_TABLES = [RestaurantTable.__table__, MenuRecipe.__table__]
