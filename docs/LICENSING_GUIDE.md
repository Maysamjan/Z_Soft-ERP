# Licensing Guide

Implemented in `zenith/core/licensing/`.

## Model

`license_information` stores: type (TRIAL/FULL), key, machine id, status,
expiry, max users, max branches, allowed profile, allowed modules.

- **Trial** — activated automatically during setup (30 days, ≤3 users).
- **Full** — applied via `LicenseService.apply_full_license(key, profile)`.

## Enforcement

| Rule | Where |
|------|-------|
| Max users | `enforce_user_limit` — checked in `UserService.create_user` |
| Max branches | `enforce_branch_limit` |
| Profile binding | `enforce_profile(profile_code)` |
| Expiry + 7-day grace → read-only | `is_read_only` |
| Validity | `is_valid` |
| Machine binding | `machine_id()` (hash of host + MAC) |

`status_summary(session)` returns everything the licence-status screen needs.

## Security boundary

The **signing secret is never shipped in the client**. The client only
*verifies/stores* a licence. A separate vendor-side generator tool (to be built)
holds the private key and issues keys bound to a machine id + profile. Keeping
this boundary is why licensing lives in its own module, decoupled from business
logic.

## Building the vendor generator (future)

1. Create a standalone CLI (separate repo) holding the private key.
2. Input: customer machine id, profile, limits, expiry.
3. Output: a signed licence key.
4. The client verifies the signature with the bundled **public** key and calls
   `apply_full_license`.
