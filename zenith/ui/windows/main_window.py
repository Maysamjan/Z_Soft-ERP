"""Main application window with a dynamic, profile-driven sidebar."""

from __future__ import annotations

from PyQt6.QtCore import Qt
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
from zenith.modules.module_registry import MODULE_CATALOG


class _Placeholder(QWidget):
    """Generic module page. Real module pages replace these incrementally."""

    def __init__(self, title: str) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        heading = QLabel(title)
        heading.setStyleSheet("font-size: 20px; font-weight: 600;")
        layout.addWidget(heading)
        layout.addWidget(QLabel("This module is enabled for your business profile."))
        layout.addStretch(1)


class MainWindow(QWidget):
    def __init__(self, context: ApplicationContext) -> None:
        super().__init__()
        self._context = context
        t = context.translator.t
        self.setWindowTitle(
            f"{t('app.title', 'Zenith Business ERP')} — {context.profile.display_name}"
        )
        self.resize(1100, 720)

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        sidebar = QWidget()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(220)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(0, 12, 0, 12)
        side_layout.setSpacing(2)

        self._stack = QStackedWidget()
        self._buttons = QButtonGroup(self)
        self._buttons.setExclusive(True)

        # Build the sidebar dynamically from the enabled modules only.
        for index, spec in enumerate(context.modules.specs()):
            label = t(f"menu.{spec.code}", spec.label)
            button = QPushButton(label)
            button.setCheckable(True)
            button.clicked.connect(lambda _=False, i=index: self._stack.setCurrentIndex(i))
            self._buttons.addButton(button, index)
            side_layout.addWidget(button)
            self._stack.addWidget(_Placeholder(label))
        side_layout.addStretch(1)

        if self._buttons.buttons():
            self._buttons.buttons()[0].setChecked(True)

        root.addWidget(sidebar)
        root.addWidget(self._stack, 1)
