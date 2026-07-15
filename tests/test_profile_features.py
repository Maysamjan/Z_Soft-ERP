"""Profile-specific backend features: IMEI, batch/expiry FEFO, units, returns."""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from zenith.core.database.base import money
from zenith.core.errors import ValidationError
from zenith.core.models.finance import Account
from zenith.modules.catalog import CatalogService
from zenith.modules.catalog.units import UnitConversionService
from zenith.modules.documents import LineInput
from zenith.modules.inventory import InventoryService
from zenith.modules.inventory.serial_service import SerialTrackingService
from zenith.modules.parties import PartyService


# ----------------------------- IMEI / serial -----------------------------
def test_imei_uniqueness_enforced(make_installation):
    inst = make_installation("MOBILE_SHOP")
    ctx = inst.context
    svc = SerialTrackingService()
    with inst.uow() as s:
        item = CatalogService().create_item(s, ctx, name="Galaxy A15", is_serialized=True)
        svc.register_unit(s, ctx, item_id=item.id, imei1="111111111111111")
    with pytest.raises(ValidationError):
        with inst.uow() as s:
            item2 = CatalogService().create_item(s, ctx, name="Another", is_serialized=True)
            svc.register_unit(s, ctx, item_id=item2.id, imei1="111111111111111")


def test_device_sale_and_return_lifecycle(make_installation):
    inst = make_installation("MOBILE_SHOP")
    ctx = inst.context
    svc = SerialTrackingService()
    with inst.uow() as s:
        item = CatalogService().create_item(s, ctx, name="iPhone", is_serialized=True)
        svc.register_unit(s, ctx, item_id=item.id, imei1="222222222222222", serial_number="SN-1")
    with inst.uow() as s:
        unit = svc.sell_unit(s, ctx, identifier="222222222222222")
        assert unit.status == "sold"
    with inst.uow() as s:
        with pytest.raises(ValidationError):
            svc.sell_unit(s, ctx, identifier="222222222222222")  # already sold
    with inst.uow() as s:
        unit = svc.return_unit(s, ctx, identifier="SN-1")
        assert unit.status == "in_stock"


# ----------------------------- batch / expiry ----------------------------
def test_fefo_pick_orders_by_expiry(make_installation):
    inst = make_installation("GROCERY_STORE")
    ctx = inst.context
    inv = InventoryService()
    with inst.uow() as s:
        item = CatalogService().create_item(s, ctx, name="Milk")
        wh = inv.default_warehouse(s)
        soon = date.today() + timedelta(days=5)
        later = date.today() + timedelta(days=60)
        inv.record_movement(s, item_id=item.id, warehouse_id=wh.id, quantity=10,
                            reason="purchase", batch_number="B-LATE", expiry_date=later)
        inv.record_movement(s, item_id=item.id, warehouse_id=wh.id, quantity=8,
                            reason="purchase", batch_number="B-SOON", expiry_date=soon)
        item_id = item.id
    with inst.session() as s:
        picks = inv.fefo_pick(s, item_id, 12)
    # Should draw the soon-expiring batch first.
    assert picks[0]["batch_number"] == "B-SOON"
    assert picks[0]["take"] == money(8)
    assert picks[1]["batch_number"] == "B-LATE"
    assert picks[1]["take"] == money(4)


def test_expiring_items_report(make_installation):
    inst = make_installation("GROCERY_STORE")
    ctx = inst.context
    inv = InventoryService()
    with inst.uow() as s:
        item = CatalogService().create_item(s, ctx, name="Yogurt")
        wh = inv.default_warehouse(s)
        inv.record_movement(s, item_id=item.id, warehouse_id=wh.id, quantity=5,
                            reason="purchase", batch_number="Y1",
                            expiry_date=date.today() + timedelta(days=10))
    with inst.session() as s:
        expiring = inv.expiring_items(s, within_days=30)
    assert any(e["item_name"] == "Yogurt" for e in expiring)


# ----------------------------- unit conversion ---------------------------
def test_unit_conversion_carton_to_piece(make_installation):
    inst = make_installation("FOOD_WHOLESALE")
    ctx = inst.context
    with inst.uow() as s:
        piece = CatalogService().create_unit(s, ctx, code="pc", name="Piece")
        carton = CatalogService().create_unit(s, ctx, code="ctn", name="Carton",
                                               base_unit_id=piece.id, factor=12)
        piece_id, carton_id = piece.id, carton.id
    with inst.session() as s:
        conv = UnitConversionService()
        assert conv.to_base(s, carton_id, 3) == money(36)
        assert conv.convert(s, 36, piece_id, carton_id) == money(3)


# ----------------------------- returns -----------------------------------
def test_sale_return_restores_stock(make_installation):
    from zenith.engines.retail import RetailEngine

    inst = make_installation("GROCERY_STORE")
    ctx = inst.context
    engine = RetailEngine()
    with inst.uow() as s:
        item = CatalogService().create_item(s, ctx, name="Sugar", cost_price=40, sale_price=55)
        supplier = PartyService().create(s, ctx, name="Sup", roles=["SUPPLIER"])
        customer = PartyService().create(s, ctx, name="Cust", roles=["CUSTOMER"])
        item_id, sup_id, cust_id = item.id, supplier.id, customer.id
    with inst.uow() as s:
        engine.purchase(s, ctx, supplier_id=sup_id,
                        lines=[LineInput(item_id=item_id, quantity=20, unit_price=40)])
        engine.sale(s, ctx, customer_id=cust_id,
                    lines=[LineInput(item_id=item_id, quantity=5, unit_price=55)])
    with inst.session() as s:
        assert InventoryService().stock_on_hand(s, item_id) == money(15)
    with inst.uow() as s:
        engine.sale_return(s, ctx, customer_id=cust_id,
                           lines=[LineInput(item_id=item_id, quantity=2, unit_price=55)])
    with inst.session() as s:
        assert InventoryService().stock_on_hand(s, item_id) == money(17)


def test_partial_payment_tracks_outstanding(make_installation):
    from zenith.engines.retail import RetailEngine

    inst = make_installation("GROCERY_STORE")
    ctx = inst.context
    engine = RetailEngine()
    with inst.uow() as s:
        item = CatalogService().create_item(s, ctx, name="Flour", cost_price=30, sale_price=50)
        cust = PartyService().create(s, ctx, name="Buyer", roles=["CUSTOMER"])
        sup = PartyService().create(s, ctx, name="S", roles=["SUPPLIER"])
        engine.purchase(s, ctx, supplier_id=sup.id,
                        lines=[LineInput(item_id=item.id, quantity=10, unit_price=30)])
        sale = engine.sale(s, ctx, customer_id=cust.id,
                           lines=[LineInput(item_id=item.id, quantity=4, unit_price=50)])
        sale_id, total, cust_id = sale.id, sale.grand_total, cust.id
    assert total == money(200)
    with inst.uow() as s:
        acc = s.query(Account).filter(Account.code == "CASH").one()
        engine.receive_payment(s, ctx, account_id=acc.id, amount=120,
                               customer_id=cust_id, document_id=sale_id)
    with inst.session() as s:
        from zenith.core.models.documents import Document

        doc = s.get(Document, sale_id)
        assert doc.paid_total == money(120)
        assert money(doc.grand_total) - money(doc.paid_total) == money(80)  # outstanding
