#!/usr/bin/env bash
# Development / CI environment setup for Zenith Business ERP.
#
# Installs the OS libraries PyQt6 needs to run headless (offscreen) plus the
# Python dependencies, so the full test suite — including the PyQt6 UI tests —
# can run in a fresh container. Safe to run repeatedly.
set -uo pipefail

echo "[zenith] setting up dev environment…"

# Qt needs these shared libraries even in offscreen mode.
if command -v apt-get >/dev/null 2>&1; then
  sudo apt-get update -qq >/dev/null 2>&1 || apt-get update -qq >/dev/null 2>&1 || true
  PKGS="libegl1 libgl1 libglib2.0-0t64 libdbus-1-3 libxkbcommon0 libfontconfig1"
  (sudo apt-get install -y $PKGS >/dev/null 2>&1 || apt-get install -y $PKGS >/dev/null 2>&1) \
    && echo "[zenith] Qt system libraries installed." \
    || echo "[zenith] WARN: could not install Qt libraries (UI tests may be skipped)."
fi

# Python virtual environment + dependencies.
if [ ! -d .venv ]; then
  python3 -m venv .venv
fi
# shellcheck disable=SC1091
. .venv/bin/activate
python -m pip install --quiet --upgrade pip
python -m pip install --quiet -r requirements-dev.txt

# Qt must use the offscreen platform where there is no display.
if [ -z "${DISPLAY:-}" ]; then
  export QT_QPA_PLATFORM=offscreen
fi

echo "[zenith] setup complete. Run:  QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest"
