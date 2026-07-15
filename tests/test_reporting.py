"""Reporting engine and exporter tests."""

from __future__ import annotations

import pytest

from zenith.core.authorization import Permissions
from zenith.core.authorization.security_context import SecurityContext
from zenith.core.database.base import money
from zenith.core.errors import AuthorizationError
from zenith.core.models.finance import Account
from zenith.core.reporting import ReportService, export_report
from zenith.engines.retail import RetailEngine
from zenith.modules.catalog import CatalogService
from zenith.modules.documents import LineInput
from zenith.modules.expenses import ExpenseService
from zenith.modules.parties import PartyService


def _seed_retail(inst):
    ctx = inst.context
    engine = RetailEngine()
    with inst.uow() as s:
        item = CatalogService().create_item(s, ctx, name="Item A", cost_price=100, sale_price=150)
        sup = PartyService().create(s, ctx, name="Sup", roles=["SUPPLIER"])
        cust = PartyService().create(s, ctx, name="Cust", roles=["CUSTOMER"])
        ids = (item.id, sup.id, cust.id)
    with inst.uow() as s:
        engine.purchase(s, ctx, supplier_id=ids[1],
                        lines=[LineInput(item_id=ids[0], quantity=10, unit_price=100)])
        sale = engine.sale(s, ctx, customer_id=ids[2],
                           lines=[LineInput(item_id=ids[0], quantity=4, unit_price=150)])
        sale_id, total = sale.id, sale.grand_total
    with inst.uow() as s:
        acc = s.query(Account).filter(Account.code == "CASH").one()
        engine.receive_payment(s, ctx, account_id=acc.id, amount=total,
                               customer_id=ids[2], document_id=sale_id)
        ExpenseService().record(s, ctx, account_id=acc.id, amount=50, description="Rent")
    return ids


def test_daily_sales_report(retail_install):
    _seed_retail(retail_install)
    with retail_install.session() as s:
        result = ReportService().run(s, retail_install.context, "daily_sales")
    assert result.totals["Total"] == money(600)
    assert result.row_count == 1


def test_inventory_report(retail_install):
    item_id, *_ = _seed_retail(retail_install)
    with retail_install.session() as s:
        result = ReportService().run(s, retail_install.context, "inventory")
    # 6 left * cost 100 = 600 value
    assert result.totals["Value"] == money(600)


def test_profit_report_requires_permission(retail_install):
    _seed_retail(retail_install)
    limited = SecurityContext(user_id=5, username="clerk",
                              permissions=frozenset({Permissions.VIEW}))
    with retail_install.session() as s:
        with pytest.raises(AuthorizationError):
            ReportService().run(s, limited, "profit")


def test_profit_report_value(retail_install):
    _seed_retail(retail_install)
    with retail_install.session() as s:
        result = ReportService().run(s, retail_install.context, "profit")
    # Revenue 600 - cost (4*100=400) = 200
    assert result.totals["Gross profit"] == money(200)


def test_customer_statement(retail_install):
    _, _, cust_id = _seed_retail(retail_install)
    with retail_install.session() as s:
        result = ReportService().run(s, retail_install.context, "customer_statement",
                                     party_id=cust_id)
    # Sale 600 debit, receipt 600 credit -> balance 0
    assert result.totals["Balance"] == money(0)


def test_export_csv_excel_pdf(retail_install, tmp_path):
    _seed_retail(retail_install)
    with retail_install.session() as s:
        result = ReportService().run(s, retail_install.context, "daily_sales")
    for ext in ("csv", "xlsx", "pdf"):
        out = export_report(result, tmp_path / f"report.{ext}")
        assert out.exists()
        assert out.stat().st_size > 0
