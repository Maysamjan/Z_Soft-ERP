# Installation & First-Run Setup

## Installing (customer)

1. Run `ZenithBusinessERP-Setup-1.0.0.exe`.
2. The app installs into `C:\Program Files\Zenith Business ERP\`.
3. Writable data directories are created under
   `C:\ProgramData\Zenith Business ERP\`.

## First-run wizard

On first launch the setup wizard runs (backed by
`zenith/setup/first_run.py`, so it is fully testable headlessly):

1. **Language** — Dari (default) or English (Pashto reserved for later).
2. **Business category** — Retail, Food, Repair, or Education.
3. **Exact business profile** — one of the 31 profiles in that category.
4. **Business information** — name, owner, phone, email, address, logo, primary
   & secondary currency (AFN/USD/PKR/IRR), date system (Solar Hijri / Gregorian),
   financial year, administrator username & password.
5. **Confirm & create** — the wizard then:
   1. creates the customer database,
   2. runs core migrations (after an automatic backup),
   3. runs the selected profile's migrations,
   4. registers installed modules,
   5. inserts default settings,
   6. creates the administrator account (bcrypt-hashed password),
   7. builds menus from the profile,
   8. registers default reports,
   9. registers print templates,
   10. activates a trial licence,
   11. marks setup complete,
   12. launches the application.

If any step fails on a brand-new install, the partial database is removed so no
half-configured installation stays active.

## Headless setup (automation / CI)

```bash
python -m zenith.app.cli setup --profile SCHOOL --name "Noor School" --password admin123
python -m zenith.app.cli info
```

## Data & upgrades

- Customer data lives under `ProgramData`, never in `Program Files`.
- Updating or uninstalling preserves the database, backups, attachments and
  licence unless the customer explicitly opts into data removal at uninstall.
