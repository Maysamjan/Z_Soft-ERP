# Architecture

## Principle

> One codebase · one executable · one installer · many business profiles ·
> independent customer database · shared core updates · profile-specific
> migrations · no customer-specific code.

Zenith is built in two levels:

1. **Universal Core** — shared by every profile (users, RBAC, settings,
   currencies, audit, backup, licensing, parties, documents, inventory,
   payments, expenses).
2. **Profile-specific modules** — only what the selected profile enables.

## Layered flow

```
PyQt6 UI  →  Application Service  →  Domain rules  →  Repository  →  SQLAlchemy  →  DB
```

- The **UI never touches SQL** and never contains financial posting logic.
- **Services** own the unit of work, enforce permissions and apply business
  rules.
- **Repositories** (`zenith/modules/common.py::BaseRepository`) are thin data
  access; they never open transactions.
- The **`Database.unit_of_work()`** context manager is the single transactional
  boundary — commit on success, rollback on any exception.

## Data-driven profile engine

Profiles are pure data (`profiles/<CODE>/profile.json`), validated by Pydantic
models (`zenith/profiles/models.py`) and served by a registry
(`zenith/profiles/registry.py`). There are **no `if business_type == ...`
chains**. Instead:

- **Registry / Loader** discover and cache profile definitions.
- **Module Registry** (`zenith/modules/module_registry.py`) resolves which
  modules/menus are active at runtime.
- **Factory / Strategy** — parent *engines* (`zenith/engines/*`) compose shared
  services into category workflows; document behaviour is selected from the
  data-driven `document_types` table, not code branches.

## Parent business engines

| Engine | Module | Workflow |
|--------|--------|----------|
| Retail & Wholesale | `engines/retail.py` | purchase → stock in → sale → stock out → payment |
| Restaurant & Food | `engines/food.py` | order → kitchen → payment → ingredient consumption |
| Repair & Service | `engines/repair.py` | intake → diagnosis → repair → parts → payment → delivery |
| Education | `engines/education.py` | registration → enrollment → attendance → fees → exam → result |

These are **logical groupings inside one app**, not separate programs.

## Universal Document & Transaction engine

Every commercial transaction is a `documents` row with `document_lines`. The
`document_types` table declares, per type: whether it affects stock / accounting
/ cash, the stock direction, whether approval is required, whether it can be
edited after approval, and whether cancellation reverses. Approved financial
documents are **never hard-deleted** — they are cancelled with reversing
inventory movements.

## Money & correctness

- Money is a custom `Money` SQLAlchemy type that always yields `Decimal`
  (`zenith/core/database/base.py`). On SQLite it is stored as a fixed-point
  string to defeat SQLite's `REAL` affinity; on PostgreSQL/SQL Server it maps to
  native `NUMERIC`.
- Quantities and balances are aggregated in Python from ledger rows, so results
  are exact regardless of the backing database.

## Security

- bcrypt password hashing, account lockout, session/security context.
- Permissions are **action-based** and enforced in the service layer — hiding a
  UI button is never the only check.
- Append-only audit log; normal users cannot edit or delete audit rows.

## Portability to PostgreSQL / SQL Server

- All access goes through SQLAlchemy ORM; no raw string-built SQL.
- Migrations are Python callables (DB-agnostic), not SQLite-specific DDL.
- The `Money` type already switches to native `NUMERIC` off SQLite.
- Swap the engine URL in `Database(...)` — services and repositories are
  unchanged.
