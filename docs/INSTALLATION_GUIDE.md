# Installation Guide

Full details in [INSTALLATION.md](INSTALLATION.md). Essentials:

## Installer (customer)
1. Run `ZenithBusinessERP-Setup-1.0.0.exe`.
2. Wizard pages: **Language → Business Category → Exact Profile → Install dir →
   Desktop shortcut → Backup folder → Confirm**.
3. The selected profile is written to
   `C:\ProgramData\Zenith Business ERP\Config\install_profile.json`.
4. On first launch the app reads that file and completes setup (DB, migrations,
   seed, admin, modules, menus, reports, print templates, licence).

## First-run fallback
If `install_profile.json` is missing, the in-app first-run wizard runs the full
selection itself — the installer config is a convenience, not a hard dependency.

## Headless
`python -m zenith.app.cli setup --profile SCHOOL --name "Noor" --password admin123`
