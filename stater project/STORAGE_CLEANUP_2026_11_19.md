# Historical staged-package cleanup — 2026-11-19

Verified: 21 redundant ZIP copies in completed isolated test profiles were removed from C:, totaling 5,208,537,455 bytes (4.85 GiB). Each removed file was first compared byte-for-byte with an existing original/build ZIP and a separately retained content-addressed archive on D:. Independent QA passed before execution; complete post-cleanup preservation verification passed.

Private archive and evidence root:
`D:\NotSoJapanToge_Archives\cleanup_20261119_01`

- `plan.local.json`: exact paths, hashes, counterparts and restoration destinations; SHA-256 `4ea72382d7ab676f0809ebbf5a9ff43973bc3c9a977caa369aa96082f0e32eed`.
- `execution.local.json`: actual removals and free-space observations. No execution failure.
- `retention_resolution.local.json`: explicit mapping from historical staged paths/hashes to verified retained archives.
- `post_verification.local.json`: Passed.
- `qa/independent_qa.local.json`: independent three-way byte comparison, source preservation and pruner review.
- `zip_sha256/`: 13 unique private ZIP payloads, 2,942,869,837 bytes.
- `prepare_cleanup.py`, `prune_staged_duplicates.ps1`, `verify_preservation.py`: exact bounded preparation, cleanup and verification tooling. Do not rerun the consumed pruner.

Preserved and reverified: 11,429 other old-profile files, all 13 original source ZIPs, all 29 existing build ZIPs, all 1,061 files in the latest failed BeamNG_P31R profile, the 98-file protected-state snapshot and all 39 installed-code records (38 containing files, including one ZIP-member pin). No logs, screenshots, settings, caches, source meshes, builds or registry records were removed. Two staged ZIPs without a retained equivalent were left in place.

Historical integrity manifests remain unchanged. A missing path listed in the retention-resolution table is an intentional dematerialization, not an unexplained integrity failure. Existing runtime preflights do not automatically resolve these archive mappings: future scope preparation must explicitly verify the archive hash or restore the exact staged file before comparing historical paths. Do not remove old integrity records or silently skip missing files.

Restoration policy: use only a listed `archived_path`, verify its size and SHA-256, check that `restore_to` is absent and inside the named historical profile, then copy without overwriting and verify the restored bytes. Restoring an old package does not renew any runtime authorization. Avoid bulk restoration onto C:.

C: was completely full before cleanup. At execution completion it had 5,189,390,336 bytes free (about 4.83 GiB); Windows activity can change this value. This is a storage observation, not a BeamNG readiness guarantee. No game was started. The failed 0.40.6 connector attempt and its consumed authorization remain unchanged. Future native testing needs a separately reviewed storage gate and runtime scope.

The earlier partial `reports/storage_cleanup02/inventory.local.json` is retained as evidence of the initial no-space write failure. The completed inventory is on D:. Archives remain private third-party content and must not enter Git or redistribution.

Read-only post-check command used:

```powershell
python -B 'D:\NotSoJapanToge_Archives\cleanup_20261119_01\verify_preservation.py' after
```

The check creates exclusive evidence files and has already completed; preserve its records rather than rerunning into the same output paths.
