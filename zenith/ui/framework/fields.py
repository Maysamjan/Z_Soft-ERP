"""Declarative field specs and the data-driven profile-field system.

Specialized fields for every business profile are derived from the profile's
enabled modules (not hand-coded per profile). A mobile shop enables the ``imei``
module → IMEI/serial fields; a clothing shop enables ``variants`` → size/colour/
gender; an auto-parts shop enables ``vehicle_fitment`` → vehicle fields; and so
on. This is how "specialized fields work for all 31 profiles" without 31
bespoke forms — the item form composes base fields + module fields, stored as
``item_attributes``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class FieldSpec:
    key: str
    label: str
    kind: str = "text"  # text|number|decimal|bool|date|choice|multiline
    required: bool = False
    choices: list[str] = field(default_factory=list)
    default: Any = None
    section: str = "General"
    help: str = ""


# Base item fields shared by every retail profile.
BASE_ITEM_FIELDS = [
    FieldSpec("name", "Name", required=True),
    FieldSpec("sku", "SKU/Code"),
    FieldSpec("barcode", "Barcode"),
    FieldSpec("cost_price", "Cost price", kind="decimal", default="0"),
    FieldSpec("sale_price", "Sale price", kind="decimal", default="0"),
    FieldSpec("wholesale_price", "Wholesale price", kind="decimal", default="0"),
    FieldSpec("reorder_level", "Min. stock", kind="decimal", default="0"),
]

# Extra fields contributed by specific modules. Stored as item_attributes.
MODULE_ITEM_FIELDS: dict[str, list[FieldSpec]] = {
    "imei": [
        FieldSpec("brand", "Brand", section="Device"),
        FieldSpec("model", "Model", section="Device"),
        FieldSpec("memory", "Memory", section="Device"),
        FieldSpec("color", "Colour", section="Device"),
        FieldSpec("condition", "Condition", kind="choice", choices=["new", "used"], section="Device"),
    ],
    "serial_tracking": [
        FieldSpec("brand", "Brand", section="Device"),
        FieldSpec("model", "Model", section="Device"),
        FieldSpec("cpu", "CPU", section="Specs"),
        FieldSpec("ram", "RAM", section="Specs"),
        FieldSpec("storage", "Storage", section="Specs"),
        FieldSpec("graphics", "Graphics", section="Specs"),
    ],
    "warranty": [
        FieldSpec("warranty_months", "Warranty (months)", kind="number", section="Warranty"),
    ],
    "variants": [
        FieldSpec("size", "Size", section="Variant"),
        FieldSpec("color", "Colour", section="Variant"),
        FieldSpec("gender", "Gender", kind="choice",
                  choices=["", "Men", "Women", "Kids", "Unisex"], section="Variant"),
        FieldSpec("season", "Season", section="Variant"),
        FieldSpec("style_code", "Style code", section="Variant"),
    ],
    "vehicle_fitment": [
        FieldSpec("vehicle_brand", "Vehicle brand", section="Fitment"),
        FieldSpec("vehicle_model", "Vehicle model", section="Fitment"),
        FieldSpec("production_year", "Year", kind="number", section="Fitment"),
        FieldSpec("part_number", "Part number", section="Fitment"),
        FieldSpec("oem_number", "OEM number", section="Fitment"),
        FieldSpec("alternate_number", "Alternate no.", section="Fitment"),
    ],
    "batch_tracking": [
        FieldSpec("default_batch", "Default batch", section="Batch/Expiry"),
    ],
    "expiry_tracking": [
        FieldSpec("shelf_life_days", "Shelf life (days)", kind="number", section="Batch/Expiry"),
    ],
}


def item_fields_for(enabled_modules: list[str]) -> list[FieldSpec]:
    """Compose the item form fields for a profile's enabled modules."""
    fields_out = list(BASE_ITEM_FIELDS)
    seen = {f.key for f in fields_out}
    for module_code in enabled_modules:
        for spec in MODULE_ITEM_FIELDS.get(module_code, []):
            if spec.key not in seen:
                fields_out.append(spec)
                seen.add(spec.key)
    return fields_out
