# Profile Development Guide

Full details in [PROFILE_DEVELOPMENT.md](PROFILE_DEVELOPMENT.md). Essentials — add
a business type **without changing the core**:

1. Create `profiles/<CODE>/profile.json` (code, name, category, version,
   dashboard, `enabled_modules`, `default_units`, `default_roles`,
   `database_migrations`, `reports`, `print_templates`).
2. Pick modules from `MODULE_CATALOG` (`zenith/modules/module_registry.py`) —
   only these appear in the UI.
3. Specialized item fields come free from the module→field map
   (`zenith/ui/framework/fields.py::MODULE_ITEM_FIELDS`); extend it for new
   field groups.
4. Add a migration group only if you need new tables
   (`zenith/core/migrations/profile_migrations.py`).
5. Optional sidecars: `menus.json`, `default_settings.json`, `seed_data.json`.
6. The registry auto-discovers the folder — no manual registration.
7. Add a profile test (copy an integration flow).

Or add a row to `scripts/generate_profiles.py` and regenerate.
