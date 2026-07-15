"""Profile-aware dashboard with KPI tiles."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QGridLayout, QLabel, QVBoxLayout, QWidget

from zenith.app.bootstrap import ApplicationContext
from zenith.core.database.base import money
from zenith.core.reporting import ReportService


def _tile(title: str, value: str) -> QWidget:
    card = QWidget()
    card.setStyleSheet(
        "background:#ffffff; border:1px solid #e5e7eb; border-radius:10px; padding:14px;"
    )
    layout = QVBoxLayout(card)
    v = QLabel(value)
    v.setStyleSheet("font-size:24px; font-weight:700; color:#2563eb;")
    t = QLabel(title)
    t.setStyleSheet("color:#555;")
    layout.addWidget(v)
    layout.addWidget(t)
    return card


# Which KPI tiles each parent-engine dashboard shows.
_DASHBOARD_TILES = {
    "retail": ["today_sales", "inventory_value", "low_stock", "cash"],
    "restaurant": ["today_sales", "inventory_value", "cash"],
    "repair": ["open_repairs", "today_sales", "cash"],
    "education": ["students", "outstanding_fees", "cash"],
    "generic": ["today_sales", "cash"],
}


class DashboardScreen(QWidget):
    def __init__(self, context: ApplicationContext) -> None:
        super().__init__()
        self._ctx = context
        self._reports = ReportService()

        root = QVBoxLayout(self)
        heading = QLabel(f"{context.profile.display_name} — Dashboard")
        heading.setStyleSheet("font-size:22px; font-weight:700;")
        root.addWidget(heading)

        grid = QGridLayout()
        tiles = self._compute()
        for index, (title, value) in enumerate(tiles):
            grid.addWidget(_tile(title, value), index // 2, index % 2)
        root.addLayout(grid)
        root.addStretch(1)

    def _compute(self) -> list[tuple[str, str]]:
        dash = self._ctx.profile.dashboard
        wanted = _DASHBOARD_TILES.get(dash, _DASHBOARD_TILES["generic"])
        tiles: list[tuple[str, str]] = []
        ctx = self._ctx.security
        with self._ctx.database.session() as s:
            for key in wanted:
                try:
                    tiles.append(self._tile_value(s, ctx, key))
                except Exception:
                    tiles.append((key.replace("_", " ").title(), "—"))
        return tiles

    def _tile_value(self, s, ctx, key: str) -> tuple[str, str]:
        if key == "today_sales":
            r = self._reports.daily_sales(s, ctx)
            return ("Total Sales", str(r.totals.get("Total", money(0))))
        if key == "inventory_value":
            r = self._reports.inventory_balance(s, ctx)
            return ("Inventory Value", str(r.totals.get("Value", money(0))))
        if key == "low_stock":
            r = self._reports.low_stock(s, ctx)
            return ("Low-Stock Items", str(r.row_count))
        if key == "cash":
            from zenith.core.models.finance import Account
            from zenith.modules.payments import PaymentService

            total = money(0)
            for acc in s.query(Account).all():
                total += PaymentService().account_balance(s, acc.id)
            return ("Cash Balance", str(total))
        if key == "open_repairs":
            from zenith.app.constants import DocumentTypeCode
            from zenith.core.models.documents import Document

            count = s.query(Document).filter(
                Document.doc_type_code == DocumentTypeCode.REPAIR_ORDER.value
            ).count()
            return ("Repairs", str(count))
        if key == "students":
            from zenith.core.models.parties import PartyRole

            count = s.query(PartyRole).filter(PartyRole.role_code == "STUDENT").count()
            return ("Students", str(count))
        if key == "outstanding_fees":
            return ("Outstanding Fees", "—")
        return (key.replace("_", " ").title(), "—")
