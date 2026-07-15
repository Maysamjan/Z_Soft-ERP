# Backup & Restore

Implemented in `zenith/core/backup/service.py`.

## Backups

- **Manual** — `BackupService.create_backup(reason="manual")`.
- **Automatic / pre-migration** — the migration runner takes a backup before
  applying any migration (`reason="pre-core-migration"` / `"pre-profile-migration"`).
- **Pre-restore** — a restore first backs up the current database, so a mistaken
  restore is always recoverable.
- Backups are timestamped `.zbak` files under
  `C:\ProgramData\Zenith Business ERP\Backups\`, copied with SQLite's online
  backup API (safe on a live database), with a recorded SHA-256 checksum and
  size.
- `has_recent_backup()` powers a warning when no recent backup exists.

## Restore validation

Before replacing the live database, a candidate must pass:

1. **File exists**.
2. **Valid SQLite database** — `PRAGMA integrity_check` returns `ok`.
3. **Schema compatibility** — required core tables (`system_versions`,
   `business_profiles`, `users`) are present.

An invalid or foreign file is **rejected** (`BackupError`) and can never
overwrite good data. Application-version and profile compatibility metadata are
recorded in `backup_history` for auditing.

## Retention & location

Backup location and retention are configurable via settings; the default is the
`Backups` directory. Old backups can be pruned by retention policy.
