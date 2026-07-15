"""Aggregates every ORM model so ``Base.metadata`` is fully populated.

Importing :mod:`zenith.core.models` is enough to register all tables with the
declarative metadata used by the migration engine's ``create_all``.
"""

from zenith.core.database.base import Base
from zenith.core.models.audit import (
    Attachment,
    AuditLog,
    PrintTemplate,
    ReportDefinition,
)
from zenith.core.models.auth import (
    Permission,
    Role,
    RolePermission,
    User,
    UserRole,
)
from zenith.core.models.catalog import (
    Category,
    Item,
    ItemAttribute,
    ItemVariant,
    Unit,
)
from zenith.core.models.documents import (
    Document,
    DocumentLine,
    DocumentStatus,
    DocumentType,
)
from zenith.core.models.finance import (
    Account,
    AccountTransaction,
    Expense,
    ExpenseCategory,
    Payment,
)
from zenith.core.models.inventory import StockTransaction, Warehouse
from zenith.core.models.serialization import SerialUnit
from zenith.core.models.organization import Branch, Business
from zenith.core.models.parties import (
    Party,
    PartyAddress,
    PartyContact,
    PartyRole,
)
from zenith.core.models.settings import Currency, ExchangeRate, Setting
from zenith.core.models.system import (
    BackupHistory,
    BusinessProfileRow,
    InstalledModule,
    LicenseInformation,
    MigrationHistory,
    ProfileVersion,
    SystemVersion,
)

__all__ = [
    "Base",
    # system
    "SystemVersion",
    "MigrationHistory",
    "BusinessProfileRow",
    "ProfileVersion",
    "InstalledModule",
    "LicenseInformation",
    "BackupHistory",
    # organization
    "Business",
    "Branch",
    # auth
    "User",
    "Role",
    "Permission",
    "UserRole",
    "RolePermission",
    # settings
    "Setting",
    "Currency",
    "ExchangeRate",
    # audit / docs meta
    "AuditLog",
    "Attachment",
    "PrintTemplate",
    "ReportDefinition",
    # parties
    "Party",
    "PartyRole",
    "PartyAddress",
    "PartyContact",
    # catalog
    "Category",
    "Unit",
    "Item",
    "ItemVariant",
    "ItemAttribute",
    # inventory
    "Warehouse",
    "StockTransaction",
    "SerialUnit",
    # documents
    "DocumentType",
    "DocumentStatus",
    "Document",
    "DocumentLine",
    # finance
    "Account",
    "AccountTransaction",
    "Payment",
    "ExpenseCategory",
    "Expense",
]
