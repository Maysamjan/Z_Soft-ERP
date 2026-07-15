# Build & Release Guide

Full details in [BUILD_RELEASE.md](BUILD_RELEASE.md). Essentials (Windows):

```bash
pip install -r requirements-dev.txt
python scripts/build_exe.py          # PyInstaller -> dist/ZenithBusinessERP/
iscc installer\zenith_setup.iss      # Inno Setup  -> setup .exe
```

- Build **one-folder** first (`dist/ZenithBusinessERP/`) for easy diagnostics,
  then the installer.
- Bundled: profiles, migrations, localization data; app icon; version resource
  (`installer/version_info.txt`).
- Bump the version in `zenith/app/version.py`, `installer/version_info.txt`,
  and `installer/zenith_setup.iss`.
- The installer creates the ProgramData tree with user-writable permissions and
  **preserves data on uninstall** unless the removal task is ticked.

> The Windows build/installer were not executed in the Linux CI container used
> for development; run these steps on Windows. See KNOWN_LIMITATIONS.md.
