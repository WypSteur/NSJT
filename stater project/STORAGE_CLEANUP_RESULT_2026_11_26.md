# Approved duplicate cleanup — 2026-11-26

**Completed and post-verified.** User approved only the proposed 4.48 GiB lot. Exactly 4,416 duplicate generated files were removed, totaling 4,812,807,535 logical bytes. No directory was recursively deleted. No game was launched or staged.

All targets and their retained counterparts were compared byte-for-byte and SHA-256 checked before deletion. The guarded PowerShell executor independently checked the exact pinned scope, resolved paths, source/keeper separation and hashes; it rechecked each target immediately before deletion and wrote intent/removal journal entries. Python path checks rejected hardlinks, reparse points and aliases. Both complete validation passes succeeded before execution.

## What was removed and kept

The six groups remain exactly those in STORAGE_CLEANUP_PROPOSAL_2026_11_26.md: P24 repeat engineering trees (release01/release03), P24R repeat trees/ZIPs (release02/release04), P25R release02 repeat ZIP, and the P25 repeat-verification ZIP. Every removed file has an unchanged retained counterpart recorded by absolute path, length, SHA-256 and original nanosecond modification time.

Original archives, source code, live canonical libraries, P24R accepted release03, usable combined-world references, accepted P31S ZIP/registry, all geographic data, manifests/registries/source metadata, logs/screenshots and runtime profiles remain available. Empty old generated directories may remain; they use negligible space and were not deleted recursively.

Post-verification independently rehashed 3,314 distinct kept copies, checked all 4,416 targets absent and reconciled all journal entries. It passed all 15 source/accepted pins, 14 frozen P34 code pins, 63 watched protected files, current plan/old-cleanup metadata hashes and the frozen P34 session manifest. The pruner's Failure is null. These checks are scoped; they are not a whole-system write audit.

## Evidence and space

Local evidence: `reports/storage_20261126_01`.

Permanent second copy of the restoration ledger, approval, scripts, execution journal, protected snapshots and post-verification:

`D:\NotSoJapanToge_Archives\cleanup_20261126_01`

Candidate plan SHA-256: `bd56ae8424424d0e70180fe0784added54ddd3d8723cd50e6c052aa67fae8502`.

Pruner SHA-256: `0be2e0760e2433057f1c328813796be112733384c6809c5fefa2fca7704a7e02`.

The execution observed C: 6,472,929,280 bytes free immediately before deletion and 11,290,832,896 afterward. Supplemental post-verification observed 11,290,554,368 bytes (about **10.51 GiB**) free. Earlier audit readings were lower; background disk changes are not attributed to this cleanup. Logical duplicate bytes removed are exactly the figure above; free-space differences need not equal file lengths.

## Historical integrity and exact recovery

**4,415 removed paths are still correctly present in the frozen, completed P31S retention list.** That historical full retention check cannot be replayed unchanged until those payloads are restored or a separately reviewed future plan explicitly resolves their dematerialization. No old integrity list was shortened or rewritten. Accepted P31S runnable ZIP/registry and current P34 scope still verify.

For an old repeat-tree replay, select the relevant ledger rows, verify each kept copy's recorded SHA-256/size, require every target absent and within its recorded generated root, create missing generated parent directories, copy exclusively without overwriting, then restore the recorded mtime_ns and verify SHA-256/size again. Do not reconvert source meshes or rewrite old manifests to recover these duplicates. Restore only the subset required; check free space first.

The stored pruner refuses another execution because its attempt/journal already exist. This cleanup grants no runtime authorization, profile reuse, source change or further deletion scope.
