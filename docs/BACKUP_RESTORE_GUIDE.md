# Backup & Restore Guide

Full details in [BACKUP_RESTORE.md](BACKUP_RESTORE.md). Essentials:

- **Backups**: manual, automatic pre-migration, and pre-restore. Timestamped
  `.zbak` files with SHA-256 checksum under `…\Backups\`, copied via SQLite's
  online backup API.
- **Restore validation** rejects a candidate unless it is a valid SQLite DB
  (`PRAGMA integrity_check`), passes schema compatibility (core tables present),
  and (recorded) app-version/profile compatibility.
- A restore first backs up the current DB, so mistakes are recoverable.
- `has_recent_backup()` powers a "no recent backup" warning.

API: `zenith/core/backup/service.py::BackupService`.
