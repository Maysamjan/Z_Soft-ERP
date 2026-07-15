"""Restaurant & food engine.

A food order is a ``FOOD_ORDER`` document whose lines are menu items (which do
not carry stock themselves). Ingredient inventory is consumed via recipes when
the order is paid/confirmed, exploding each menu line into its ingredient
movements. Order status follows the NEW→…→PAID workflow, stored in the
document's ``extra_data``.
"""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from zenith.app.constants import DocumentTypeCode, FoodOrderStatus
from zenith.core.authorization import Permissions
from zenith.core.authorization.security_context import SecurityContext
from zenith.core.database.base import money
from zenith.core.errors import NotFoundError
from zenith.core.models.documents import Document
from zenith.modules.documents import DocumentService, LineInput
from zenith.modules.inventory import InventoryService
from zenith.modules.payments import PaymentService
from zenith.modules.restaurant.models import MenuRecipe, RestaurantTable


class FoodEngine:
    def __init__(
        self,
        documents: DocumentService | None = None,
        payments: PaymentService | None = None,
        inventory: InventoryService | None = None,
    ) -> None:
        self.documents = documents or DocumentService()
        self.payments = payments or PaymentService()
        self.inventory = inventory or InventoryService()

    def create_table(
        self, session: Session, ctx: SecurityContext, code: str, name: str, seats: int = 4
    ) -> RestaurantTable:
        ctx.require(Permissions.CREATE)
        table = RestaurantTable(code=code, name=name, seats=seats)
        session.add(table)
        session.flush()
        return table

    def add_recipe(
        self, session: Session, ctx: SecurityContext, *,
        menu_item_id: int, ingredient_item_id: int, quantity: Decimal | int | str,
    ) -> MenuRecipe:
        ctx.require(Permissions.CREATE)
        recipe = MenuRecipe(
            menu_item_id=menu_item_id,
            ingredient_item_id=ingredient_item_id,
            quantity=money(quantity),
        )
        session.add(recipe)
        session.flush()
        return recipe

    def create_order(
        self,
        session: Session,
        ctx: SecurityContext,
        *,
        lines: list[LineInput],
        table_id: int | None = None,
        order_type: str = "dine_in",
        doc_date: date | None = None,
    ) -> Document:
        extra = {
            "table_id": table_id,
            "order_type": order_type,
            "order_status": FoodOrderStatus.NEW.value,
        }
        return self.documents.create_document(
            session, ctx, doc_type_code=DocumentTypeCode.FOOD_ORDER.value,
            lines=lines, doc_date=doc_date, extra_data=json.dumps(extra),
        )

    def set_status(
        self, session: Session, ctx: SecurityContext, order_id: int, status: FoodOrderStatus
    ) -> Document:
        ctx.require(Permissions.EDIT)
        doc = session.get(Document, order_id)
        if doc is None:
            raise NotFoundError(f"Order {order_id} not found.")
        extra = json.loads(doc.extra_data or "{}")
        extra["order_status"] = status.value
        doc.extra_data = json.dumps(extra)
        session.flush()
        return doc

    def consume_ingredients(
        self, session: Session, order_id: int, warehouse_id: int | None = None
    ) -> None:
        """Explode each menu line into ingredient stock-out movements."""
        doc = session.get(Document, order_id)
        if doc is None:
            raise NotFoundError(f"Order {order_id} not found.")
        if warehouse_id is None:
            wh = self.inventory.default_warehouse(session)
            warehouse_id = wh.id if wh else None
        if warehouse_id is None:
            return
        for line in doc.lines:
            if line.item_id is None:
                continue
            recipes = session.execute(
                select(MenuRecipe).where(MenuRecipe.menu_item_id == line.item_id)
            ).scalars()
            for recipe in recipes:
                consumed = money(recipe.quantity) * money(line.quantity)
                self.inventory.record_movement(
                    session, item_id=recipe.ingredient_item_id,
                    warehouse_id=warehouse_id, quantity=money(consumed) * -1,
                    reason="food_ingredient", document_id=doc.id,
                )

    def pay_order(
        self, session: Session, ctx: SecurityContext, *,
        order_id: int, account_id: int, amount: Decimal | int | str,
    ):
        payment = self.payments.record(
            session, ctx, direction="RECEIPT", account_id=account_id,
            amount=amount, document_id=order_id,
        )
        self.consume_ingredients(session, order_id)
        self.set_status(session, ctx, order_id, FoodOrderStatus.PAID)
        return payment
