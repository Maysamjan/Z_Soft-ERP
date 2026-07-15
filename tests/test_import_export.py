"""CSV import/export tests."""

from __future__ import annotations

import pytest

from zenith.core.database.base import money
from zenith.core.errors import ValidationError
from zenith.core.importexport import ImportService
from zenith.core.models.catalog import Item
from zenith.core.models.parties import Party


def test_template_and_write(retail_install, tmp_path):
    svc = ImportService()
    assert "sku" in svc.template_columns("products")
    path = svc.write_template("products", tmp_path / "products.csv")
    assert path.exists()
    rows = svc.read_csv(path)
    assert rows == []  # header only


def test_import_products(retail_install):
    svc = ImportService()
    rows = [
        {"name": "Pen", "sku": "P1", "barcode": "111", "cost_price": "5", "sale_price": "8"},
        {"name": "Book", "sku": "B1", "barcode": "222", "cost_price": "20", "sale_price": "30"},
    ]
    with retail_install.uow() as s:
        summary = svc.import_rows(s, retail_install.context, "products", rows)
    assert summary.created == 2 and summary.ok
    with retail_install.session() as s:
        names = {i.name for i in s.query(Item).all()}
    assert {"Pen", "Book"} <= names


def test_import_skips_duplicates(retail_install):
    svc = ImportService()
    rows = [{"name": "Pen", "sku": "P1", "sale_price": "8"}]
    with retail_install.uow() as s:
        svc.import_rows(s, retail_install.context, "products", rows)
    with retail_install.uow() as s:
        summary = svc.import_rows(s, retail_install.context, "products", rows)
    assert summary.created == 0 and summary.skipped == 1


def test_import_customers_with_opening_balance(retail_install):
    svc = ImportService()
    rows = [{"name": "Ali", "phone": "0700", "opening_balance": "500"}]
    with retail_install.uow() as s:
        summary = svc.import_rows(s, retail_install.context, "customers", rows)
    assert summary.created == 1
    with retail_install.session() as s:
        ali = s.query(Party).filter(Party.name == "Ali").one()
        assert ali.opening_balance == money(500)


def test_full_rollback_on_bad_row(retail_install):
    svc = ImportService()
    rows = [
        {"name": "Good", "sku": "G1", "sale_price": "10"},
        {"name": "", "sku": "BAD", "sale_price": "10"},  # invalid: no name
    ]
    with pytest.raises(ValidationError):
        with retail_install.uow() as s:
            svc.import_rows(s, retail_install.context, "products", rows, mode="full")
    # Nothing persisted because the whole unit of work rolled back.
    with retail_install.session() as s:
        assert s.query(Item).filter(Item.sku == "G1").first() is None


def test_partial_mode_skips_bad_row(retail_install):
    svc = ImportService()
    rows = [
        {"name": "Good", "sku": "G2", "sale_price": "10"},
        {"name": "", "sku": "BAD", "sale_price": "10"},
    ]
    with retail_install.uow() as s:
        summary = svc.import_rows(s, retail_install.context, "products", rows, mode="partial")
    assert summary.created == 1
    assert len(summary.errors) == 1
