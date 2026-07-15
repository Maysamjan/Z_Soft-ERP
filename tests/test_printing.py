"""Print template engine tests."""

from __future__ import annotations

import pytest

from zenith.core.authorization import Permissions
from zenith.core.authorization.security_context import SecurityContext
from zenith.core.errors import AuthorizationError
from zenith.core.models.finance import Account
from zenith.core.printing import PrintService
from zenith.engines.retail import RetailEngine
from zenith.modules.catalog import CatalogService
from zenith.modules.documents import LineInput
from zenith.modules.parties import PartyService


def _make_sale(inst):
    ctx = inst.context
    engine = RetailEngine()
    with inst.uow() as s:
        item = CatalogService().create_item(s, ctx, name="Widget", cost_price=100, sale_price=150)
        sup = PartyService().create(s, ctx, name="Sup", roles=["SUPPLIER"])
        cust = PartyService().create(s, ctx, name="Jamal", roles=["CUSTOMER"])
        engine.purchase(s, ctx, supplier_id=sup.id,
                        lines=[LineInput(item_id=item.id, quantity=10, unit_price=100)])
        sale = engine.sale(s, ctx, customer_id=cust.id,
                           lines=[LineInput(item_id=item.id, quantity=3, unit_price=150)])
        return sale.id


def test_render_invoice_html(retail_install):
    sale_id = _make_sale(retail_install)
    with retail_install.session() as s:
        html = PrintService().render_html(s, retail_install.context, sale_id, "invoice_a4")
    assert "Jamal" in html
    assert "Widget" in html
    assert "450.00" in html  # 3 * 150
    assert "<table" in html


def test_render_receipt_80mm(retail_install):
    sale_id = _make_sale(retail_install)
    with retail_install.session() as s:
        html = PrintService().render_html(s, retail_install.context, sale_id, "receipt_80mm", "en")
    assert "dir=\"ltr\"" in html
    assert "Widget" in html


def test_save_html_and_pdf(retail_install, tmp_path):
    sale_id = _make_sale(retail_install)
    with retail_install.session() as s:
        html_path = PrintService().save_html(s, retail_install.context, sale_id,
                                              tmp_path / "invoice.html")
        pdf_path = PrintService().render_pdf(s, retail_install.context, sale_id,
                                             tmp_path / "invoice.pdf")
    assert html_path.exists() and html_path.stat().st_size > 0
    assert pdf_path.exists() and pdf_path.stat().st_size > 0


def test_print_requires_permission(retail_install):
    sale_id = _make_sale(retail_install)
    limited = SecurityContext(user_id=3, username="x", permissions=frozenset({Permissions.VIEW}))
    with retail_install.session() as s:
        with pytest.raises(AuthorizationError):
            PrintService().render_html(s, limited, sale_id)
