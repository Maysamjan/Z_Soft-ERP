"""Items screen with data-driven, profile-specific fields.

The item form is composed from the installed profile's enabled modules, so a
mobile shop shows IMEI/brand/model fields, a clothing shop shows size/colour,
an auto-parts shop shows vehicle fitment — all persisted as ``item_attributes``.
"""

from __future__ import annotations

from PyQt6.QtWidgets import QMessageBox, QVBoxLayout, QWidget

from zenith.app.bootstrap import ApplicationContext
from zenith.core.errors import ZenithError
from zenith.core.models.catalog import Item
from zenith.modules.catalog import CatalogService
from zenith.modules.inventory import InventoryService
from zenith.ui.framework.fields import BASE_ITEM_FIELDS, item_fields_for
from zenith.ui.framework.form_dialog import prompt_form
from zenith.ui.framework.list_screen import ListScreen

_BASE_KEYS = {f.key for f in BASE_ITEM_FIELDS}


class ItemsScreen(QWidget):
    def __init__(self, context: ApplicationContext) -> None:
        super().__init__()
        self._ctx = context
        self._service = CatalogService()
        self._inventory = InventoryService()
        self._fields = item_fields_for(context.profile.enabled_modules)

        layout = QVBoxLayout(self)
        self.list = ListScreen(
            title="Items",
            columns=["Name", "SKU", "Barcode", "Sale price", "On hand"],
            load=self._load,
            on_new=self._new,
            can_create=context.security.has("CREATE") if context.security else True,
        )
        layout.addWidget(self.list)

    def _load(self, term: str, page: int):
        with self._ctx.database.session() as s:
            query = s.query(Item).filter(Item.is_deleted.is_(False))
            if term:
                like = f"%{term}%"
                query = query.filter((Item.name.ilike(like)) | (Item.barcode.ilike(like)))
            query = query.order_by(Item.name).limit(25).offset(page * 25)
            rows, ids = [], []
            for item in query:
                on_hand = self._inventory.stock_on_hand(s, item.id) if item.track_stock else "-"
                rows.append([item.name, item.sku or "", item.barcode or "",
                             str(item.sale_price), str(on_hand)])
                ids.append(item.id)
            return rows, ids

    def _new(self) -> None:
        values = prompt_form(f"New Item — {self._ctx.profile.display_name}", self._fields)
        if values is None:
            return
        attributes = {
            k: str(v) for k, v in values.items()
            if k not in _BASE_KEYS and v not in (None, "", 0)
        }
        try:
            with self._ctx.database.unit_of_work() as s:
                self._service.create_item(
                    s, self._ctx.security,
                    name=values["name"], sku=values.get("sku") or None,
                    barcode=values.get("barcode") or None,
                    cost_price=values.get("cost_price") or 0,
                    sale_price=values.get("sale_price") or 0,
                    wholesale_price=values.get("wholesale_price") or 0,
                    reorder_level=values.get("reorder_level") or 0,
                    is_serialized="imei" in self._ctx.profile.enabled_modules,
                    attributes=attributes,
                )
        except ZenithError as exc:
            QMessageBox.warning(self, "Could not save", str(exc))
            return
        self.list.reload()
