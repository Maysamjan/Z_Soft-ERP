"""Login dialog."""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QDialog,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from zenith.app.bootstrap import ApplicationContext
from zenith.core.authentication import AuthService
from zenith.core.errors import AuthenticationError


class LoginDialog(QDialog):
    def __init__(self, context: ApplicationContext) -> None:
        super().__init__()
        self._context = context
        self._auth = AuthService()
        t = context.translator.t
        self.setWindowTitle(t("login.title", "Sign in"))

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(t("app.title", "Zenith Business ERP")))
        form = QFormLayout()
        self.username = QLineEdit()
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow(t("login.username", "Username"), self.username)
        form.addRow(t("login.password", "Password"), self.password)
        layout.addLayout(form)

        submit = QPushButton(t("login.submit", "Sign in"))
        submit.clicked.connect(self._attempt_login)
        layout.addWidget(submit)

    def _attempt_login(self) -> None:
        try:
            with self._context.database.unit_of_work() as session:
                ctx = self._auth.login(
                    session, self.username.text(), self.password.text()
                )
            self._context.security = ctx
            self.accept()
        except AuthenticationError as exc:
            QMessageBox.warning(self, "Login", str(exc))
