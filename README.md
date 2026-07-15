# Zenith Business ERP

**One codebase. One executable. One installer. Many business profiles.**

Zenith Business ERP is an offline, modular Windows business-management
application. A single product serves 31 different business types — grocery
stores, mobile shops, restaurants, repair shops, schools and more. During
first‑run setup the customer picks their exact business profile, and only the
schema, modules, menus, reports and workflows relevant to that profile are
enabled.

There is **one** application (`ZenithBusinessERP.exe`), **not** a separate build
per business type. The selected profile, its modules, migrations, menus and
permissions are loaded dynamically from data (JSON profile definitions + the
database).

---

## Highlights

- **31 business profiles** across 4 parent engines (Retail/Wholesale, Restaurant
  /Food, Repair/Service, Education) — see `profiles/`.
- **Data-driven profile engine** — add a business type by adding a folder, no
  core changes (see [docs/PROFILE_DEVELOPMENT.md](docs/PROFILE_DEVELOPMENT.md)).
- **Universal core**: users, RBAC, settings, currencies, audit log, backup,
  licensing, universal Party system, universal Document/Transaction engine,
  inventory ledger, payments, expenses.
- **Money is always `Decimal`** — never floating point.
- **Atomic financial posting** — sales, purchases, payments and returns run in a
  single unit of work with automatic rollback.
- **Portable data layer** — SQLite today, designed to migrate to PostgreSQL /
  SQL Server without rewriting the app.
- **Offline first** — everything runs locally; customer data lives under
  `ProgramData`, never in `Program Files`.

## Technology

Python 3.11 · PyQt6 · SQLAlchemy 2 · SQLite · bcrypt · Pydantic · pytest ·
PyInstaller · Inno Setup.

---

## Project layout

```
zenith/                     Main Python package
  app/                      Entry point, bootstrap, constants, paths, version, CLI
  core/                     Universal core
    database/               Engine, session, Base, Money type, mixins
    models/                 All shared-core ORM models (41 tables)
    security/               bcrypt password hashing
    authentication/         Login, lockout, security context
    authorization/          Permission catalogue + enforcement
    audit/ backup/ config/ licensing/ localization/ migrations/
  modules/                  Feature services & repositories (parties, catalog,
                            inventory, documents, payments, expenses, ...)
  engines/                  Parent business engines (retail, food, repair, education)
  profiles/                 Profile engine (loader, registry, pydantic models)
  setup/                    First-run setup service
  ui/                       PyQt6 UI (wizard, login, dynamic main window)
  localization_data/        Dari (fa) + English (en) translations
profiles/                   31 profile definition folders (data)
migrations/                 Reference SQL for core & profile migrations
tests/                      pytest suite (setup, security, retail, backup, engines)
installer/                  PyInstaller spec, version info, Inno Setup script
scripts/                    Profile generator, build script
docs/                       Architecture & operator guides
```

---

## Quick start (development)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   |   macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt

# One-time: install Qt system libs + deps (needed for headless UI tests)
bash scripts/dev_setup.sh

# Run the test suite (UI tests use the offscreen Qt platform)
QT_QPA_PLATFORM=offscreen pytest

# Headless: list profiles, set up an installation, inspect it
python -m zenith.app.cli list-profiles
python -m zenith.app.cli setup --profile MOBILE_SHOP --name "Kabul Mobiles" --password admin123
python -m zenith.app.cli info

# Launch the desktop UI (requires a graphical desktop)
python -m zenith.app.main
```

> The GUI needs a real desktop (Windows, or Linux/macOS with Qt platform
> plugins). The **core, services, setup, migrations and all business workflows
> are fully headless and covered by the test suite**, so they run anywhere.

## Building the Windows app

See [docs/BUILD_RELEASE.md](docs/BUILD_RELEASE.md). In short, on Windows:

```bash
pip install -r requirements-dev.txt
python scripts/build_exe.py        # -> dist/ZenithBusinessERP/
# then compile installer/zenith_setup.iss with Inno Setup -> setup .exe
```

## Data location

All writable data lives under:

```
C:\ProgramData\Zenith Business ERP\
  Data\  Backups\  Attachments\  Logs\  Config\  License\
```

Updating or uninstalling **never** deletes this data unless the customer
explicitly opts in during uninstall. See
[docs/BACKUP_RESTORE.md](docs/BACKUP_RESTORE.md).

---

## Documentation

| Guide | Contents |
|-------|----------|
| [COMPLETION_GAP_ANALYSIS.md](docs/COMPLETION_GAP_ANALYSIS.md) | Verified audit: what's done / partial / missing |
| [KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md) | Honest status; framework-level vs bespoke |
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | Layers, engines, patterns, data flow |
| [DATABASE.md](docs/DATABASE.md) | Schema, party & document engines, money handling |
| [BUSINESS_PROFILES.md](docs/BUSINESS_PROFILES.md) | All 31 profiles and their modules |
| [PROFILE_DEVELOPMENT_GUIDE.md](docs/PROFILE_DEVELOPMENT_GUIDE.md) | Add a new business profile |
| [MIGRATION_GUIDE.md](docs/MIGRATION_GUIDE.md) | Migration engine, ordering, updates |
| [INSTALLATION_GUIDE.md](docs/INSTALLATION_GUIDE.md) | Install & first-run wizard |
| [BACKUP_RESTORE_GUIDE.md](docs/BACKUP_RESTORE_GUIDE.md) | Backup, restore, safety rules |
| [LICENSING_GUIDE.md](docs/LICENSING_GUIDE.md) | Trial/full licence, enforcement |
| [TESTING_GUIDE.md](docs/TESTING_GUIDE.md) | Running & writing tests (incl. headless Qt) |
| [BUILD_RELEASE_GUIDE.md](docs/BUILD_RELEASE_GUIDE.md) | PyInstaller + Inno Setup release |
| [USER_GUIDE_ENGLISH.md](docs/USER_GUIDE_ENGLISH.md) · [USER_GUIDE_DARI.md](docs/USER_GUIDE_DARI.md) | End-user walkthroughs |

## License

Proprietary. © Zenith Software.
