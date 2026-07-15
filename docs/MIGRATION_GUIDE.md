# Migration Guide

Full details in [MIGRATIONS.md](MIGRATIONS.md). Essentials:

- Migrations are Python callables (DB-agnostic) recorded run-once in
  `migration_history` keyed by `(group, version)`.
- A pre-migration backup is taken automatically; each migration is transactional
  and rolls back on failure.
- Only the installed profile's migration groups run (`profile.database_migrations`).

## Add a migration

1. Add a `Migration(group, version, name, up_fn)` to
   `zenith/core/migrations/core_migrations.py` (core) or `profile_migrations.py`
   (a profile group). `up_fn(session)` performs the change.
2. For new tables, define the model and create just those tables:
   `Base.metadata.create_all(bind=session.get_bind(), tables=[...], checkfirst=True)`.
3. Bump `CORE_SCHEMA_VERSION` in `zenith/app/version.py` for core schema changes.
4. Add a test asserting the new state and that re-running is a no-op.

Updates never delete customer data.
