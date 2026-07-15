#!/usr/bin/env python3
"""Generate the ``profiles/<CODE>/`` definition files for all 31 profiles.

This script is the maintainable *source* for the profile data. Running it
(re)writes ``profile.json`` plus ``menus.json``, ``default_settings.json`` and
``seed_data.json`` for every profile. Both the generator and its generated
output are committed, so the app ships ready-to-run while new profiles can be
added by extending the ``PROFILES`` table below.

Usage::

    python scripts/generate_profiles.py
"""

from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
PROFILES_DIR = REPO_ROOT / "profiles"

# Base module set per parent business engine (category).
BASE_MODULES = {
    "retail": [
        "contacts", "catalog", "inventory", "sales", "purchases",
        "payments", "expenses", "accounting",
    ],
    "food": [
        "contacts", "catalog", "inventory", "restaurant", "menu", "tables",
        "kitchen", "recipes", "payments", "expenses",
    ],
    "repair": [
        "contacts", "catalog", "inventory", "repairs", "warranty",
        "payments", "expenses",
    ],
    "education": [
        "contacts", "education", "students", "classes", "attendance",
        "fees", "exams", "payments", "expenses",
    ],
}

DASHBOARD = {
    "retail": "retail",
    "food": "restaurant",
    "repair": "repair",
    "education": "education",
}

ROLES = {
    "retail": ["Administrator", "Manager", "Accountant", "Cashier", "Salesperson", "Storekeeper"],
    "food": ["Administrator", "Manager", "Cashier", "Receptionist"],
    "repair": ["Administrator", "Manager", "Technician", "Receptionist", "Cashier"],
    "education": ["Administrator", "Manager", "Registrar", "Teacher", "Accountant"],
}

UNITS = {
    "retail": ["piece", "package", "carton"],
    "food": ["plate", "cup", "piece"],
    "repair": ["piece", "service"],
    "education": ["term", "month", "course"],
}

# (code, en, fa, category, extra_modules, units_override, terminology, migrations_extra)
PROFILES: list[tuple] = [
    # --- A. Shops, Retail and Wholesale ---
    ("GROCERY_STORE", "Grocery Store", "خواربارفروشی", "retail",
     ["batch_tracking", "expiry_tracking"], ["piece", "kg", "gram", "package", "carton"], {}, []),
    ("SUPERMARKET", "Supermarket", "سوپرمارکت", "retail",
     ["batch_tracking", "expiry_tracking", "variants"], ["piece", "kg", "gram", "package", "carton"], {}, []),
    ("FOOD_WHOLESALE", "Food Wholesale Business", "عمده‌فروشی مواد غذایی", "retail",
     ["batch_tracking", "expiry_tracking"], ["kg", "carton", "ton", "package"], {}, []),
    ("MOBILE_SHOP", "Mobile Phone Shop", "موبایل‌فروشی", "retail",
     ["imei", "serial_tracking", "warranty", "variants"], ["piece", "package"], {}, ["mobile_shop"]),
    ("MOBILE_ACCESSORIES", "Mobile Accessories Shop", "لوازم موبایل", "retail",
     ["variants", "warranty"], ["piece", "package"], {}, []),
    ("COMPUTER_SHOP", "Computer Shop", "کمپیوترفروشی", "retail",
     ["serial_tracking", "warranty", "variants"], ["piece", "package"], {}, []),
    ("ELECTRICAL_SHOP", "Electrical Supplies Shop", "لوازم برقی", "retail",
     ["variants"], ["piece", "meter", "package", "carton"], {}, []),
    ("ELECTRONICS_SHOP", "Electronics Shop", "الکترونیکس", "retail",
     ["serial_tracking", "warranty"], ["piece", "package"], {}, []),
    ("CLOTHING_SHOP", "Clothing Shop", "لباس‌فروشی", "retail",
     ["variants"], ["piece", "package"], {}, []),
    ("SHOE_SHOP", "Shoe Shop", "بوت‌فروشی", "retail",
     ["variants"], ["pair", "piece", "package"], {}, []),
    ("AUTO_PARTS_SHOP", "Auto Parts Shop", "پرزه‌جات موتر", "retail",
     ["vehicle_fitment", "serial_tracking"], ["piece", "set", "package"], {}, []),
    ("TIRE_SHOP", "Tire Shop", "تایرفروشی", "retail",
     ["vehicle_fitment"], ["piece", "set"], {}, []),
    ("LUBRICANTS_PARTS_SHOP", "Lubricants and Spare Parts Shop", "روغنیات و پرزه‌جات", "retail",
     ["vehicle_fitment"], ["liter", "piece", "carton"], {}, []),
    ("BUILDING_MATERIALS_SHOP", "Building Materials Shop", "مواد ساختمانی", "retail",
     ["variants"], ["piece", "bag", "ton", "meter", "sqm", "cbm"], {}, []),
    # --- B. Restaurant and Food ---
    ("RESTAURANT", "Restaurant", "رستوران", "food",
     [], None, {}, []),
    ("FAST_FOOD", "Fast-Food Restaurant", "فست‌فود", "food",
     [], None, {}, []),
    ("COFFEE_SHOP", "Coffee Shop", "کافی‌شاپ", "food",
     [], ["cup", "piece"], {}, []),
    ("HOTEL_RESTAURANT", "Hotel with Restaurant", "هوتل با رستوران", "food",
     [], None, {}, []),
    ("FOOD_DELIVERY", "Food Delivery Service", "خدمات تحویل غذا", "food",
     ["food_delivery"], None, {}, []),
    # --- C. Repair and Technical Services ---
    ("MOBILE_REPAIR", "Mobile Phone Repair Shop", "ترمیم موبایل", "repair",
     ["imei"], ["piece", "service"], {"device": "Mobile Device"}, ["repair_mobile"]),
    ("COMPUTER_REPAIR", "Computer Repair Shop", "ترمیم کمپیوتر", "repair",
     ["serial_tracking"], ["piece", "service"], {"device": "Computer"}, []),
    ("ELECTRICAL_REPAIR", "Electrical Appliance Repair Shop", "ترمیم لوازم برقی", "repair",
     [], ["piece", "service"], {"device": "Appliance"}, []),
    # --- D. Education and Training ---
    ("SCHOOL", "School", "مکتب", "education",
     [], None, {"student": "Student", "class": "Grade"}, ["education_school"]),
    ("PRIVATE_UNIVERSITY", "Private University", "پوهنتون خصوصی", "education",
     [], ["semester", "credit"], {"class": "Course", "student": "Student"}, []),
    ("LANGUAGE_CENTER", "Language Center", "مرکز آموزش زبان", "education",
     [], ["course", "level"], {"class": "Level"}, []),
    ("TRAINING_CENTER", "General Training Center", "مرکز آموزشی", "education",
     [], ["course"], {}, []),
    ("COMPUTER_COURSE", "Computer Course Center", "مرکز کورس کمپیوتر", "education",
     [], ["course"], {"class": "Course"}, []),
    ("KANKOR_CENTER", "Kankor Preparation Center", "مرکز آمادگی کانکور", "education",
     [], ["course", "month"], {"class": "Group"}, []),
    ("KINDERGARTEN", "Kindergarten", "کودکستان", "education",
     [], ["month"], {"student": "Child", "class": "Age Group"}, []),
    ("DARUL_ULUM", "Darul Uloom", "دارالعلوم", "education",
     [], ["term", "month"], {"student": "Student", "class": "Class"}, []),
    ("VOCATIONAL_CENTER", "Vocational Training Center", "مرکز حرفوی", "education",
     [], ["course"], {}, []),
]


def build_definition(row: tuple) -> dict:
    code, en, fa, category, extras, units_override, terminology, migrations_extra = row
    modules = list(dict.fromkeys(BASE_MODULES[category] + extras))
    units = units_override if units_override is not None else UNITS[category]
    migrations = ["core", category] + list(migrations_extra)
    return {
        "profile_code": code,
        "display_name": en,
        "display_name_fa": fa,
        "category": category,
        "version": "1.0.0",
        "dashboard": DASHBOARD[category],
        "enabled_modules": modules,
        "default_units": units,
        "default_roles": ROLES[category],
        "database_migrations": migrations,
        "terminology": terminology,
        "reports": ["daily_sales", "inventory", "payments", "expenses"]
        if category in ("retail", "food")
        else ["payments", "expenses"],
        "print_templates": ["invoice_a4", "receipt_80mm"],
    }


def build_menus(definition: dict) -> list[dict]:
    from zenith.modules.module_registry import MODULE_CATALOG  # local import

    enabled = ["dashboard"] + definition["enabled_modules"] + ["reporting", "settings"]
    seen: set[str] = set()
    menus = []
    for code in enabled:
        if code in seen or code not in MODULE_CATALOG:
            continue
        seen.add(code)
        spec = MODULE_CATALOG[code]
        menus.append(
            {
                "key": spec.code,
                "label": spec.label,
                "label_fa": spec.label_fa,
                "module": spec.code,
                "icon": spec.icon,
                "order": spec.order,
            }
        )
    menus.sort(key=lambda m: m["order"])
    return menus


def default_settings(definition: dict) -> dict:
    return {
        "locale.primary_language": "fa",
        "locale.date_system": "solar_hijri",
        "currency.primary": "AFN",
        "ui.theme": "light",
        "dashboard.type": definition["dashboard"],
    }


def seed_data(definition: dict) -> dict:
    return {
        "warehouses": [{"code": "MAIN", "name": "Main Store", "is_default": True}]
        if "inventory" in definition["enabled_modules"]
        else [],
        "accounts": [
            {"code": "CASH", "name": "Cash Box", "account_type": "CASH"},
        ],
        "expense_categories": ["Rent", "Salaries", "Utilities", "Transport", "Other"],
    }


def main() -> None:
    import sys

    sys.path.insert(0, str(REPO_ROOT))
    PROFILES_DIR.mkdir(parents=True, exist_ok=True)
    for row in PROFILES:
        definition = build_definition(row)
        folder = PROFILES_DIR / definition["profile_code"]
        folder.mkdir(parents=True, exist_ok=True)

        menus = build_menus(definition)
        settings = default_settings(definition)
        seed = seed_data(definition)

        # profile.json embeds everything so it is self-contained; sidecars are
        # also written for operators who edit them separately.
        full = dict(definition)
        full["menus"] = menus
        full["default_settings"] = settings
        full["seed_data"] = seed

        (folder / "profile.json").write_text(
            json.dumps(full, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (folder / "menus.json").write_text(
            json.dumps(menus, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (folder / "default_settings.json").write_text(
            json.dumps(settings, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (folder / "seed_data.json").write_text(
            json.dumps(seed, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    print(f"Generated {len(PROFILES)} profiles into {PROFILES_DIR}")


if __name__ == "__main__":
    main()
