# Storage cleanup proposal — 2026-11-26

Read-only audit. **No file has been deleted, moved or archived.** Generated reports are private and ignored by Git. Exact inventory/candidate evidence is in `reports/storage_20261126_01`.

## Observed capacity and scope

C: approximately 3,005,992,960 bytes free (2.80 GiB); D: approximately 63,631,335,424 bytes free (59.26 GiB) at discovery. Repository logical size is 14.663 GiB. Separately scanned historical project profiles on C: total about 2.24 GiB; they are excluded from this proposed cleanup. D: geographic data, tools and current profiles/evidence are also excluded. Normal BeamNG profile and installation were not traversed as cleanup candidates.

The biggest repository consumers are old generated build trees. This audit deliberately keeps current compilation libraries and complete usable references.

## Hash-verified duplicate candidates

| Proposed dematerialization | Retained counterpart | Logical space |
|---|---|---:|
| P24 Akina release01 engineering tree | P24 Akina release02 engineering tree | 0.710 GiB |
| P24 Akina release03 repeat engineering tree | P24 Akina release02 engineering tree | 0.710 GiB |
| P24R Akina release02 tree + ZIP | P24R Akina release01 tree + ZIP | 0.998 GiB |
| P24R Akina release04 repeat tree + ZIP | P24R Akina release03 tree + ZIP | 0.998 GiB |
| P25R combined release02 repeat ZIP | P25R combined release01 ZIP | 0.533 GiB |
| P25 repeat verification ZIP under reports/p25_release | P25 combined release03 ZIP | 0.533 GiB |
| Total | 4,416 duplicate files | **4,812,807,535 bytes / 4.482 GiB** |

Every listed file and retained counterpart was actually SHA-256 hashed and size-compared. No unmatched payload was included. Exact absolute paths, sizes, hashes, original timestamps and restoration destinations are recorded in `hash_verified_candidates.local.json`. None of the retained counterparts is a deletion candidate.

The proposal does not delete original ZIPs, accepted P31S ZIP/registry, P25 asset cache, accepted P24R release03 tree, P25/P25R complete retained references, P33 geography/road/landscape components, Python environment, source code, source metadata, manifests, registry records, logs, screenshots, or runtime profiles. Only the explicitly identified duplicate verification ZIP is proposed under reports.

## Important integrity qualification

The cross-check found 4,415 candidate paths in the **completed P31S historical retention list**. No candidate matches the current P34 plan or previous cleanup keeper mappings examined. This means the old P31S full retention check would fail after deletion unless those exact paths are first restored or a new, explicitly reviewed plan resolves their dematerialized disposition. The P31S runnable ZIP and registry remain present.

Do not claim that old full retention verification remains unchanged. Do not edit historical lists to remove the entries. Before execution, retain a permanent restoration ledger, verify all live compiler/runtime and prior restoration dependencies again, and preserve the old retention evidence verbatim. Historical repeat-tree verification requires rehydration from the recorded kept copies. This is a proposed cleanup, not an executable authorization or an assertion that all future old tests can run without restoration.

## Expected benefit and next action

The proposed first lot would recover about 4.48 GiB on C:, taking free space to roughly 7.28 GiB if background disk usage stays unchanged. Actual free-space change may differ from logical file lengths.

No additional generated full-tree copy or D: archive is required for this lot because exact retained local counterparts already exist. Avoid creating another redundant multi-gigabyte backup just to delete the duplicates. Keep the mapping and original timestamp restoration information instead.

Execution is not performed by the audit. A cleanup executor must use exact file paths, reject aliases/reparse/hardlink targets and changed hashes, validate resolved paths within the named generated roots, refuse deletion of any keeper, stop if BeamNG is running, and record every actual deletion. No recursive profile or source-folder deletion is included. The prior pruning script is bound to the old 2026-11-17 list and must not be reused against this new scope.
