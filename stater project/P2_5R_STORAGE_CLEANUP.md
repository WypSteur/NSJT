# Generated-build storage cleanup — 2026-11-17

The user authorized deleting old generated versions when stable validated references remain available. Cleanup removed only byte-identical duplicate files from three superseded/repeat engineering trees. No source archives, accepted reference build, package, registry, scene metadata, unique historical controller, runtime profile or log was deleted.

## Executed cleanup

| Historical engineering tree | Duplicate files removed | Logical bytes removed |
|---|---:|---:|
|`build/p25_combined/release01/engineering_tree`|2,024|1,345,603,926|
|`build/p25_combined/release02/engineering_tree`|2,025|1,345,623,743|
|`build/p25r_combined/release02/engineering_tree`|2,026|1,345,623,743|
|Total|6,075|4,036,851,412 (3.76GiB)|

Every deleted file was actually hashed and compared with its retained same-path counterpart before mutation. Stable copies remain fully materialized in `build/p25_combined/release03/engineering_tree` and `build/p25r_combined/release01/engineering_tree`. The repeat P25R ZIP also remains available. All6075targets were independently confirmed outside the current runtime plan's complete frozen integrity scope; no hash list or verifier was weakened to permit deletion.

Old release01's **different19,817-byte `mainLevel.lua` is retained**. All three builds retain their original manifests, registries, source metadata and dependency/behavior ledgers. Historical profiles and failed/successful session evidence remain untouched. The two historical P25trees and repeat P25Rtree are now partially/non-materialized duplicate stores, not standalone unpacked runtime candidates. Their manifests still describe the original complete output intentionally; rehydrate missing files before attempting a complete old-tree verification.

Native PowerShell performed only individual, exact `Remove-Item -LiteralPath` file operations. It checked canonical absolute paths within three explicit generated-tree roots, every ancestor for reparse points, actual target/retained hashes and sizes, duplicate targets and all active integrity pins before the first deletion. No recursive directory deletion, cross-shell deletion, permission change, source mutation, game start or profile migration occurred. The runtime gates remained disarmed during cleanup.

## Evidence and capacity

- `reports/storage_cleanup01/deletion_candidates.local.json`: exact6075file inventory, original SHA-256/size/mtime, retained counterpart and original manifest; one unique file excluded.
- `reports/storage_cleanup01/execution.local.json`: successful execution, Failure null,6075deleted files,4051retained counterparts rehashed and unchanged runtime plan.
- `reports/storage_cleanup_qa01/candidate_plan_review.local.json`: independent8/8candidate checks.
- `reports/storage_cleanup_qa01/pruner_static_review.local.json`: independent deletion-script safety review.
- `reports/storage_cleanup01/post_cleanup_integrity.local.json`: post-cleanup frozen source/runtime scope and accepted build verification.
- `reports/storage_cleanup_qa01/post_cleanup_review.local.json`: independent deletion/copy/unique-history/metadata review.

Post-cleanup independent review passes29/29checks. All6075targets are absent,4051retained counterparts match actual hashes/sizes, and the unique old controller's bytes/timestamp are intact. Root actual runtime verification passes13original archive,39installed,17,774retention,21toolchain and7preparation pins plus the accepted revised-build gate. Current66protected files and the reviewed empty-bootstrap log/profile still match. No proof list was shortened or amended to hide deleted paths.

The execution record observed1,144,479,744bytes free on C: immediately before deletion and5,201,162,240bytes immediately afterward (about4.84GiB free). An earlier project-size scan observed543,305,728bytes free. These are time-specific available-space readings; background changes and the cleanup record itself affect them. Do not equate their difference exactly with deleted file lengths or attribute unrelated free-space changes. The measured logical file deletion is3.76GiB. Generated build/report data before cleanup totaled about16.55GiB, excluding source archives and separate game profiles.

## Exact recovery without changing source assets

Each deleted file has a verified retained copy at the `retained_copy` path in the cleanup ledger. To rematerialize a historical tree, select only ledger rows beneath that tree, require each target to be absent and within its recorded allowed root, copy the retained file with exclusive creation, verify its recorded SHA-256/size, then restore its recorded nanosecond mtime. Create only missing generated parent directories. Do not overwrite the unique release01controller or any currently existing file. This recovers bytes without rerunning a converter, changing material slots or extracting original archives.

For the P25Rrepeat, the unchanged `build/p25r_combined/release02/not_so_japan_toge.zip` is an additional complete source of its engineering-tree members. Rehydration requires sufficient space and deliberate action; it is not automatically performed by runtime preparation. Archived determinism/source QA remains evidence of the original completed builds; replaying a full old-tree comparison requires rehydration first. Ordinary current native validation needs none of the removed copies.

## Continuation policy

The space blocker may be cleared only after the post-cleanup actual frozen-scope checks, protected-state checks, reviewed bootstrap-log checks and current capacity review pass. The already approved single Observation remains unused; no new bootstrap or automatic launch is authorized by cleanup. Its status is recorded in the active plan and CURRENT_STATUS.md.

These readiness checks have now passed. The coordinator observed5,194,678,272bytes free on C: (4.84GiB) and rearmed the same unused approved Observation once; Bootstrap remains consumed. All intermediate storage-hold/arming plans are retained. The operator must still use the guarded native wrapper; no staging or launch occurred in cleanup or readiness review.

For future stages, avoid indefinitely retaining complete independent duplicate trees solely to preserve determinism evidence. Keep manifests, exact package hashes, source mappings, unique logs and a verified usable reference, with a restoration ledger for dematerialized duplicate payloads. Any future cleanup must still check actual byte equivalence and live compiler/runtime dependencies. Pinned historical caches, source repositories and profiles are not automatically disposable.
