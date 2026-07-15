# How to Run Zenith Business ERP on Windows

This guide gets the application running on a Windows PC from the source ZIP.

## What this ZIP contains

- **Source code only** — complete Python source, all 31 business profiles,
  database models & migrations, PyQt6 UI, reporting & printing, installer
  scripts, PyInstaller config, requirements, tests, and documentation.
- **No** pre-built Windows executable, **no** installer `.exe`, and **no** demo
  database (a fresh database is created the first time you run the app).

## Prerequisites

- **Windows 10 or 11 (64-bit)**
- **Python 3.11 (64-bit)** — install from <https://www.python.org/downloads/>
  and tick **"Add python.exe to PATH"** during installation.

## 1. Unzip

Extract the ZIP anywhere, e.g. `C:\Zenith`. Open **Command Prompt** (or
PowerShell) in that folder:

```bat
cd C:\Zenith
```

## 2. Create a virtual environment and install dependencies

```bat
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

> `requirements.txt` includes PyQt6, so the desktop UI works out of the box.
> To also run the test/build tooling, use `pip install -r requirements-dev.txt`.

## 3. Run the tests (optional but recommended)

```bat
python -m pytest
```

All tests should pass. (On Windows the GUI tests run normally; no special
environment variable is needed — the offscreen setting is only for headless
Linux/CI.)

## 4. Run the application

```bat
python -m zenith.app.main
```

On first launch the **First-Run Setup Wizard** opens:

1. Choose language (Dari / English).
2. Choose business category.
3. Choose your exact business profile (one of 31).
4. Enter business info and create the administrator account.
5. Confirm — the database is created and the app starts.

Then log in with the administrator username/password you set.

### Headless / quick check (no GUI)

```bat
python -m zenith.app.cli list-profiles
python -m zenith.app.cli setup --profile MOBILE_SHOP --name "My Shop" --password admin123
python -m zenith.app.cli info
```

## 5. Where your data is stored

All customer data lives under:

```
C:\ProgramData\Zenith Business ERP\
    Data\  Backups\  Attachments\  Logs\  Config\  License\
```

It is **never** stored inside the program folder, so updating or removing the
app does not touch your data.

---

## 6. Build the Windows executable (optional)

```bat
pip install -r requirements-dev.txt
python scripts\build_exe.py
```

This produces `dist\ZenithBusinessERP\ZenithBusinessERP.exe` (one-folder build)
with the profiles, migrations and translations bundled in.

## 7. Build the Windows installer (optional)

1. Install **Inno Setup 6** from <https://jrsoftware.org/isinfo.php>.
2. Compile the installer script:

```bat
iscc installer\zenith_setup.iss
```

The installer's custom wizard lets the customer pick language, business category
and exact profile; it writes that choice to
`C:\ProgramData\Zenith Business ERP\Config\install_profile.json`, which the app
reads on first launch. Uninstalling **preserves** customer data unless the user
explicitly ticks the data-removal option.

See `docs\BUILD_RELEASE_GUIDE.md` for full release details and
`docs\KNOWN_LIMITATIONS.md` for current status.
