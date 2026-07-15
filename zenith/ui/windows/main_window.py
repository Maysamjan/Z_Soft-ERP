"""Main application window with a dynamic, profile-driven sidebar.

The sidebar is built from the installed profile's enabled modules only, so
irrelevant menu items never appear. Screens are built lazily the first time
their module is opened (fast startup) and each screen is a real, service-backed
widget — see :mod:`zenith.ui.screens`.
"""

from __future__ import annotations

import logging

from PyQt6.QtWidgets import (
    QButtonGroup,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from zenith.app.bootstrap import ApplicationContext
from zenith.ui.screens import build_screen

logger = logging.getLogger(__name__)


class MainWindow(QWidget):
    def __init__(self, context: ApplicationContext) -> None:
        super().__init__()
        self._context = context
        self._built: dict[int, bool] = {}
        self._module_by_index: dict[int, str] = {}
        t = context.translator.t
        self.setWindowTitle(
            f"{t('app.title', 'Zenith Business ERP')} — {context.profile.display_name}"
        )
        self.resize(1180, 760)

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        sidebar = QWidget()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(220)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(0, 12, 0, 12)
        side_layout.setSpacing(2)

        brand = QLabel(context.profile.display_name)
        brand.setStyleSheet("color:#93c5fd; padding:8px 16px; font-weight:700;")
        side_layout.addWidget(brand)

        self._stack = QStackedWidget()
        self._buttons = QButtonGroup(self)
        self._buttons.setExclusive(True)

        for index, spec in enumerate(context.modules.specs()):
            label = t(f"menu.{spec.code}", spec.label)
            button = QPushButton(label)
            button.setCheckable(True)
            button.clicked.connect(lambda _=False, i=index: self._activate(i))
            self._buttons.addButton(button, index)
            side_layout.addWidget(button)
            # Placeholder container replaced on first activation.
            self._stack.addWidget(QWidget())
            self._module_by_index[index] = spec.code
        side_layout.addStretch(1)

        self._status = QLabel()
        self._status.setStyleSheet("color:#9ca3af; padding:8px 16px; font-size:11px;")
        user = context.security.username if context.security else "—"
        self._status.setText(f"User: {user}")
        side_layout.addWidget(self._status)

        root.addWidget(sidebar)
        root.addWidget(self._stack, 1)

        if self._buttons.buttons():
            self._buttons.buttons()[0].setChecked(True)
            self._activate(0)

    def _activate(self, index: int) -> None:
        if not self._built.get(index):
            module_code = self._module_by_index[index]
            try:
                widget = build_screen(module_code, self._context)
            except Exception as exc:  # never crash the whole app on one screen
                logger.exception("Failed to build screen '%s'", module_code)
                widget = QLabel(f"Could not load '{module_code}': {exc}")
            old = self._stack.widget(index)
            self._stack.insertWidget(index, widget)
            self._stack.removeWidget(old)
            self._built[index] = True
        self._stack.setCurrentIndex(index)
