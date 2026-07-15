# Adding a New Business Profile

A new business type is added **without copying or modifying the core**. The core
stays stable; you add data (and optionally a migration for genuinely new tables).

## Steps

1. **Create a profile folder** under `profiles/`, named with the profile code,
   e.g. `profiles/PHARMACY/`.
2. **Define `profile.json`** (the primary document). Minimum fields:

   ```json
   {
     "profile_code": "PHARMACY",
     "display_name": "Pharmacy",
     "display_name_fa": "دواخانه",
     "category": "retail",
     "version": "1.0.0",
     "dashboard": "retail",
     "enabled_modules": ["contacts", "catalog", "inventory", "sales",
                          "purchases", "payments", "expenses",
                          "batch_tracking", "expiry_tracking"],
     "default_units": ["piece", "package", "box"],
     "default_roles": ["Administrator", "Manager", "Cashier", "Storekeeper"],
     "database_migrations": ["core", "retail"],
     "reports": ["daily_sales", "inventory", "expenses"],
     "print_templates": ["invoice_a4", "receipt_80mm"]
   }
   ```

3. **Choose enabled modules** — pick from `MODULE_CATALOG`
   (`zenith/modules/module_registry.py`). Only these appear in the UI.
4. **Add profile-specific migrations** *only if you need new tables*. Register a
   migration group in `zenith/core/migrations/profile_migrations.py` and list it
   in `database_migrations`. Groups with no new tables (like `retail`) simply
   have an empty list. Existing feature needs (IMEI, serial, batch, expiry,
   variants, vehicle fitment) already work via `stock_transactions` and
   `item_attributes`, so most retail profiles need **no** new schema.
5. **Define menus** — optional. If omitted, menus are derived from
   `enabled_modules`. You can override with a `menus.json` sidecar or an inline
   `menus` array.
6. **Define permissions / roles** — via `default_roles`; role→permission grants
   come from `ROLE_PERMISSIONS` in `zenith/core/authorization/permissions.py`.
7. **Default settings** — inline `default_settings` or `default_settings.json`.
8. **Forms / reports / print templates** — reference reusable definitions by
   code in `reports` / `print_templates`.
9. **Seed data** — inline `seed_data` or `seed_data.json` (warehouses, accounts,
   expense categories).
10. **Register** — nothing to wire manually: the registry auto-discovers any
    folder under `profiles/` that contains a `profile.json`.
11. **Add tests** — copy an existing `test_engine_integrations.py` flow and
    point it at your new profile code.

## Regenerating the bundled profiles

The 31 shipped profiles are generated from a single table in
`scripts/generate_profiles.py`. To add a profile there instead, append a row to
`PROFILES` and run:

```bash
python scripts/generate_profiles.py
```

## What you must NOT do

- Do not create a separate project or executable for the profile.
- Do not add `if profile == "PHARMACY"` branches in core code.
- Do not install the new profile's tables for unrelated profiles — put them in a
  dedicated migration group.
