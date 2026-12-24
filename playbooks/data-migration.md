# Playbook — Data Integrity & Migration

## Focus Areas
- IDs are immutable; never reuse deleted IDs (mark archived instead).
- Every content JSON includes `schema_version`.
- Version and schema checks before applying updates.
- User progress/SRS/error logs stored separately from content.
- Content updates never wipe user data.
- Migration steps documented and backward compatible where possible.
- Manifest/hash/rev used to detect changed items only.
- Atomic swap with backup for rollback.
- No silent removal of required keys in `remote/*.json`.

## Deterministic Checks
- Required keys present in `remote/*.json`.
- `schema_version` and `min_app` validated when present.
- ID stability check for renamed/deleted entries.
- Diff guard blocks removal of required keys without explicit approval.
