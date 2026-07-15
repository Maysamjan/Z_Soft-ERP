"""Retail engine: inventory movement, payments, expenses, atomic rollback."""

from __future__ import annotations

from decimal import Decimal

import pytest

from zenith.core.database.base import money
from zenith.core.errors import ValidationError
from zenith.core.models.finance import Account
from zenith.engines.retail import RetailEngine
from zenith.modules.catalog import CatalogService
from zenith.modules.documents import LineInput
from zenith.modules.expenses import ExpenseService
from zenith.modules.inventory import InventoryService
from zenith.modules.parties import PartyService


def _cash_account(session) -> Account:
    return session.query(Account).filter(Account.code == "CASH").one()


def _setup_item(inst, cost=100, sale=150):
    ctx = inst.context
    with inst.uow() as s:
        item = CatalogService().create_item(s, ctx, name="Test Item", cost_price=cost, sale_price=sale)
        supplier = PartyService().create(s, ctx, name="Supplier", roles=["SUPPLIER"])
        customer = PartyService().create(s, ctx, name="Customer", roles=["CUSTOMER"])
        return item.id, supplier.id, customer.id


def test_purchase_increases_inventory(retail_install):
    item_id, supplier_id, _ = _setup_item(retail_install)
    engine = RetailEngine()
    ctx = retail_install.context
    with retail_install.uow() as s:
        engine.purchase(s, ctx, supplier_id=supplier_id,
                        lines=[LineInput(item_id=item_id, quantity=20, unit_price=100)])
    with retail_install.session() as s:
        assert InventoryService().stock_on_hand(s, item_id) == money(20)


def test_sale_decreases_inventory(retail_install):
    item_id, supplier_id, customer_id = _setup_item(retail_install)
    engine = RetailEngine()
    ctx = retail_install.context
    with retail_install.uow() as s:
        engine.purchase(s, ctx, supplier_id=supplier_id,
                        lines=[LineInput(item_id=item_id, quantity=20, unit_price=100)])
    with retail_install.uow() as s:
        engine.sale(s, ctx, customer_id=customer_id,
                    lines=[LineInput(item_id=item_id, quantity=7, unit_price=150)])
    with retail_install.session() as s:
        assert InventoryService().stock_on_hand(s, item_id) == money(13)


def test_sale_without_stock_is_rejected(retail_install):
    item_id, _, customer_id = _setup_item(retail_install)
    engine = RetailEngine()
    ctx = retail_install.context
    with pytest.raises(ValidationError):
        with retail_install.uow() as s:
            engine.sale(s, ctx, customer_id=customer_id,
                        lines=[LineInput(item_id=item_id, quantity=5, unit_price=150)])
    # The failed transaction must have rolled back: no stock movement recorded.
    with retail_install.session() as s:
        assert InventoryService().stock_on_hand(s, item_id) == money(0)


def test_payment_updates_cash_balance(retail_install):
    item_id, supplier_id, customer_id = _setup_item(retail_install)
    engine = RetailEngine()
    ctx = retail_install.context
    with retail_install.uow() as s:
        engine.purchase(s, ctx, supplier_id=supplier_id,
                        lines=[LineInput(item_id=item_id, quantity=10, unit_price=100)])
        sale = engine.sale(s, ctx, customer_id=customer_id,
                           lines=[LineInput(item_id=item_id, quantity=2, unit_price=150)])
        sale_id, total = sale.id, sale.grand_total
    with retail_install.uow() as s:
        acc = _cash_account(s)
        engine.receive_payment(s, ctx, account_id=acc.id, amount=total,
                               customer_id=customer_id, document_id=sale_id)
        balance = engine.payments.account_balance(s, acc.id)
    assert balance == money(300)


def test_expense_reduces_cash(retail_install):
    ctx = retail_install.context
    with retail_install.uow() as s:
        acc = _cash_account(s)
        # Seed some cash first.
        RetailEngine().payments.record(s, ctx, direction="RECEIPT", account_id=acc.id, amount=1000)
        ExpenseService().record(s, ctx, account_id=acc.id, amount=250, description="Rent")
        balance = RetailEngine().payments.account_balance(s, acc.id)
    assert balance == money(750)


def test_failed_transaction_rolls_back_completely(retail_install):
    """If posting raises mid-way, neither the document nor stock persists."""
    from zenith.core.models.documents import Document

    item_id, supplier_id, customer_id = _setup_item(retail_install)
    engine = RetailEngine()
    ctx = retail_install.context
    with retail_install.uow() as s:
        engine.purchase(s, ctx, supplier_id=supplier_id,
                        lines=[LineInput(item_id=item_id, quantity=5, unit_price=100)])

    with retail_install.session() as s:
        docs_before = s.query(Document).count()

    # Oversell -> ValidationError inside the unit of work -> full rollback.
    with pytest.raises(ValidationError):
        with retail_install.uow() as s:
            engine.sale(s, ctx, customer_id=customer_id,
                        lines=[LineInput(item_id=item_id, quantity=999, unit_price=150)])

    with retail_install.session() as s:
        assert s.query(Document).count() == docs_before
        assert InventoryService().stock_on_hand(s, item_id) == money(5)
