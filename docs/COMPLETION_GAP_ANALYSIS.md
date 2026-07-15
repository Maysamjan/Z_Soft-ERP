# Completion Gap Analysis

_Audit performed by inspecting and running the actual repository (not the
reported feature list). Baseline commit: `8c1a533`._

## Audit method & results

| Check | Result |
|-------|--------|
| `pytest` | **31 passed** (setup, security, retail, backup, 4 engine integrations) |
| `compileall zenith tests scripts` | **OK** — no syntax errors |
| ORM metadata | 41 core tables build; all FKs resolve |
| 31 profile JSONs | Present; registry loads & groups (14 retail / 5 food / 3 repair / 9 education) |
| Qt import (headless) | Failed on `libEGL` until system libs installed; then **UI instantiates offscreen** |
| Main window | Builds a **dynamic sidebar from the installed profile's modules** (verified 15 buttons for MOBILE_SHOP) |

## Existing completed features (verified)

- Universal core: DB engine (WAL, FK pragma), `Decimal`-safe `Money` type, mixins.
- 41-table shared schema; run-once transactional migration engine w/ pre-migration backup.
- bcrypt auth + lockout; action-based permissions enforced in services.
- Universal Party system; data-driven Document/Transaction engine (16 types).
- Inventory ledger; payments; expenses; audit log; backup/restore w/ validation; trial licensing.
- Data-driven profile engine (loader/registry/pydantic) + 31 profiles + module registry.
- Four parent engines with **working, tested** end-to-end flows (retail/food/repair/education).
- Headless CLI; PyInstaller spec; Inno Setup script; 7 docs.

## Partially completed features

- **PyQt6 UI** — real shell (login, first-run wizard, dynamic sidebar) but **content pages are placeholders** (`_Placeholder`). This is the single biggest gap: services exist, usable screens do not.
- **Reporting** — only `report_definitions` rows; **no query/execution/export engine**.
- **Printing** — only `print_templates` rows; **no renderer or preview**.
- **Licensing** — stored & validated, but **not enforced** (no user/branch/profile guard, no read-only mode).
- **Installer** — installs & preserves data, but **no profile-selection wizard pages**; app has no `install_profile.json` reader.
- **Profile-specific fields** — supported generically via `item_attributes`/ledger columns, but **no forms** expose them per profile.

## Missing features

- CRUD UI for parties, items, inventory, sales, purchases, payments, expenses, users, business setup, branches.
- Reporting execution + CSV/Excel/PDF export.
- Print rendering (A4/A5/80mm/58mm) + preview.
- CSV import (products/customers/suppliers/…), with validation & summary.
- Restaurant POS/kitchen screens; repair job-card screens; education screens (beyond service layer).
- Import/column-mapping; sales/purchase returns UI; POS shift open/close.
- Installer custom pages; first-run config reader; licensing enforcement & status screen.

## Broken features

- None found that break tests. The GUI could not previously be _run_ in CI (missing `libEGL`); now resolved by installing system libs and using `QT_QPA_PLATFORM=offscreen` (documented + SessionStart hook added).

## Untested features

- The entire UI layer had **no automated tests** (pytest-qt now added).
- Reporting/printing/import/licensing-enforcement (new — tests added alongside).

## Risks

- **Architecture:** UI risks growing business logic into widgets — mitigated by a UI framework that only calls services.
- **Database:** missing uniqueness for IMEI/serial, document numbers, enrollments; negative-stock only guarded in service — **added DB constraints**.
- **UI:** cannot be run on a stock headless CI without the Qt system libs — documented; SessionStart hook installs them.
- **Installer/Packaging:** Windows-only build path; cannot be executed in this Linux container — scripts provided, Windows steps documented, **no false claim of Windows execution**.

## Recommended implementation order (and what this pass delivers)

1. Backend integrity + profile-specific services (constraints, IMEI/serial, batch/expiry FEFO, unit conversion, returns, partial payment, profit). ✅
2. Reporting engine + CSV/Excel/PDF exporters. ✅
3. Printing template engine (HTML→PDF, configurable). ✅
4. CSV import/export. ✅
5. Real PyQt6 screens on a reusable framework + data-driven specialized fields, tested with pytest-qt offscreen. ✅ (core shared screens + dynamic profile fields)
6. Installer profile-selection pages + first-run config reader + licensing enforcement. ✅
7. Docs, SessionStart hook, packaging refinements. ✅

See [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md) for what remains framework-level
vs. fully hand-built after this pass.
