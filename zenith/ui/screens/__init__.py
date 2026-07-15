"""Concrete screens and the module→screen factory used by the main window."""

from __future__ import annotations

from typing import Callable

from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget

from zenith.app.bootstrap import ApplicationContext


def _placeholder(title: str) -> Callable[[ApplicationContext], QWidget]:
    def factory(_context: ApplicationContext) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        heading = QLabel(title)
        heading.setStyleSheet("font-size:20px; font-weight:600;")
        layout.addWidget(heading)
        layout.addWidget(QLabel("This module is enabled for your business profile."))
        layout.addStretch(1)
        return w
    return factory


def build_screen(module_code: str, context: ApplicationContext) -> QWidget:
    """Return the screen widget for a module, falling back to a placeholder."""
    # Imported lazily so importing the package does not import every screen.
    from zenith.ui.screens.business_setup_screen import BusinessSetupScreen
    from zenith.ui.screens.dashboard_screen import DashboardScreen
    from zenith.ui.screens.items_screen import ItemsScreen
    from zenith.ui.screens.parties_screen import PartiesScreen
    from zenith.ui.screens.reports_screen import ReportsScreen
    from zenith.ui.screens.sales_screen import SalesScreen
    from zenith.ui.screens.users_screen import UsersScreen

    factories: dict[str, Callable[[ApplicationContext], QWidget]] = {
        "dashboard": DashboardScreen,
        "contacts": lambda c: PartiesScreen(c),
        "catalog": ItemsScreen,
        "sales": SalesScreen,
        "reporting": ReportsScreen,
        "settings": lambda c: SettingsHub(c),
    }
    factory = factories.get(module_code)
    if factory is None:
        # Unbuilt modules get an informative placeholder (never a dead button).
        from zenith.modules.module_registry import MODULE_CATALOG

        spec = MODULE_CATALOG.get(module_code)
        return _placeholder(spec.label if spec else module_code.title())(context)
    return factory(context)


class SettingsHub(QWidget):
    """Settings landing page linking to business setup and user management."""

    def __init__(self, context: ApplicationContext) -> None:
        super().__init__()
        from PyQt6.QtWidgets import QTabWidget, QVBoxLayout

        from zenith.ui.screens.business_setup_screen import BusinessSetupScreen
        from zenith.ui.screens.users_screen import UsersScreen

        layout = QVBoxLayout(self)
        tabs = QTabWidget()
        tabs.addTab(BusinessSetupScreen(context), "Business")
        tabs.addTab(UsersScreen(context), "Users")
        layout.addWidget(tabs)
