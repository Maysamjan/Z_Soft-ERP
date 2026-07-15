# Testing Guide

## Running the tests

```bash
# One-time (installs Qt system libs + Python deps for headless UI tests)
bash scripts/dev_setup.sh

# Run everything (UI tests need the offscreen Qt platform)
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest
```

68 tests currently pass. Groups:

| File | Covers |
|------|--------|
| `test_setup_and_migrations.py` | DB creation, migrations, run-once, profile isolation, data preserved after update |
| `test_security.py` | password hashing, login/lockout, permission enforcement, approved-doc deletion blocked |
| `test_retail_flow.py` | purchase/sale inventory moves, payments, expenses, atomic rollback |
| `test_profile_features.py` | IMEI uniqueness, sell/return, batch FEFO, expiring stock, unit conversion, returns, partial payment |
| `test_reporting.py` | report queries, profit permission, CSV/Excel/PDF export |
| `test_printing.py` | invoice/receipt HTML + PDF, print permission |
| `test_import_export.py` | CSV import, duplicates, full/partial rollback |
| `test_backup.py` | backup, restore validation, rejection of bad files |
| `test_engine_integrations.py` | full flow per parent engine (retail/food/repair/education) |
| `test_ui_screens.py` | PyQt6 screens (offscreen): dynamic menus, profile fields, create flows |
| `test_licensing_install.py` | licence enforcement, install-config reading |

## Headless Qt notes

- Set `QT_QPA_PLATFORM=offscreen` (the test `conftest.py` also sets it).
- The suite provides its own `qapp`/`qtbot` fixtures and disables the pytest-qt
  auto-plugin (`-p no:pytestqt` in `pyproject.toml`) because that plugin blocks
  on `QApplication` init in some containers.
- Modal `QMessageBox` calls are patched non-blocking in UI tests so nothing
  waits for a click.

## Writing new tests

- Use the `make_installation(profile_code)` fixture for a fresh, isolated DB.
- Use `make_app_context(profile_code)` for a logged-in `ApplicationContext`
  (as the GUI uses) when testing screens.
- Everything runs under a pytest `tmp_path`; no real ProgramData is touched.
