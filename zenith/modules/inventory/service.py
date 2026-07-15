"""Inventory service.

Stock is a ledger: on-hand is the sum of signed ``stock_transactions``. Money
and quantity are :class:`~decimal.Decimal`, aggregated in Python so the result
is exact regardless of the backing database.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from zenith.core.audit import AuditService
from zenith.core.authorization import Permissions
from zenith.core.authorization.security_context import SecurityContext
from zenith.core.database.base import money
from zenith.core.errors import ValidationError
from zenith.core.models.inventory import StockTransaction, Warehouse


class InventoryService:
    def __init__(self, audit: AuditService | None = None) -> None:
        self._audit = audit or AuditService()

    def create_warehouse(
        self, session: Session, ctx: SecurityContext, code: str, name: str,
        is_default: bool = False, branch_id: int | None = None,
    ) -> Warehouse:
        ctx.require(Permissions.CREATE)
        warehouse = Warehouse(
            code=code, name=name, is_default=is_default, branch_id=branch_id
        )
        session.add(warehouse)
        session.flush()
        return warehouse

    def default_warehouse(self, session: Session) -> Warehouse | None:
        stmt = select(Warehouse).where(Warehouse.is_default.is_(True))
        wh = session.execute(stmt).scalars().first()
        if wh is not None:
            return wh
        return session.execute(select(Warehouse)).scalars().first()

    def record_movement(
        self,
        session: Session,
        *,
        item_id: int,
        warehouse_id: int,
        quantity: Decimal | int | str,
        unit_cost: Decimal | int | str = 0,
        reason: str = "adjustment",
        document_id: int | None = None,
        variant_id: int | None = None,
        batch_number: str | None = None,
        expiry_date: date | None = None,
        serial_number: str | None = None,
    ) -> StockTransaction:
        """Append one signed movement to the ledger. Called inside a UoW."""
        txn = StockTransaction(
            item_id=item_id,
            warehouse_id=warehouse_id,
            quantity=money(quantity),
            unit_cost=money(unit_cost),
            reason=reason,
            document_id=document_id,
            variant_id=variant_id,
            batch_number=batch_number,
            expiry_date=expiry_date,
            serial_number=serial_number,
        )
        session.add(txn)
        session.flush()
        return txn

    def adjust_stock(
        self, session: Session, ctx: SecurityContext, *,
        item_id: int, warehouse_id: int, quantity: Decimal | int | str,
        unit_cost: Decimal | int | str = 0, note: str | None = None,
    ) -> StockTransaction:
        ctx.require(Permissions.EDIT)
        txn = self.record_movement(
            session, item_id=item_id, warehouse_id=warehouse_id,
            quantity=quantity, unit_cost=unit_cost, reason="adjustment",
        )
        self._audit.log(
            session, ctx, "INVENTORY_ADJUST", "item", item_id,
            new_values={"quantity": str(money(quantity)), "note": note},
        )
        return txn

    def stock_on_hand(
        self, session: Session, item_id: int, warehouse_id: int | None = None
    ) -> Decimal:
        stmt = select(StockTransaction.quantity).where(
            StockTransaction.item_id == item_id
        )
        if warehouse_id is not None:
            stmt = stmt.where(StockTransaction.warehouse_id == warehouse_id)
        total = money(0)
        for qty in session.execute(stmt).scalars():
            total += qty
        return total

    def low_stock_items(
        self, session: Session, threshold_field: str = "reorder_level"
    ) -> list[tuple[int, Decimal]]:
        """Return (item_id, on_hand) for items at or below their reorder level."""
        from zenith.core.models.catalog import Item

        result: list[tuple[int, Decimal]] = []
        for item in session.execute(select(Item).where(Item.track_stock.is_(True))).scalars():
            on_hand = self.stock_on_hand(session, item.id)
            if item.reorder_level and on_hand <= item.reorder_level:
                result.append((item.id, on_hand))
        return result

    @staticmethod
    def require_available(
        available: Decimal, requested: Decimal, item_name: str
    ) -> None:
        if requested > available:
            raise ValidationError(
                f"Insufficient stock for '{item_name}': "
                f"have {available}, need {requested}."
            )

    # -- batch / expiry (grocery, supermarket, wholesale) ---------------
    def batch_balances(
        self, session: Session, item_id: int, warehouse_id: int | None = None
    ) -> list[dict]:
        """Return per-batch balances, ordered First-Expire-First-Out."""
        stmt = select(StockTransaction).where(StockTransaction.item_id == item_id)
        if warehouse_id is not None:
            stmt = stmt.where(StockTransaction.warehouse_id == warehouse_id)
        balances: dict[tuple, dict] = {}
        for txn in session.execute(stmt).scalars():
            key = (txn.batch_number, txn.expiry_date)
            entry = balances.setdefault(
                key,
                {"batch_number": txn.batch_number, "expiry_date": txn.expiry_date,
                 "quantity": money(0)},
            )
            entry["quantity"] += money(txn.quantity)
        result = [b for b in balances.values() if b["quantity"] != 0]
        # FEFO: earliest expiry first; batches without expiry go last.
        result.sort(key=lambda b: (b["expiry_date"] is None, b["expiry_date"] or date.max))
        return result

    def fefo_pick(
        self, session: Session, item_id: int, quantity: Decimal | int | str,
        warehouse_id: int | None = None,
    ) -> list[dict]:
        """Suggest which batches to draw ``quantity`` from, First-Expire-First-Out."""
        needed = money(quantity)
        picks: list[dict] = []
        for batch in self.batch_balances(session, item_id, warehouse_id):
            if needed <= 0:
                break
            take = min(batch["quantity"], needed)
            if take > 0:
                picks.append({**batch, "take": take})
                needed -= take
        if needed > 0:
            raise ValidationError("Insufficient batched stock to fulfil the quantity.")
        return picks

    def expiring_items(
        self, session: Session, within_days: int = 30
    ) -> list[dict]:
        """Batches expiring within ``within_days`` that still have stock."""
        from datetime import timedelta

        from zenith.core.models.catalog import Item

        cutoff = date.today() + timedelta(days=within_days)
        result: list[dict] = []
        for item in session.execute(select(Item)).scalars():
            for batch in self.batch_balances(session, item.id):
                if batch["expiry_date"] and batch["expiry_date"] <= cutoff and batch["quantity"] > 0:
                    result.append({"item_id": item.id, "item_name": item.name, **batch})
        result.sort(key=lambda b: b["expiry_date"])
        return result
