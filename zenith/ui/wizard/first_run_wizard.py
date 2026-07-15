"""First-run setup wizard (thin UI over :class:`SetupService`).

The wizard only collects input and delegates every side effect to
``SetupService.run`` — no database or migration logic lives in the UI.
"""

from __future__ import annotations

import logging

from PyQt6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
    QWizard,
    QWizardPage,
)

from zenith.app.constants import BusinessCategory
from zenith.app.paths import AppPaths
from zenith.core.errors import ZenithError
from zenith.profiles.registry import ProfileRegistry
from zenith.setup import SetupRequest, SetupService

logger = logging.getLogger(__name__)


class _LanguagePage(QWizardPage):
    def __init__(self) -> None:
        super().__init__()
        self.setTitle("Language / زبان")
        layout = QFormLayout(self)
        self.language = QComboBox()
        self.language.addItem("دری (Dari)", "fa")
        self.language.addItem("English", "en")
        layout.addRow("Language", self.language)


class _CategoryPage(QWizardPage):
    def __init__(self) -> None:
        super().__init__()
        self.setTitle("Business Category")
        layout = QFormLayout(self)
        self.category = QComboBox()
        for cat in BusinessCategory:
            self.category.addItem(cat.value.title(), cat.value)
        layout.addRow("Category", self.category)


class _ProfilePage(QWizardPage):
    def __init__(self, registry: ProfileRegistry) -> None:
        super().__init__()
        self._registry = registry
        self.setTitle("Business Profile")
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Select your exact business type:"))
        self.profile = QComboBox()
        layout.addWidget(self.profile)

    def initializePage(self) -> None:
        category = self.wizard().property("category")
        self.profile.clear()
        for definition in self._registry.by_category().get(category, []):
            self.profile.addItem(definition.display_name, definition.profile_code)
        # Preselect the installer-chosen profile when available.
        preselect = self.wizard().property("preselect_profile")
        if preselect:
            idx = self.profile.findData(preselect)
            if idx >= 0:
                self.profile.setCurrentIndex(idx)


class _BusinessPage(QWizardPage):
    def __init__(self) -> None:
        super().__init__()
        self.setTitle("Business Information")
        layout = QFormLayout(self)
        self.business_name = QLineEdit()
        self.owner = QLineEdit()
        self.phone = QLineEdit()
        self.currency = QComboBox()
        self.currency.addItems(["AFN", "USD", "PKR", "IRR"])
        self.admin_user = QLineEdit("admin")
        self.admin_pass = QLineEdit()
        self.admin_pass.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addRow("Business name", self.business_name)
        layout.addRow("Owner", self.owner)
        layout.addRow("Phone", self.phone)
        layout.addRow("Primary currency", self.currency)
        layout.addRow("Admin username", self.admin_user)
        layout.addRow("Admin password", self.admin_pass)


class FirstRunWizard(QWizard):
    def __init__(self, paths: AppPaths) -> None:
        super().__init__()
        self._paths = paths
        self._registry = ProfileRegistry()
        self.setWindowTitle("Welcome to Zenith Business ERP")

        self._language = _LanguagePage()
        self._category = _CategoryPage()
        self._profile = _ProfilePage(self._registry)
        self._business = _BusinessPage()
        for page in (self._language, self._category, self._profile, self._business):
            self.addPage(page)

        self._category.category.currentIndexChanged.connect(self._sync_category)
        self._sync_category()
        self._apply_install_config()

    def _apply_install_config(self) -> None:
        """Pre-fill the wizard from the installer-written config, if present."""
        from zenith.app.install_config import read_install_config

        config = read_install_config(self._paths)
        if config is None:
            return
        if config.category:
            idx = self._category.category.findData(config.category)
            if idx >= 0:
                self._category.category.setCurrentIndex(idx)
        if config.language:
            lang_idx = self._language.language.findData(config.language)
            if lang_idx >= 0:
                self._language.language.setCurrentIndex(lang_idx)
        if config.profile_code:
            self.setProperty("preselect_profile", config.profile_code)
        self._sync_category()

    def _sync_category(self) -> None:
        self.setProperty("category", self._category.category.currentData())

    def accept(self) -> None:  # noqa: D401
        request = SetupRequest(
            profile_code=self._profile.profile.currentData(),
            business_name=self._business.business_name.text(),
            owner_name=self._business.owner.text() or None,
            phone=self._business.phone.text() or None,
            language=self._language.language.currentData(),
            primary_currency=self._business.currency.currentText(),
            admin_username=self._business.admin_user.text(),
            admin_password=self._business.admin_pass.text(),
        )
        try:
            SetupService(self._paths).run(request)
        except ZenithError as exc:
            QMessageBox.critical(self, "Setup failed", str(exc))
            return
        super().accept()
