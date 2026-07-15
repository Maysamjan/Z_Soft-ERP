"""Core (shared) schema migrations, applied to every installation."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from zenith.app.constants import DEFAULT_CURRENCIES, DocumentStatusCode
from zenith.app.version import CORE_SCHEMA_VERSION
from zenith.core.database.base import Base
from zenith.core.migrations.engine import Migration
from zenith.core.models.documents import DocumentStatus, DocumentType
from zenith.core.models.settings import Currency
from zenith.core.models.system import SystemVersion

CORE_GROUP = "core"

# Explicit list of shared-core tables. Profile-specific tables are created by
# their own profile migrations, so unrelated profiles never get them.
CORE_TABLE_NAMES: frozenset[str] = frozenset(
    {
        "system_versions",
        "migration_history",
        "business_profiles",
        "profile_versions",
        "installed_modules",
        "license_information",
        "backup_history",
        "businesses",
        "branches",
        "users",
        "roles",
        "permissions",
        "user_roles",
        "role_permissions",
        "settings",
        "currencies",
        "exchange_rates",
        "audit_logs",
        "attachments",
        "print_templates",
        "report_definitions",
        "parties",
        "party_roles",
        "party_addresses",
        "party_contacts",
        "categories",
        "units",
        "items",
        "item_variants",
        "item_attributes",
        "warehouses",
        "stock_transactions",
        "serial_units",
        "document_types",
        "document_statuses",
        "documents",
        "document_lines",
        "accounts",
        "account_transactions",
        "payments",
        "expense_categories",
        "expenses",
    }
)


# Posting behaviour for each canonical document type. Data-driven so the
# transaction engine never needs an if/elif per type.
#   (code, name, affects_stock, affects_accounting, affects_cash,
#    stock_direction, account_direction, requires_approval, seq)
_DOCUMENT_TYPES = [
    ("SALE", "Sale Invoice", True, True, True, -1, 1, True, "SAL"),
    ("PURCHASE", "Purchase Invoice", True, True, True, 1, -1, True, "PUR"),
    ("SALE_RETURN", "Sale Return", True, True, True, 1, -1, True, "SRT"),
    ("PURCHASE_RETURN", "Purchase Return", True, True, True, -1, 1, True, "PRT"),
    ("QUOTATION", "Quotation", False, False, False, 0, 0, False, "QUO"),
    ("SALES_ORDER", "Sales Order", False, False, False, 0, 0, False, "SO"),
    ("PURCHASE_ORDER", "Purchase Order", False, False, False, 0, 0, False, "PO"),
    ("RECEIPT", "Receipt", False, True, True, 0, 1, True, "RCT"),
    ("PAYMENT", "Payment", False, True, True, 0, -1, True, "PAY"),
    ("EXPENSE", "Expense", False, True, True, 0, 0, True, "EXP"),
    ("INCOME", "Income", False, True, True, 0, 0, True, "INC"),
    ("STOCK_TRANSFER", "Stock Transfer", True, False, False, 0, 0, True, "TRF"),
    ("STOCK_ADJUSTMENT", "Stock Adjustment", True, False, False, 0, 0, True, "ADJ"),
    ("SERVICE_ORDER", "Service Order", True, True, True, -1, 1, True, "SRV"),
    ("REPAIR_ORDER", "Repair Order", True, True, True, -1, 1, True, "REP"),
    ("FOOD_ORDER", "Food Order", True, True, True, -1, 1, True, "FO"),
]


def _create_core_schema(session: Session) -> None:
    engine = session.get_bind()
    tables = [
        table
        for name, table in Base.metadata.tables.items()
        if name in CORE_TABLE_NAMES
    ]
    Base.metadata.create_all(bind=engine, tables=tables, checkfirst=True)
    session.merge(
        SystemVersion(
            id=1,
            component="core",
            version=CORE_SCHEMA_VERSION,
            applied_at=datetime.now(timezone.utc).replace(tzinfo=None),
        )
    )


def _seed_document_types(session: Session) -> None:
    existing = set(session.execute(select(DocumentType.code)).scalars())
    for (
        code,
        name,
        stock,
        acct,
        cash,
        stock_dir,
        acct_dir,
        approval,
        seq,
    ) in _DOCUMENT_TYPES:
        if code in existing:
            continue
        session.add(
            DocumentType(
                code=code,
                name=name,
                affects_stock=stock,
                affects_accounting=acct,
                affects_cash=cash,
                stock_direction=stock_dir,
                account_direction=acct_dir,
                requires_approval=approval,
                editable_after_approval=False,
                reverses_on_cancel=True,
                number_sequence=seq,
            )
        )

    status_existing = set(session.execute(select(DocumentStatus.code)).scalars())
    for status in DocumentStatusCode:
        if status.value in status_existing:
            continue
        session.add(DocumentStatus(code=status.value, name=status.value.title()))


def _seed_currencies(session: Session) -> None:
    existing = set(session.execute(select(Currency.code)).scalars())
    for code, name, symbol, decimals in DEFAULT_CURRENCIES:
        if code in existing:
            continue
        session.add(
            Currency(code=code, name=name, symbol=symbol, decimal_places=decimals)
        )


CORE_MIGRATIONS: list[Migration] = [
    Migration(CORE_GROUP, "001", "create core schema", _create_core_schema),
    Migration(CORE_GROUP, "002", "seed document types and statuses", _seed_document_types),
    Migration(CORE_GROUP, "003", "seed default currencies", _seed_currencies),
]
