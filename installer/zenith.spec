# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller build spec for Zenith Business ERP.

Bundles the application into a single windowed executable and ships the
read-only ``profiles/`` and ``migrations/`` data alongside the code. Customer
data is NOT bundled — it is created at runtime under ProgramData.

Build with::

    pyinstaller installer/zenith.spec
"""

from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(SPECPATH).resolve().parent

datas = [
    (str(ROOT / "profiles"), "profiles"),
    (str(ROOT / "migrations"), "migrations"),
    (str(ROOT / "zenith" / "localization_data"), "zenith/localization_data"),
]

hiddenimports = collect_submodules("zenith")

a = Analysis(
    [str(ROOT / "zenith" / "app" / "main.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib"],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ZenithBusinessERP",
    debug=False,
    strip=False,
    upx=True,
    console=False,
    icon=str(ROOT / "resources" / "app.ico") if (ROOT / "resources" / "app.ico").exists() else None,
    version=str(ROOT / "installer" / "version_info.txt"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    name="ZenithBusinessERP",
)
