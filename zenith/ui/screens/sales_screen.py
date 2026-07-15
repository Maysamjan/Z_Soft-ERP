"""Sales screen: list sale invoices and create a new sale (line items → post)."""

from __future__ import annotations

from decimal import Decimal

from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from zenith.app.bootstrap import ApplicationContext
from zenith.app.constants import DocumentTypeCode
from zenith.core.database.base import money
from zenith.core.errors import ZenithError
from zenith.core.models.catalog import Item
from zenith.core.models.documents import Document
from zenith.core.models.parties import Party, PartyRole
from zenith.core.printing import PrintService
from zenith.engines.retail import RetailEngine
from zenith.modules.documents import LineInput
from zenith.ui.framework.list_screen import ListScreen


class NewSaleDialog(QDialog):
    def __init__(self, context: ApplicationContext) -> None:
        super().__init__()
        self._ctx = context
        self.setWindowTitle("New Sale")
        self.setMinimumWidth(560)
        self._lines: list[LineInput] = []

        root = QVBoxLayout(self)
        top = QHBoxLayout()
        top.addWidget(QLabel("Customer:"))
        self.customer = QComboBox()
        self._load_customers()
        top.addWidget(self.customer, 1)
        root.addLayout(top)

        add_row = QHBoxLayout()
        self.item = QComboBox()
        self._load_items()
        self.qty = QDoubleSpinBox()
        self.qty.setRange(0.01, 1_000_000)
        self.qty.setValue(1)
        self.price = QDoubleSpinBox()
        self.price.setRange(0, 100_000_000)
        self.price.setDecimals(2)
        add_btn = QPushButton("Add line")
        add_btn.clicked.connect(self._add_line)
        self.item.currentIndexChanged.connect(self._sync_price)
        add_row.addWidget(self.item, 2)
        add_row.addWidget(QLabel("Qty"))
        add_row.addWidget(self.qty)
        add_row.addWidget(QLabel("Price"))
        add_row.addWidget(self.price)
        add_row.addWidget(add_btn)
        root.addLayout(add_row)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Item", "Qty", "Price", "Total"])
        root.addWidget(self.table)

        self.total_label = QLabel("Total: 0.00")
        self.total_label.setStyleSheet("font-weight:700;")
        root.addWidget(self.total_label)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)
        self._sync_price()

    def _load_customers(self) -> None:
        with self._ctx.database.session() as s:
            self.customer.addItem("Walk-in", None)
            for role in s.query(PartyRole).filter(PartyRole.role_code == "CUSTOMER"):
                party = role.party
                if party and not party.is_deleted:
                    self.customer.addItem(party.name, party.id)

    def _load_items(self) -> None:
        self._item_prices: dict[int, Decimal] = {}
        with self._ctx.database.session() as s:
            for item in s.query(Item).filter(Item.is_deleted.is_(False), Item.is_active.is_(True)):
                self.item.addItem(f"{item.name}", item.id)
                self._item_prices[item.id] = money(item.sale_price)

    def _sync_price(self) -> None:
        item_id = self.item.currentData()
        if item_id in getattr(self, "_item_prices", {}):
            self.price.setValue(float(self._item_prices[item_id]))

    def _add_line(self) -> None:
        item_id = self.item.currentData()
        if item_id is None:
            return
        qty = money(self.qty.value())
        price = money(self.price.value())
        self._lines.append(LineInput(item_id=item_id, quantity=qty, unit_price=price))
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setItem(row, 0, QTableWidgetItem(self.item.currentText()))
        self.table.setItem(row, 1, QTableWidgetItem(str(qty)))
        self.table.setItem(row, 2, QTableWidgetItem(str(price)))
        self.table.setItem(row, 3, QTableWidgetItem(str(money(qty * price))))
        self._refresh_total()

    def _refresh_total(self) -> None:
        total = sum((li.line_total() for li in self._lines), money(0))
        self.total_label.setText(f"Total: {money(total)}")

    def line_inputs(self) -> list[LineInput]:
        return self._lines

    def customer_id(self):
        return self.customer.currentData()


class SalesScreen(QWidget):
    def __init__(self, context: ApplicationContext) -> None:
        super().__init__()
        self._ctx = context
        self._engine = RetailEngine()
        self._print = PrintService()

        layout = QVBoxLayout(self)
        self.list = ListScreen(
            title="Sales",
            columns=["Number", "Date", "Customer", "Total", "Status"],
            load=self._load,
            on_new=self._new,
            on_print=self._print_doc,
            can_create=context.security.has("CREATE") if context.security else True,
        )
        layout.addWidget(self.list)

    def _load(self, term: str, page: int):
        with self._ctx.database.session() as s:
            query = s.query(Document).filter(
                Document.doc_type_code == DocumentTypeCode.SALE.value,
                Document.is_deleted.is_(False),
            ).order_by(Document.id.desc()).limit(25).offset(page * 25)
            rows, ids = [], []
            for doc in query:
                party = s.get(Party, doc.party_id) if doc.party_id else None
                if term and term.lower() not in (doc.number or "").lower():
                    continue
                rows.append([doc.number, doc.doc_date.isoformat(),
                             party.name if party else "Walk-in",
                             str(doc.grand_total), doc.status])
                ids.append(doc.id)
            return rows, ids

    def _new(self) -> None:
        dialog = NewSaleDialog(self._ctx)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        lines = dialog.line_inputs()
        if not lines:
            QMessageBox.information(self, "New Sale", "Add at least one line.")
            return
        try:
            with self._ctx.database.unit_of_work() as s:
                self._engine.sale(s, self._ctx.security,
                                  customer_id=dialog.customer_id(), lines=lines)
        except ZenithError as exc:
            QMessageBox.warning(self, "Could not post sale", str(exc))
            return
        self.list.reload()

    def _print_doc(self, doc_id) -> None:
        from pathlib import Path

        out = Path(self._ctx.paths.attachments) / f"invoice_{doc_id}.html"
        try:
            with self._ctx.database.session() as s:
                self._print.save_html(s, self._ctx.security, doc_id, out)
        except ZenithError as exc:
            QMessageBox.warning(self, "Print", str(exc))
            return
        QMessageBox.information(self, "Print", f"Invoice saved to {out}")
