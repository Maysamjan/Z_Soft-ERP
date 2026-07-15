# Build & Release

## Prerequisites (Windows build machine)

- Python 3.11 (64-bit)
- `pip install -r requirements-dev.txt`
- [Inno Setup 6](https://jrsoftware.org/isinfo.php) (for the installer)

## 1. Build the executable

```bash
python scripts/build_exe.py
# equivalent to: pyinstaller --noconfirm --clean installer/zenith.spec
```

Output: `dist/ZenithBusinessERP/` containing `ZenithBusinessERP.exe` plus the
bundled read-only `profiles/`, `migrations/` and `localization_data/`.

The spec (`installer/zenith.spec`):

- entry point `zenith/app/main.py`,
- bundles profile + migration data,
- windowed (no console), app icon (`resources/app.ico` if present),
- Windows version resource from `installer/version_info.txt`.

## 2. Build the installer

Open `installer/zenith_setup.iss` in Inno Setup and compile, or:

```bash
iscc installer\zenith_setup.iss
```

Output: `installer/Output/ZenithBusinessERP-Setup-1.0.0.exe`.

The installer:

- installs into `Program Files`,
- creates the `ProgramData` data tree with user-writable permissions,
- **preserves** customer data on uninstall unless the user ticks the explicit
  data-removal task.

## 3. Versioning

Bump the version in **one** place — `zenith/app/version.py` — and mirror it in
`installer/version_info.txt` and `installer/zenith_setup.iss` (`AppVersion`).

## 4. Smoke test before release

```bash
pytest
python -m zenith.app.cli setup --profile MOBILE_SHOP --name "QA" --password admin123
python -m zenith.app.cli info
```

## Upgrade safety checklist

- [ ] New schema changes are additive migrations (no destructive DDL).
- [ ] `pytest` green, including `test_data_preserved_after_rerun`.
- [ ] Installer keeps the `ProgramData` tree (data-removal task stays opt-in).
- [ ] Pre-migration backup verified in `Backups/`.
