# Playbook — Offline-First & OTA Sync

## Focus Areas
- Base content bundled in APK works 100% offline.
- Remote files: `remote/data.json`, `remote/version.json`, optional `remote/manifest.json`, `remote/policy.json`.
- Update modes: `optional`, `force`, `lock`.
- Announcement and dataVersion visible to user when remote syncs.
- Content-only updates do not require APK rebuild.
- User progress/SRS stored separately from content and preserved on update.
- Atomic update flow: download temp → verify hash → swap → backup rollback.
- `schema_version` and `min_app`/`minVersionCode` checked before applying.
- Never downgrade versionCode.
- Offline limitation: force/lock applies only when device is online and syncs.

## Deterministic Checks
- `remote/version.json` contains `latestVersionCode`, `latestVersionName`, `updateMode`.
- `updateMode` in {optional, force, lock}.
- Manifest items include id, rev, hash, size, url, policy, min_app, schema_version.
- Content-only changes detected and APK build skipped where appropriate.
- State sync and rollback paths are defined.
