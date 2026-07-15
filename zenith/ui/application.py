"""Top-level GUI orchestration."""

from __future__ import annotations

import logging

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QDialog, QMessageBox

from zenith.app.bootstrap import ApplicationContext, bootstrap
from zenith.app.paths import AppPaths
from zenith.app.version import APP_NAME
from zenith.core.authentication import AuthService
from zenith.ui.theme import stylesheet
from zenith.ui.wizard.first_run_wizard import FirstRunWizard
from zenith.ui.windows.login_dialog import LoginDialog
from zenith.ui.windows.main_window import MainWindow

logger = logging.getLogger(__name__)


def run_gui(context: ApplicationContext | None, paths: AppPaths) -> int:
    app = QApplication.instance() or QApplication([])
    app.setApplicationName(APP_NAME)
    app.setStyleSheet(stylesheet(dark=False))

    # First run: show the setup wizard, then bootstrap the freshly created DB.
    if context is None:
        wizard = FirstRunWizard(paths)
        if wizard.exec() != QDialog.DialogCode.Accepted:
            return 0
        context = bootstrap(paths)
        if context is None:
            QMessageBox.critical(None, APP_NAME, "Setup did not complete correctly.")
            return 1

    if context.translator.is_rtl:
        app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

    # Login.
    login = LoginDialog(context)
    if login.exec() != QDialog.DialogCode.Accepted or context.security is None:
        return 0

    window = MainWindow(context)
    window.show()
    return app.exec()
