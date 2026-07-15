"""Business information settings screen."""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy import select

from zenith.app.bootstrap import ApplicationContext
from zenith.core.authorization import Permissions
from zenith.core.errors import AuthorizationError
from zenith.core.models.organization import Business


class BusinessSetupScreen(QWidget):
    def __init__(self, context: ApplicationContext) -> None:
        super().__init__()
        self._ctx = context

        root = QVBoxLayout(self)
        heading = QLabel("Business Information")
        heading.setStyleSheet("font-size: 20px; font-weight: 600;")
        root.addWidget(heading)

        form = QFormLayout()
        self.name = QLineEdit()
        self.owner = QLineEdit()
        self.phone = QLineEdit()
        self.email = QLineEdit()
        self.address = QLineEdit()
        self.currency = QLineEdit()
        for label, widget in [
            ("Business name", self.name), ("Owner", self.owner), ("Phone", self.phone),
            ("Email", self.email), ("Address", self.address), ("Primary currency", self.currency),
        ]:
            form.addRow(label, widget)
        root.addLayout(form)

        actions = QHBoxLayout()
        actions.addStretch(1)
        self.save_btn = QPushButton("Save")
        self.save_btn.clicked.connect(self._save)
        actions.addWidget(self.save_btn)
        root.addLayout(actions)
        root.addStretch(1)

        self._load()

    def _business(self, session) -> Business | None:
        return session.execute(select(Business)).scalars().first()

    def _load(self) -> None:
        with self._ctx.database.session() as s:
            biz = self._business(s)
            if biz is None:
                return
            self.name.setText(biz.name or "")
            self.owner.setText(biz.owner_name or "")
            self.phone.setText(biz.phone or "")
            self.email.setText(biz.email or "")
            self.address.setText(biz.address or "")
            self.currency.setText(biz.primary_currency or "AFN")

    def _save(self) -> None:
        try:
            if self._ctx.security:
                self._ctx.security.require(Permissions.MANAGE_SETTINGS)
        except AuthorizationError as exc:
            QMessageBox.warning(self, "Not allowed", str(exc))
            return
        with self._ctx.database.unit_of_work() as s:
            biz = self._business(s)
            if biz is None:
                QMessageBox.warning(self, "Error", "No business record found.")
                return
            biz.name = self.name.text().strip() or biz.name
            biz.owner_name = self.owner.text().strip() or None
            biz.phone = self.phone.text().strip() or None
            biz.email = self.email.text().strip() or None
            biz.address = self.address.text().strip() or None
            biz.primary_currency = self.currency.text().strip() or biz.primary_currency
        QMessageBox.information(self, "Saved", "Business information updated.")
