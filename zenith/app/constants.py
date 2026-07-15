"""Application-wide constants and enumerations that are not persisted models.

Keeping these centralised avoids "magic strings" scattered across the codebase
and gives a single place to extend document types, statuses and permissions.
"""

from __future__ import annotations

from enum import Enum


class BusinessCategory(str, Enum):
    """Top-level parent business engines (logical module groups)."""

    RETAIL = "retail"
    FOOD = "food"
    REPAIR = "repair"
    EDUCATION = "education"


class DateSystem(str, Enum):
    SOLAR_HIJRI = "solar_hijri"
    GREGORIAN = "gregorian"


class Language(str, Enum):
    DARI = "fa"       # Dari (primary)
    ENGLISH = "en"
    # Pashto ("ps") is intentionally reserved but not enabled yet.


# Default currencies shipped with every installation.
DEFAULT_CURRENCIES = (
    ("AFN", "Afghani", "؋", 2),
    ("USD", "US Dollar", "$", 2),
    ("PKR", "Pakistani Rupee", "₨", 2),
    ("IRR", "Iranian Rial", "﷼", 0),
)


class DocumentTypeCode(str, Enum):
    """Canonical document types understood by the transaction engine."""

    SALE = "SALE"
    PURCHASE = "PURCHASE"
    SALE_RETURN = "SALE_RETURN"
    PURCHASE_RETURN = "PURCHASE_RETURN"
    QUOTATION = "QUOTATION"
    SALES_ORDER = "SALES_ORDER"
    PURCHASE_ORDER = "PURCHASE_ORDER"
    RECEIPT = "RECEIPT"
    PAYMENT = "PAYMENT"
    EXPENSE = "EXPENSE"
    INCOME = "INCOME"
    STOCK_TRANSFER = "STOCK_TRANSFER"
    STOCK_ADJUSTMENT = "STOCK_ADJUSTMENT"
    SERVICE_ORDER = "SERVICE_ORDER"
    REPAIR_ORDER = "REPAIR_ORDER"
    FOOD_ORDER = "FOOD_ORDER"


class DocumentStatusCode(str, Enum):
    DRAFT = "DRAFT"
    APPROVED = "APPROVED"
    CANCELLED = "CANCELLED"


class StockDirection(int, Enum):
    """Direction a document applies to stock. NONE means it does not move stock."""

    NONE = 0
    IN = 1
    OUT = -1


class RepairStatus(str, Enum):
    RECEIVED = "RECEIVED"
    DIAGNOSING = "DIAGNOSING"
    WAITING_FOR_APPROVAL = "WAITING_FOR_APPROVAL"
    WAITING_FOR_PARTS = "WAITING_FOR_PARTS"
    IN_REPAIR = "IN_REPAIR"
    COMPLETED = "COMPLETED"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"
    UNREPAIRABLE = "UNREPAIRABLE"


class FoodOrderStatus(str, Enum):
    NEW = "NEW"
    CONFIRMED = "CONFIRMED"
    PREPARING = "PREPARING"
    READY = "READY"
    SERVED = "SERVED"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"
    PAID = "PAID"


# Party roles are data-driven (stored in party_roles) but these are the codes the
# core and profiles rely on.
class PartyRoleCode(str, Enum):
    CUSTOMER = "CUSTOMER"
    SUPPLIER = "SUPPLIER"
    EMPLOYEE = "EMPLOYEE"
    TECHNICIAN = "TECHNICIAN"
    STUDENT = "STUDENT"
    TEACHER = "TEACHER"
    PARENT = "PARENT"
    CONTRACTOR = "CONTRACTOR"
    DRIVER = "DRIVER"


class AccountType(str, Enum):
    CASH = "CASH"
    BANK = "BANK"
    RECEIVABLE = "RECEIVABLE"
    PAYABLE = "PAYABLE"
    INCOME = "INCOME"
    EXPENSE = "EXPENSE"


class LicenseType(str, Enum):
    TRIAL = "TRIAL"
    FULL = "FULL"


TRIAL_PERIOD_DAYS = 30
