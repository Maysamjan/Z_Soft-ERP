"""Central catalogue of modules and the dynamic module registry.

``MODULE_CATALOG`` is the single source of truth for every module code, its
human labels (English + Dari) and the menu entry it produces. Profiles enable a
subset of these; the :class:`ModuleRegistry` answers, at runtime, which modules
are active for the installed profile so menus/forms/reports render dynamically.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ModuleSpec:
    code: str
    label: str
    label_fa: str
    icon: str
    order: int
    category: str = "all"  # informational grouping


# code -> spec. Ordered roughly by where they appear in a sidebar.
MODULE_CATALOG: dict[str, ModuleSpec] = {
    m.code: m
    for m in [
        # --- shared commercial ---
        ModuleSpec("dashboard", "Dashboard", "داشبورد", "home", 0),
        ModuleSpec("contacts", "Contacts", "مخاطبین", "users", 10),
        ModuleSpec("catalog", "Items", "اجناس", "box", 20),
        ModuleSpec("inventory", "Inventory", "انبار", "warehouse", 30),
        ModuleSpec("sales", "Sales", "فروشات", "cart", 40),
        ModuleSpec("purchases", "Purchases", "خریداری", "truck", 50),
        ModuleSpec("payments", "Payments", "پرداخت‌ها", "wallet", 60),
        ModuleSpec("expenses", "Expenses", "مصارف", "receipt", 70),
        ModuleSpec("accounting", "Accounting", "حسابداری", "book", 75),
        # --- retail feature modules ---
        ModuleSpec("batch_tracking", "Batches", "بچ‌ها", "layers", 32),
        ModuleSpec("expiry_tracking", "Expiry", "تاریخ انقضا", "calendar", 33),
        ModuleSpec("variants", "Variants", "انواع", "grid", 34),
        ModuleSpec("imei", "IMEI", "آی‌ام‌ای", "smartphone", 35),
        ModuleSpec("serial_tracking", "Serials", "سریال‌ها", "hash", 36),
        ModuleSpec("warranty", "Warranty", "گارنتی", "shield", 37),
        ModuleSpec("vehicle_fitment", "Fitment", "سازگاری وسایط", "car", 38),
        # --- restaurant / food ---
        ModuleSpec("restaurant", "Restaurant", "رستوران", "utensils", 40),
        ModuleSpec("menu", "Menu", "منو", "menu", 41),
        ModuleSpec("tables", "Tables", "میزها", "table", 42),
        ModuleSpec("kitchen", "Kitchen", "آشپزخانه", "flame", 43),
        ModuleSpec("recipes", "Recipes", "دستور غذا", "notebook", 44),
        ModuleSpec("food_delivery", "Delivery", "تحویلی", "bike", 45),
        # --- repair ---
        ModuleSpec("repairs", "Repairs", "ترمیمات", "wrench", 40),
        # --- education ---
        ModuleSpec("education", "Education", "آموزش", "graduation-cap", 20),
        ModuleSpec("students", "Students", "شاگردان", "user-graduate", 21),
        ModuleSpec("classes", "Classes", "صنف‌ها", "chalkboard", 22),
        ModuleSpec("attendance", "Attendance", "حاضری", "check-square", 23),
        ModuleSpec("fees", "Fees", "فیس", "coins", 24),
        ModuleSpec("exams", "Exams", "امتحانات", "file-text", 25),
        # --- always available ---
        ModuleSpec("reporting", "Reports", "گزارشات", "bar-chart", 90),
        ModuleSpec("settings", "Settings", "تنظیمات", "settings", 95),
    ]
}


class ModuleRegistry:
    """Runtime view of which modules are enabled for the installed profile."""

    def __init__(self, enabled: list[str]) -> None:
        # Dashboard, reporting and settings are always available.
        base = {"dashboard", "reporting", "settings"}
        self._enabled = base | set(enabled)

    def is_enabled(self, module_code: str) -> bool:
        return module_code in self._enabled

    @property
    def enabled(self) -> set[str]:
        return set(self._enabled)

    def specs(self) -> list[ModuleSpec]:
        specs = [
            MODULE_CATALOG[c] for c in self._enabled if c in MODULE_CATALOG
        ]
        return sorted(specs, key=lambda s: (s.order, s.label))
