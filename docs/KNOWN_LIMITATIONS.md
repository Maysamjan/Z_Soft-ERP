# Known Limitations

Honest status after this completion pass. "Complete" means: DB + repository +
service + permissions + UI + validation + error handling + tests + docs +
works end-to-end. "Framework-level" means the mechanism exists and is tested,
but not every profile has a hand-built bespoke screen yet.

## Complete & tested (end-to-end)

- First-run setup, migrations (run-once, transactional, pre-migration backup),
  auth + RBAC, audit log, backup/restore.
- Universal Party, Document/Transaction engine, inventory ledger, payments,
  expenses.
- Retail engine: purchase/sale/returns, partial payment, profit.
- IMEI/serial tracking (DB-unique), batch/expiry FEFO, unit conversion.
- Reporting engine (13 reports) + CSV/Excel/PDF export.
- Printing (HTML + PDF, configurable templates).
- CSV import (products/customers/suppliers) with validation + rollback.
- Licensing enforcement (users/branches/profile/expiry, read-only, grace).
- PyQt6 UI: login, first-run wizard, dynamic sidebar, dashboard, contacts,
  items (with data-driven profile fields for all 31 profiles), sales, users,
  business setup, reports. All covered by headless (offscreen) UI tests.

## Framework-level (mechanism done; more bespoke screens to add)

- **Specialized item fields for all 31 profiles** render via the data-driven
  `MODULE_ITEM_FIELDS` system (mobile/clothing/auto-parts/grocery verified).
  Additional profile-specific *list columns/filters* can be added the same way.
- **Restaurant, repair and education** have complete, tested *service/engine*
  workflows and data models, but their dedicated PyQt6 operational screens
  (kitchen display, repair job card, gradebook) are not yet built — they
  currently show the informative module placeholder. The retail screen suite is
  the reference implementation to extend from.
- **Print templates** cover invoice/receipt/repair/fee; report-card, transcript
  and certificate layouts are defined as generic docs, not yet bespoke.

## Environment / packaging

- **The Windows executable and installer were NOT built or run in this
  environment** (Linux container). The PyInstaller spec, `build_exe.py`, and
  Inno Setup script are provided and reviewed; exact Windows steps are in
  [BUILD_RELEASE_GUIDE.md](BUILD_RELEASE_GUIDE.md). No claim is made that the
  Windows GUI was executed here.
- The PyQt6 UI is verified **headless (offscreen)** via the test suite. Running
  the visible GUI needs a desktop (Windows, or Linux/macOS with a display).
  `scripts/dev_setup.sh` installs the Qt system libraries required for offscreen
  runs in CI/containers.
- SQLite single-file DB: safe for single-user and light local-network use (WAL +
  busy timeout). For concurrent multi-user, migrate to PostgreSQL (the data
  layer is written to allow this without app rewrites) — see ARCHITECTURE.md.

## Not yet implemented

- Scheduled/auto-backup-on-exit timer (manual + pre-migration backups work).
- Excel *import* column-mapping UI (CSV import works; mapping is positional by
  header).
- Vendor-side license key generator tool (documented; client never holds the
  signing secret).
