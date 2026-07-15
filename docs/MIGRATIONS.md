# Migrations & Updates

## Engine

`zenith/core/migrations/engine.py` implements a small, reliable runner:

- Each migration is a Python callable receiving a SQLAlchemy `Session`
  (DB-agnostic — same migration runs on SQLite now and PostgreSQL later).
- Applied migrations are recorded in `migration_history` keyed by
  `(group_name, version)` with a **unique constraint**, so every migration runs
  **exactly once**.
- Migrations run in deterministic order (group, then numeric version).
- The whole batch is preceded by an **automatic backup** (pre-migration).
- Each migration runs inside a transaction; on failure it **rolls back** and is
  retried on the next run (no partial state, no history row).

## Groups

| Group | Purpose |
|-------|---------|
| `core` | Shared schema (41 tables), document types/statuses, currencies |
| `retail` | Retail engine (no extra tables — uses core) |
| `food` | Restaurant tables + recipes |
| `repair` | Repair engine (no extra tables — uses documents) |
| `education` | Academic years, classes, enrollment, attendance, exams, results |
| `mobile_shop`, `repair_mobile`, `education_school` | Feature hooks |

A profile's `database_migrations` list selects which groups run. Only the
installed profile's groups are applied, so a grocery store never gets education
tables and a school never gets restaurant tables.

## Reference SQL

`migrations/core/*.sql` and `migrations/profiles/*/` contain human-readable SQL
mirrors of the schema for operators/DBAs. The authoritative migrations are the
Python callables in `zenith/core/migrations/`.

## Updates

An application update ships new migrations. On launch (or via setup) the runner:

1. takes a pre-migration backup,
2. applies any pending **core** migrations,
3. applies pending migrations for the **installed profile's** groups,
4. records each in `migration_history`.

No update deletes customer data. Re-running with nothing pending is a no-op
(verified by `tests/test_setup_and_migrations.py::test_duplicate_migrations_prevented`).

## Version tracking

- `system_versions` — applied core schema version.
- `migration_history` — every applied migration.
- `profile_versions` — applied version per installed profile.
