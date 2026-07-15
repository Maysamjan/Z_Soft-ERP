"""Report service — real queries over the live database.

Each report returns a :class:`ReportResult` (columns + rows + totals) that the
UI can display and the exporters can render to CSV/Excel/PDF. Reports are
permission-checked: profit/cost reports require ``VIEW_PROFIT`` / ``VIEW_COST``.
Monetary aggregation is done in Python from :class:`~decimal.Decimal` values so
results are exact on any backend.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from zenith.app.constants import DocumentStatusCode, DocumentTypeCode
from zenith.core.authorization import Permissions
from zenith.core.authorization.security_context import SecurityContext
from zenith.core.database.base import money
from zenith.core.errors import ValidationError
from zenith.core.models.catalog import Item
from zenith.core.models.documents import Document, DocumentLine
from zenith.core.models.finance import Account, AccountTransaction, Expense, Payment
from zenith.core.models.parties import Party
from zenith.core.reporting.models import ReportResult
from zenith.modules.inventory import InventoryService

_APPROVED = DocumentStatusCode.APPROVED.value


class ReportService:
    def __init__(self, inventory: InventoryService | None = None) -> None:
        self._inventory = inventory or InventoryService()

    # -- dispatch --------------------------------------------------------
    def run(
        self, session: Session, ctx: SecurityContext, code: str, **filters
    ) -> ReportResult:
        ctx.require(Permissions.VIEW)
        builders: dict[str, Callable[..., ReportResult]] = {
            "daily_sales": self.daily_sales,
            "sales_by_item": self.sales_by_item,
            "best_selling": self.best_selling,
            "purchases": self.purchases,
            "inventory": self.inventory_balance,
            "inventory_balance": self.inventory_balance,
            "low_stock": self.low_stock,
            "expiring_stock": self.expiring_stock,
            "customer_statement": self.customer_statement,
            "supplier_statement": self.supplier_statement,
            "profit": self.profit,
            "expenses": self.expenses,
            "cash_statement": self.cash_statement,
            "payments": self.payments_report,
        }
        builder = builders.get(code)
        if builder is None:
            raise ValidationError(f"Unknown report '{code}'.")
        return builder(session, ctx, **filters)

    # -- helpers ---------------------------------------------------------
    def _approved(self, session: Session, type_code: str, date_from, date_to):
        stmt = select(Document).where(
            Document.doc_type_code == type_code,
            Document.status == _APPROVED,
            Document.is_deleted.is_(False),
        )
        if date_from:
            stmt = stmt.where(Document.doc_date >= date_from)
        if date_to:
            stmt = stmt.where(Document.doc_date <= date_to)
        return session.execute(stmt).scalars().all()

    # -- sales -----------------------------------------------------------
    def daily_sales(self, session, ctx, *, date_from: date | None = None,
                    date_to: date | None = None, **_) -> ReportResult:
        by_day: dict[date, dict] = {}
        for doc in self._approved(session, DocumentTypeCode.SALE.value, date_from, date_to):
            entry = by_day.setdefault(doc.doc_date, {"count": 0, "total": money(0)})
            entry["count"] += 1
            entry["total"] += money(doc.grand_total)
        rows = [[d.isoformat(), v["count"], v["total"]] for d, v in sorted(by_day.items())]
        total = sum((r[2] for r in rows), money(0))
        return ReportResult("daily_sales", "Daily Sales", ["Date", "Invoices", "Total"],
                            rows, {"Total": total})

    def sales_by_item(self, session, ctx, *, date_from=None, date_to=None, **_) -> ReportResult:
        agg: dict[int, dict] = {}
        docs = self._approved(session, DocumentTypeCode.SALE.value, date_from, date_to)
        doc_ids = [d.id for d in docs]
        if doc_ids:
            lines = session.execute(
                select(DocumentLine).where(DocumentLine.document_id.in_(doc_ids))
            ).scalars()
            for line in lines:
                if line.item_id is None:
                    continue
                entry = agg.setdefault(line.item_id, {"qty": money(0), "total": money(0)})
                entry["qty"] += money(line.quantity)
                entry["total"] += money(line.line_total)
        rows = []
        for item_id, v in agg.items():
            item = session.get(Item, item_id)
            rows.append([item.name if item else item_id, v["qty"], v["total"]])
        rows.sort(key=lambda r: r[2], reverse=True)
        total = sum((r[2] for r in rows), money(0))
        return ReportResult("sales_by_item", "Sales by Item",
                            ["Item", "Quantity", "Total"], rows, {"Total": total})

    def best_selling(self, session, ctx, *, limit: int = 10, **kw) -> ReportResult:
        result = self.sales_by_item(session, ctx, **kw)
        result.code = "best_selling"
        result.title = "Best-Selling Items"
        result.rows = result.rows[:limit]
        return result

    def purchases(self, session, ctx, *, date_from=None, date_to=None, **_) -> ReportResult:
        rows = []
        total = money(0)
        for doc in self._approved(session, DocumentTypeCode.PURCHASE.value, date_from, date_to):
            rows.append([doc.doc_date.isoformat(), doc.number, money(doc.grand_total)])
            total += money(doc.grand_total)
        return ReportResult("purchases", "Purchases", ["Date", "Number", "Total"],
                            rows, {"Total": total})

    # -- profit (restricted) --------------------------------------------
    def profit(self, session, ctx, *, date_from=None, date_to=None, **_) -> ReportResult:
        ctx.require(Permissions.VIEW_PROFIT)
        docs = self._approved(session, DocumentTypeCode.SALE.value, date_from, date_to)
        doc_ids = [d.id for d in docs]
        revenue = cost = money(0)
        rows = []
        if doc_ids:
            for line in session.execute(
                select(DocumentLine).where(DocumentLine.document_id.in_(doc_ids))
            ).scalars():
                line_rev = money(line.line_total)
                line_cost = money(line.unit_cost) * money(line.quantity)
                revenue += line_rev
                cost += line_cost
        gross = money(revenue - cost)
        rows.append(["Revenue", revenue])
        rows.append(["Cost of goods", cost])
        rows.append(["Gross profit", gross])
        return ReportResult("profit", "Gross Profit", ["Metric", "Amount"], rows,
                            {"Gross profit": gross})

    # -- inventory -------------------------------------------------------
    def inventory_balance(self, session, ctx, **_) -> ReportResult:
        rows = []
        total_value = money(0)
        for item in session.execute(select(Item).where(Item.is_deleted.is_(False))).scalars():
            if not item.track_stock:
                continue
            on_hand = self._inventory.stock_on_hand(session, item.id)
            value = money(on_hand * money(item.cost_price))
            total_value += value
            rows.append([item.name, on_hand, money(item.cost_price), value])
        return ReportResult("inventory_balance", "Inventory Balance",
                            ["Item", "On hand", "Cost", "Value"], rows,
                            {"Value": total_value})

    def low_stock(self, session, ctx, **_) -> ReportResult:
        rows = []
        for item_id, on_hand in self._inventory.low_stock_items(session):
            item = session.get(Item, item_id)
            rows.append([item.name, on_hand, money(item.reorder_level)])
        return ReportResult("low_stock", "Low Stock", ["Item", "On hand", "Reorder level"], rows)

    def expiring_stock(self, session, ctx, *, within_days: int = 30, **_) -> ReportResult:
        rows = [
            [e["item_name"], e["batch_number"], e["expiry_date"].isoformat(), e["quantity"]]
            for e in self._inventory.expiring_items(session, within_days)
        ]
        return ReportResult("expiring_stock", "Expiring Stock",
                            ["Item", "Batch", "Expiry", "Quantity"], rows)

    # -- statements ------------------------------------------------------
    def customer_statement(self, session, ctx, *, party_id: int, **_) -> ReportResult:
        return self._statement(session, party_id, "customer_statement", "Customer Statement",
                               sale_type=DocumentTypeCode.SALE.value)

    def supplier_statement(self, session, ctx, *, party_id: int, **_) -> ReportResult:
        return self._statement(session, party_id, "supplier_statement", "Supplier Statement",
                               sale_type=DocumentTypeCode.PURCHASE.value)

    def _statement(self, session, party_id, code, title, *, sale_type) -> ReportResult:
        party = session.get(Party, party_id)
        events: list[tuple] = []
        for doc in session.execute(
            select(Document).where(
                Document.party_id == party_id,
                Document.doc_type_code == sale_type,
                Document.status == _APPROVED,
                Document.is_deleted.is_(False),
            )
        ).scalars():
            events.append((doc.doc_date, f"{sale_type} {doc.number}", money(doc.grand_total), money(0)))
        for pay in session.execute(
            select(Payment).where(Payment.party_id == party_id, Payment.is_deleted.is_(False))
        ).scalars():
            events.append((pay.pay_date, f"{pay.direction} {pay.number}", money(0), money(pay.amount)))
        events.sort(key=lambda e: e[0])
        rows = []
        balance = money(party.opening_balance) if party else money(0)
        for ev_date, desc, debit, credit in events:
            balance = money(balance + debit - credit)
            rows.append([ev_date.isoformat(), desc, debit, credit, balance])
        return ReportResult(code, title, ["Date", "Description", "Debit", "Credit", "Balance"],
                            rows, {"Balance": balance})

    # -- finance ---------------------------------------------------------
    def expenses(self, session, ctx, *, date_from=None, date_to=None, **_) -> ReportResult:
        stmt = select(Expense).where(Expense.is_deleted.is_(False))
        if date_from:
            stmt = stmt.where(Expense.expense_date >= date_from)
        if date_to:
            stmt = stmt.where(Expense.expense_date <= date_to)
        rows = []
        total = money(0)
        for exp in session.execute(stmt).scalars():
            rows.append([exp.expense_date.isoformat(), exp.description or "", money(exp.amount)])
            total += money(exp.amount)
        return ReportResult("expenses", "Expenses", ["Date", "Description", "Amount"], rows,
                            {"Total": total})

    def cash_statement(self, session, ctx, *, account_id: int, **_) -> ReportResult:
        account = session.get(Account, account_id)
        balance = money(account.opening_balance) if account else money(0)
        rows = []
        for txn in session.execute(
            select(AccountTransaction).where(AccountTransaction.account_id == account_id)
            .order_by(AccountTransaction.txn_date, AccountTransaction.id)
        ).scalars():
            balance = money(balance + money(txn.amount))
            rows.append([txn.txn_date.isoformat(), txn.reason, money(txn.amount), balance])
        return ReportResult("cash_statement", "Cash Statement",
                            ["Date", "Reason", "Amount", "Balance"], rows, {"Balance": balance})

    def payments_report(self, session, ctx, *, date_from=None, date_to=None, **_) -> ReportResult:
        stmt = select(Payment).where(Payment.is_deleted.is_(False))
        if date_from:
            stmt = stmt.where(Payment.pay_date >= date_from)
        if date_to:
            stmt = stmt.where(Payment.pay_date <= date_to)
        rows = []
        total = money(0)
        for pay in session.execute(stmt).scalars():
            rows.append([pay.pay_date.isoformat(), pay.direction, pay.number, money(pay.amount)])
            total += money(pay.amount) if pay.direction == "RECEIPT" else money(0)
        return ReportResult("payments", "Payments", ["Date", "Direction", "Number", "Amount"],
                            rows, {"Receipts total": total})
