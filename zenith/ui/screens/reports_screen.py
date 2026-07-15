"""Reports screen: run a report, view it, export to CSV/Excel/PDF."""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from zenith.app.bootstrap import ApplicationContext
from zenith.core.errors import ZenithError
from zenith.core.reporting import ReportService, export_report
from zenith.ui.framework.table_model import SimpleTableModel

# Reports that need no extra parameters (shown in the picker).
_SIMPLE_REPORTS = [
    ("daily_sales", "Daily Sales"),
    ("sales_by_item", "Sales by Item"),
    ("best_selling", "Best-Selling Items"),
    ("purchases", "Purchases"),
    ("inventory", "Inventory Balance"),
    ("low_stock", "Low Stock"),
    ("expiring_stock", "Expiring Stock"),
    ("profit", "Gross Profit"),
    ("expenses", "Expenses"),
    ("payments", "Payments"),
]


class ReportsScreen(QWidget):
    def __init__(self, context: ApplicationContext) -> None:
        super().__init__()
        self._ctx = context
        self._service = ReportService()
        self._result = None

        root = QVBoxLayout(self)
        heading = QLabel("Reports")
        heading.setStyleSheet("font-size: 20px; font-weight: 600;")
        root.addWidget(heading)

        bar = QHBoxLayout()
        self.picker = QComboBox()
        for code, label in _SIMPLE_REPORTS:
            self.picker.addItem(label, code)
        bar.addWidget(self.picker)
        run_btn = QPushButton("Run")
        run_btn.clicked.connect(self._run)
        bar.addWidget(run_btn)
        for label, fmt in [("CSV", "csv"), ("Excel", "xlsx"), ("PDF", "pdf")]:
            btn = QPushButton(f"Export {label}")
            btn.clicked.connect(lambda _=False, f=fmt: self._export(f))
            bar.addWidget(btn)
        bar.addStretch(1)
        root.addLayout(bar)

        self.table = QTableView()
        self.model = SimpleTableModel([])
        self.table.setModel(self.model)
        root.addWidget(self.table)
        self.status = QLabel("")
        root.addWidget(self.status)

    def _run(self) -> None:
        code = self.picker.currentData()
        try:
            with self._ctx.database.session() as s:
                self._result = self._service.run(s, self._ctx.security, code)
        except ZenithError as exc:
            QMessageBox.warning(self, "Report", str(exc))
            return
        self.model = SimpleTableModel(self._result.columns, self._result.rows)
        self.table.setModel(self.model)
        totals = "  ".join(f"{k}: {v}" for k, v in self._result.totals.items())
        self.status.setText(f"{self._result.row_count} rows.  {totals}")

    def _export(self, fmt: str) -> None:
        if self._result is None:
            QMessageBox.information(self, "Export", "Run a report first.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export report", f"{self._result.code}.{fmt}")
        if not path:
            return
        try:
            export_report(self._result, path, fmt)
        except ZenithError as exc:
            QMessageBox.warning(self, "Export", str(exc))
            return
        QMessageBox.information(self, "Export", f"Saved to {path}")
