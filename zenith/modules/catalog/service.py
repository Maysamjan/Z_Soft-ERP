"""Catalog service: items, categories, units and profile-specific attributes."""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy.orm import Session

from zenith.core.audit import AuditService
from zenith.core.authorization import Permissions
from zenith.core.authorization.security_context import SecurityContext
from zenith.core.database.base import money
from zenith.core.errors import ValidationError
from zenith.core.models.catalog import Category, Item, ItemAttribute, Unit
from zenith.modules.common import BaseRepository


class ItemRepository(BaseRepository[Item]):
    model = Item


class CatalogService:
    def __init__(self, audit: AuditService | None = None) -> None:
        self._audit = audit or AuditService()

    def create_category(
        self, session: Session, ctx: SecurityContext, name: str,
        parent_id: int | None = None,
    ) -> Category:
        ctx.require(Permissions.CREATE)
        category = Category(name=name.strip(), parent_id=parent_id)
        session.add(category)
        session.flush()
        return category

    def create_unit(
        self, session: Session, ctx: SecurityContext, code: str, name: str,
        base_unit_id: int | None = None, factor: Decimal | int | str = 1,
    ) -> Unit:
        ctx.require(Permissions.CREATE)
        unit = Unit(code=code, name=name, base_unit_id=base_unit_id, factor=money(factor))
        session.add(unit)
        session.flush()
        return unit

    def create_item(
        self,
        session: Session,
        ctx: SecurityContext,
        *,
        name: str,
        sku: str | None = None,
        barcode: str | None = None,
        category_id: int | None = None,
        unit_id: int | None = None,
        cost_price: Decimal | int | str = 0,
        sale_price: Decimal | int | str = 0,
        wholesale_price: Decimal | int | str = 0,
        track_stock: bool = True,
        is_serialized: bool = False,
        is_service: bool = False,
        reorder_level: Decimal | int | str = 0,
        attributes: dict[str, str] | None = None,
    ) -> Item:
        ctx.require(Permissions.CREATE)
        if not name or not name.strip():
            raise ValidationError("Item name is required.")

        item = Item(
            name=name.strip(),
            sku=sku,
            barcode=barcode,
            category_id=category_id,
            unit_id=unit_id,
            cost_price=money(cost_price),
            sale_price=money(sale_price),
            wholesale_price=money(wholesale_price),
            track_stock=track_stock and not is_service,
            is_serialized=is_serialized,
            is_service=is_service,
            reorder_level=money(reorder_level),
        )
        session.add(item)
        session.flush()
        for key, value in (attributes or {}).items():
            session.add(ItemAttribute(item_id=item.id, key=key, value=value))
        session.flush()
        self._audit.log(session, ctx, "CREATE", "item", item.id, new_values={"name": name})
        return item

    def get(self, session: Session, item_id: int) -> Item:
        return ItemRepository(session).get_or_404(item_id)

    def set_price(
        self, session: Session, ctx: SecurityContext, item_id: int,
        sale_price: Decimal | int | str,
    ) -> Item:
        ctx.require(Permissions.CHANGE_PRICE)
        item = ItemRepository(session).get_or_404(item_id)
        old = item.sale_price
        item.sale_price = money(sale_price)
        session.flush()
        self._audit.log(
            session, ctx, "CHANGE_PRICE", "item", item.id,
            old_values={"sale_price": old}, new_values={"sale_price": item.sale_price},
        )
        return item
