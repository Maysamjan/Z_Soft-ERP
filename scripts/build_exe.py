#!/usr/bin/env python3
"""Build the Windows executable with PyInstaller.

Run on Windows (or a Windows CI runner)::

    python scripts/build_exe.py

Produces ``dist/ZenithBusinessERP/`` which the Inno Setup script packages into
an installer. See docs/BUILD_RELEASE.md for the full release process.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "installer" / "zenith.spec"


def main() -> int:
    if not SPEC.exists():
        print(f"Spec file not found: {SPEC}", file=sys.stderr)
        return 1
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", str(SPEC)]
    print("Running:", " ".join(cmd))
    return subprocess.call(cmd, cwd=str(ROOT))


if __name__ == "__main__":
    raise SystemExit(main())
