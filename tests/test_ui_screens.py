"""PyQt6 UI tests (run headless via QT_QPA_PLATFORM=offscreen).

These exercise the real screens against a real database + services, verifying
the UI is genuinely wired (not placeholders): dynamic menus, permission-aware
controls, data-driven profile fields, and create flows that persist rows.
"""

from __future__ import annotations

import pytest

from zenith.core.models.catalog import Item
from zenith.core.models.parties import Party
from zenith.ui.framework.fields import item_fields_for
from zenith.ui.framework.table_model import SimpleTableModel


@pytest.fixture(autouse=True)
def _no_modal_dialogs(monkeypatch):
    """Make modal message boxes non-blocking so headless tests don't hang."""
    from PyQt6.QtWidgets import QMessageBox

    ok = QMessageBox.StandardButton.Ok
    yes = QMessageBox.StandardButton.Yes
    monkeypatch.setattr(QMessageBox, "warning", staticmethod(lambda *a, **k: ok))
    monkeypatch.setattr(QMessageBox, "information", staticmethod(lambda *a, **k: ok))
    monkeypatch.setattr(QMessageBox, "critical", staticmethod(lambda *a, **k: ok))
    monkeypatch.setattr(QMessageBox, "question", staticmethod(lambda *a, **k: yes))


# --------------------------- framework ----------------------------------
def test_item_fields_are_profile_specific():
    mobile = {f.key for f in item_fields_for(["catalog", "imei", "warranty"])}
    assert {"brand", "model", "memory", "color"} <= mobile
    clothing = {f.key for f in item_fields_for(["catalog", "variants"])}
    assert {"size", "color", "gender"} <= clothing
    assert "brand" not in clothing  # mobile-only field not leaking in


def test_table_model_basic():
    model = SimpleTableModel(["A", "B"], [["1", "2"]])
    model.set_rows([["x", "y"]], ids=[42])
    assert model.rowCount() == 1
    assert model.columnCount() == 2
    assert model.row_id(0) == 42


def test_form_dialog_validation(qtbot):
    from zenith.ui.framework.fields import FieldSpec
    from zenith.ui.framework.form_dialog import FormDialog

    dialog = FormDialog("t", [FieldSpec("name", "Name", required=True),
                              FieldSpec("price", "Price", kind="decimal")])
    qtbot.addWidget(dialog)
    dialog._widgets["price"].setText("not-a-number")
    dialog._on_accept()  # should NOT accept: name empty
    assert dialog.result() == 0
    dialog._widgets["name"].setText("Widget")
    dialog._widgets["price"].setText("12.50")
    dialog._on_accept()
    assert dialog.values()["name"] == "Widget"


# --------------------------- main window --------------------------------
def test_main_window_dynamic_sidebar(qtbot, make_app_context):
    from zenith.ui.windows.main_window import MainWindow

    ctx = make_app_context("MOBILE_SHOP")
    window = MainWindow(ctx)
    qtbot.addWidget(window)
    labels = {b.text() for b in window._buttons.buttons()}
    assert "Sales" in labels or "فروشات" in labels
    # Restaurant/education menus must not appear for a mobile shop.
    assert "Restaurant" not in labels
    assert "Education" not in labels


def test_main_window_builds_every_screen(qtbot, make_app_context):
    from zenith.ui.windows.main_window import MainWindow

    ctx = make_app_context("GROCERY_STORE")
    window = MainWindow(ctx)
    qtbot.addWidget(window)
    # Activating each module must build a screen without raising.
    for index in range(len(window._buttons.buttons())):
        window._activate(index)
    assert all(window._built.values())


# --------------------------- concrete screens ---------------------------
def test_parties_screen_create(qtbot, make_app_context, monkeypatch):
    from zenith.ui.screens import parties_screen
    from zenith.ui.screens.parties_screen import PartiesScreen

    ctx = make_app_context("MOBILE_SHOP")
    screen = PartiesScreen(ctx)
    qtbot.addWidget(screen)

    monkeypatch.setattr(
        parties_screen, "prompt_form",
        lambda *a, **k: {"name": "Screen Cust", "role": "CUSTOMER",
                         "phone": "0700", "email": "", "opening_balance": "0"},
    )
    screen._new()
    with ctx.database.session() as s:
        assert s.query(Party).filter(Party.name == "Screen Cust").count() == 1


def test_items_screen_create_with_attributes(qtbot, make_app_context, monkeypatch):
    from zenith.ui.screens import items_screen
    from zenith.ui.screens.items_screen import ItemsScreen

    ctx = make_app_context("MOBILE_SHOP")
    screen = ItemsScreen(ctx)
    qtbot.addWidget(screen)

    monkeypatch.setattr(
        items_screen, "prompt_form",
        lambda *a, **k: {"name": "Galaxy S24", "sku": "S24", "barcode": "",
                         "cost_price": "1000", "sale_price": "1300",
                         "wholesale_price": "0", "reorder_level": "0",
                         "brand": "Samsung", "model": "S24", "memory": "256GB",
                         "color": "Black", "condition": "new"},
    )
    screen._new()
    with ctx.database.session() as s:
        item = s.query(Item).filter(Item.name == "Galaxy S24").one()
        attrs = {a.key: a.value for a in item.attributes}
        assert attrs.get("brand") == "Samsung"
        assert attrs.get("memory") == "256GB"


def test_dashboard_and_reports_screens(qtbot, make_app_context):
    from zenith.ui.screens.dashboard_screen import DashboardScreen
    from zenith.ui.screens.reports_screen import ReportsScreen

    ctx = make_app_context("GROCERY_STORE")
    dash = DashboardScreen(ctx)
    reports = ReportsScreen(ctx)
    qtbot.addWidget(dash)
    qtbot.addWidget(reports)
    # Running a report through the UI must populate the table model.
    reports.picker.setCurrentIndex(reports.picker.findData("inventory"))
    reports._run()
    assert reports.model.columnCount() > 0


def test_sales_screen_new_sale(qtbot, make_app_context):
    from zenith.core.models.documents import Document
    from zenith.modules.catalog import CatalogService
    from zenith.modules.documents import LineInput
    from zenith.modules.inventory import InventoryService
    from zenith.ui.screens.sales_screen import SalesScreen

    ctx = make_app_context("GROCERY_STORE")
    # Seed an item with stock so the sale can post.
    with ctx.database.unit_of_work() as s:
        item = CatalogService().create_item(s, ctx.security, name="Rice", cost_price=50, sale_price=70)
        wh = InventoryService().default_warehouse(s)
        InventoryService().adjust_stock(s, ctx.security, item_id=item.id, warehouse_id=wh.id, quantity=100)
        item_id = item.id

    screen = SalesScreen(ctx)
    qtbot.addWidget(screen)
    # Drive the engine directly through the screen's context (dialog is modal).
    with ctx.database.unit_of_work() as s:
        screen._engine.sale(s, ctx.security, customer_id=None,
                            lines=[LineInput(item_id=item_id, quantity=5, unit_price=70)])
    rows, ids = screen._load("", 0)
    assert len(rows) == 1
    with ctx.database.session() as s:
        assert s.query(Document).count() >= 1
