# P2.5R — early-world distant-backdrop display policy

2026-11-17. The artistic director requests that distant circular background planes no longer appear in early generated versions. The original sources, backdrop geometry and textures remain available for later art direction. This is an intentional generated scene-policy change, not a correction to source geometry or a claim of unchanged source visual equivalence.

## Bounded implementation

`tools/p25r_background_policy.py` is a deterministic assembly postpass over the frozen packaging-corrected combined ZIP in `build/p25r_combined/release01`. It does not repeat canonical conversion. Pipeline order is accepted canonical combined assembly → empty-group folder closure → this versioned backdrop policy. Future builds selecting this policy must apply the postpass explicitly; rebuilding the historical source-equivalent assembly alone intentionally retains its backdrops.

The postpass removes exactly these eight complete serialized TSStatic records from the two active exported-scene members:

| Region | Generated source-qualified instance |
|---|---|
| Akina | `p24_akina_886c6b19f04e8e0228e6` |
| Akina | `p24_akina_a524cbacb557fcaef81d` |
| Akina | `p24_akina_1d7d35eeb1278d11d1dd` |
| Akina | `p24_akina_f30961b32e39cd7c9bca` |
| Akagi | `p25_akagi_cfbc5dfdfb9c98384f2f` |
| Akagi | `p25_akagi_5a34553bf89f1fb0dd18` |
| Akagi | `p25_akagi_321f6994404ee59082ec` |
| Akagi | `p25_akagi_e4cfef29c8d848859d0c` |

Every candidate must match its complete serialized-line SHA-256, exact containing member, TSStatic class and `collisionType:None`. Missing, duplicated, altered or collision-bearing candidates are rejected. Removal is from generated active metadata only. It does not rely on `isRenderEnabled:false`, which the original instances already declared despite their native `hidden:false` state.

All retained serialized scene lines are byte-identical, including omitted fields. No mesh, material, texture, terrain, forest, spawn, AI node, environment or controller payload changes. The eight DAE consumers' original resources remain packaged; no asset is pruned or re-exported. Satellite overlays, global sky, local forest billboards and ordinary vegetation are not part of this policy.

`source_disposition_overlay.json` retains every excluded record, source path/line, generated path, UUID, original serialized-line SHA-256 and exact base64-encoded line bytes. Restoration inserts the retained lines at their recorded original generated line locations in each affected member, then verifies the accepted input member SHA-256. Rebuilding the frozen input is an additional reversal path. Never overwrite the accepted release to perform reversal.

## Scene and resource accounting

| Quantity | Frozen input | Policy candidate |
|---|---:|---:|
| Original source records accounted for | 2,448 | 2,448 |
| Active generated records | 2,437 | 2,429 |
| Active TSStatic including one disclosed diagnostic witness | 2,363 | 2,355 |
| Original source TSStatic active | 2,362 | 2,354 |
| Forest placements retained | 69,337 | 69,337 |
| Forest types / managers | 35 / 1 | 35 / 1 |
| TerrainBlocks / spawn definitions | 2 / 4 | 2 / 4 |
| SimGroups | 20 | 20 |
| Runtime ZIP members | 2,026 | 2,026 |

Source accounting is 2,428 active original records + 12 previously documented unified world-owner dispositions + eight explicitly inactive distant backdrops = 2,448 original records. The one noncolliding omitted-position forest-mesh witness remains an additional diagnostic record, not an original source object.

The twenty SimGroup folders remain valid, including the zero-byte child file that fixed the cloud-group loader error in the reviewed native run. Deterministic source names, retained UUIDs, stage translations, scale, collision flags and groundType associations remain unchanged. The canonical registry hash remains `56da9665c522a09bb765d00e2291a016e913a7f85574f7d028acecc1787270f7`.

The package still contains exactly one authored level, `not_so_japan_toge`, with one world controller and one Forest manager. Neither source ZIP is a runtime dependency. Rights remain unknown and restricted to private local experimentation; self-contained packaging grants no redistribution rights.

## Build, tests and review

The new output is `build/p25r_background/release01`. It contains one self-contained ZIP, two small changed-scene overlays, a manifest, copied registry, policy and source-disposition ledger. It deliberately has no duplicate materialized engineering tree. Actual repeat packaging uses a new guarded temporary directory under the ignored build parent, compares complete ZIP hashes, records the result and removes only that new temporary output. Historical releases, evidence and profiles remain untouched.

Reproducible commands from the repository root:

```powershell
python tools/p25r_background_policy.py --output build/p25r_background/release01 --verify-repeat
python -m unittest discover -s tests -p test_p25r_background_policy.py -v
```

The first command requires a fresh release directory; use `release02` or another unused release name for a later reproduction. It rejects overwriting an existing output. The existing package must not be silently rebuilt in place.

Unit tests establish static behavior, not native appearance.

### Completed package and reproducibility

The fresh package `build/p25r_background/release01/not_so_japan_toge.zip` is 571,783,469 bytes, SHA-256 `af1f50d1fe49974f175f446c95513f2c25bc805226d59c917e35361ca19d35b7`. Its manifest SHA-256 is `08162bcacd3e98fa69990335eccc229cb94cb7ed23779c81528ad61edcccce68`; the source-disposition overlay SHA-256 is `f0444c72f4998d8e8f07ef8744fb2993894c7ddf2816821e13d17b3274aa94ab`.

An actual second ZIP was written from fresh preparation, compared by SHA-256 and size, then its newly created guarded temporary directory was removed. `repeat.local.json` records equal complete archive hashes, equal prepared manifest/overlay/ledger and successful temporary cleanup. No historical release was deleted for this repeat. Only one new package is retained; all 2,026 member names remain present and exactly two scene payloads differ from the frozen input.

**9/9 new automated tests passed**, without skips, in 4.821 seconds (`tests_review02.txt`, `verification_review02.local.json`). They cover actual frozen records, exact eight-object whitelist, collision preservation, exact retained line bytes and reversible restoration, all group folders, missing/duplicated/altered candidates, retained typed name/UUID/selector references, temporary cleanup scope, all 2,026 packaged payloads, registry and source hashes, and actual repeat determinism. The earlier successful test output is also retained; the second run verifies a test-storage assertion refinement allowing future separate versioned releases.

The coordinator additionally reran **7/7 existing targeted source/canonical geometry tests** in 8.171 seconds. The record is `reports/p25r_observation_review01/source_regression.local.json`. The original strict DAE verifier was not weakened, and no source converter was changed in this phase.

**Independent static QA: 34/34 checks passed**, recorded in `reports/p25r_background_qa01/review.local.json`. The reviewer independently streamed and hashed every input/output ZIP member, proved exactly two payload differences, reconstructed both original scene members from the retained lines and exclusion ledger, verified all twenty folder closures and retained references, and searched runtime JSON/Lua/text for excluded names or UUIDs (none remain). The reviewer also verified the actual eight original noncolliding source consumers, registry continuity, unchanged forest/terrain/collision resources, all source dispositions, source/install/protected pins and the closed profile's 1,751 files without mutation.

The independent reviewer checks the repeat record against the current package and confirms that its temporary output is gone; it cannot independently read already deleted temporary bytes. The actual second build and equal complete archive hash are evidenced by the builder's retained repeat record and executed tests. Neither the unit tests nor independent static QA asserts native rendering success for this derivative.

## Runtime boundary and next work

This candidate is **not staged or launched**. Removal of its eight active scene records is statically checkable; disappearance of the observed bands in the renderer remains **Unknown**. Other source billboard scenery and the unfinished space between regions can remain visible. No replacement landscape is generated.

The consumed `p25r_native.ps1 -Phase Observation` scope belongs to the older package and profile. Its guard correctly rejects another start. The new candidate must not be substituted into that consumed scope or paired with the old eleven-candidate logger, which expects the excluded objects to exist. The independent static TSStatic-plus-forest active shape-reference union becomes **1,325**, versus 1,328 in the accepted input: three distinct backdrop shapes remain packaged but no longer actively instanced. This is a static expected set, not a newly observed native import count. Future guards must derive expectations from this candidate rather than reuse the old 1,328-import assertion. No authorization, session record or historical failure is reset.

There is no need for another general driving or startup investigation. A future separately approved native scope can confirm the new policy during the next meaningful combined-world session. It must pin this package, use a fresh isolated profile and state the required observations clearly. No game start is requested or performed solely to recreate missing labels from the closed session.

The user's priority is now a reusable connection workflow for the two viable regions, within the one-level architecture. The next scoped engineering proposal should reuse verified road terminals, stage frames and preservation corridors. It must distinguish an automated connection planner from authorized construction of physical connectors. No connector, final artistic placement, new landscape, third region or production teleportation system is implemented here.
