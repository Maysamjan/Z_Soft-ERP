"""Single source of truth for application and schema versioning."""

from __future__ import annotations

# Marketing / product version (shown to users, used by the installer).
__version__ = "1.0.0"

# Schema baseline version. The migration engine compares this against the
# `system_versions` table to decide whether core migrations must run.
CORE_SCHEMA_VERSION = "1.0.0"

# Minimum application version that is allowed to *restore* a backup produced by
# this build. Restores from newer schemas onto older apps are rejected.
MIN_RESTORE_APP_VERSION = "1.0.0"

APP_NAME = "Zenith Business ERP"
APP_VENDOR = "Zenith Software"
