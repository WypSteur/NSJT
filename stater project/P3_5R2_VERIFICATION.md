# P3.5R2 — Offline verification and runtime boundary

2026-11-29. **New integrated protocol implemented and independently reviewed. No new native execution, runtime staging or geometry build.**

## What changed

Five new execution files only: `tools/p35r2_contract.py`, `tools/p35r2_collect.py`, `tools/nsjtP35R2Integrated.lua`, `tools/p35r2_runtime.py`, `tools/p35r2_native.ps1`. Three new test modules cover this successor. Historical P35RI/P35RR execution files and their logs/profiles remain frozen; their old STOP and consumed budgets remain intact.

The exact accepted world ZIP is reused, not regenerated: 584,032,285 bytes, SHA-256 `73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d`. Complete member-set and per-member hashes are checked against its retained manifest (2,043 members). This preserves the existing scene, canonical assets, registry, 69,337 Forest placements and 7.5 km road/landscape. No duplicate complete asset library was created.

Three separately enforced groups cover original source/world transforms and ownership, finite geometry through both installed gameengine modes, and the exact twenty-query physics pattern. Four individually named Z=0 differences retain real hits under `observed_z0_query_behavior`; they are never silently changed into finite-geometry matches.

The runtime wrapper consumes each one-start budget before staging/start, requires reviewed Bootstrap before Integrated, saves native exit before optional measurements and retains failed collection as failure. Approval is exact-scope/hash-bound and separate from plan preparation. The new collector requires retained vehicle motion and ordered checkpoint/sample correspondence; four saved-image associations follow arrival and precede the camera return/final record.

## Reproducible tests and independent results

From `C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter`:

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B -m unittest discover -s tests -p 'test_p35r2_*.py' -v
```

**Verified by test:** 33 tests passed in 40.407 seconds, no skips. Frozen output: `D:\NotSoJapanToge_Geodata\p35r2\final_review01\final_tests.txt`.

- `final_review01/collector_review02.json`: 102 independent evidence-derived replay, mutation and actual collector-CLI checks Passed. Source/world and sixty-ray rows derive from retained native evidence; vehicle/camera/image tail is explicitly synthetic and is not a new BeamNG observation.
- `final_review01/runtime_review.json`: 31 actual runtime-function/collector-subprocess branch checks Passed. Synthetic sandbox exercises successful collection, wrong Forest, missing motion, incomplete capture, nonzero exit, collector Error, approval and prior-Bootstrap review gates. Exact-path scope/capacity/current-discovery boundaries are patched only inside the sandbox. No profile staging or game launch occurs.
- `camera_review02/final_review.json`: separate read-only installed-source and cross-file review Passed within stated limits. Independently reviews collector changes, helper/wrapper order, native screenshot completion/path/FS/camera/reset interfaces and all-three-test pinning.
- Eight helper tests are installed-interface/static lexical checks; they do **not** execute BeamNG Lua or constitute a full Lua parser/native smoke test.

Negative coverage includes wrong native source matrix, wrong Forest transform/count, missing/misoriented finite plane, wrong gameengine footprint/point/normal/arguments, unexpected physics difference, absent controls, substituted receipt/contract, stale/missing/reused images, missing motion, mismatched checkpoint samples, views before arrival, incomplete protocol, unapproved/consumed starts, failed collection and abnormal native exit. Native exit 0 cannot override diagnostic failure.

## Exact execution identities

| File | SHA-256 |
| --- | --- |
| `tools/nsjtP35R2Integrated.lua` | `58d8cbefcad076a38262c1ee249c0d22aa526a051cd552cd62cf18cef06f82ac` |
| `tools/p35r2_collect.py` | `555d7353f6d38ee6739e8bfa9bf211d61dfde7f986031b0de293b964bc7289fd` |
| `tools/p35r2_runtime.py` | `620f541ffb54da5a7632a2bf7eb10df47e593200b9200a3380146a314c0cb180` |
| `tools/p35r2_native.ps1` | `4f4a9977ab4c36679840467bd796ca1c2afab803d9691c378d04dd245c695381` |
| `tools/p35r2_contract.py` | `551d44deeb412cfcf79581b729df5bb56026bd46672778dbcdeeba5b003374f9` |
| `protocol01/contract.json` | `6431060389ce8ba49dbda87fb8d88070c3c8df8b408711e934319a6e1a5fc14f` |
| `protocol01/evidence_receipt.json` | `a00805c49a0f3285ef28bc7b98dcdc65d43815226a4500f4eef9b6a4f6ab5d41` |
| BeamNG executable 0.40.6.0.312033 | `e3d05c05332676aa0b90c869b61002e9ab0aaee020a93611715ae7871a4c929a` |

Protocol files live at `D:\NotSoJapanToge_Geodata\p35r2\protocol01`. Full tool/test/installed-source fingerprints and independent review bindings are retained in `D:\NotSoJapanToge_Geodata\p35r2\runtime_qa01\review.json`.

Final independent runtime QA receipt SHA-256: `fb065d435e55ce17fed6236410f4343f98f74ea7b6b9acedca8fc324c4619ab4`. Separate camera review SHA-256: `3a42a160744135194c717e5268bde392000a1d399e0852f4570f52589a255dc6`. Both bind the final code, rather than a previous candidate.

## Prepared context and read-only preflight

Actual preparation completed successfully with:

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B tools/p35r2_runtime.py prepare
& .\tools\p35r2_native.ps1 -Phase Bootstrap -ValidateOnly
```

These are completed preparation checks, not instructions to repeat preparation or launch. `prepare` refuses an existing evidence/profile directory. The actual native wrapper `-ValidateOnly` returned `Read-only preflight passed`, authorized `false`, budget `0`; no profile, staging or game start. Transcript: `D:\NotSoJapanToge_RuntimeEvidence\p35r2_runtime01\bootstrap_validate_only.txt`.

Plan/scope now exist only in that new evidence directory. Scope SHA-256 `d198db81f9ff439429ec834924389267c16ab7b7543ca18e90fe5129ef47eee2`. Both authorizations false, both budgets zero, approval null, Bootstrap unreviewed; both session paths and proposed profile absent. Fifteen immutable source/accepted input pins, 150 frozen historical/native files and 27 code/test/review/installed-source pins are retained. No old manifest or retention record was trimmed.

Fresh protected-state snapshot contains 67 files. Its read-only comparison with the completed ray session has zero changed, added or removed files. Earlier historical drift remains retained without restoration or attribution. `historical_protected_comparison.local.json` and `protected_reference.local.json` preserve that distinction.

Capacity at preparation: C: 7,156,568,064 free bytes (6.67 GiB); D: 59,507,101,696 free bytes (55.42 GiB). Declared engineering reserves pass: C: 2,147,483,648 bytes; D: 1,926,209,565 bytes before staging, including this ZIP plus cache/evidence budget. These are project reserves, not measured official game requirements or a guarantee against later disk exhaustion; wrapper rechecks before staging and launch. No BeamNG process was observed during final preparation.

Final independent preparation review: 47 checks Passed, no blockers, in `D:\NotSoJapanToge_Geodata\p35r2\final_review01\preparation_review01.json`, SHA-256 `c4de65b9fd1db63b4ebcaab98e892bb233a427173550eab35defacc867897892`. It independently rechecks all prepared pins, live protected state and actual read-only preflight, and binds the final runtime proposal SHA-256 `6679edb17849b243587eb6c2ceba2c17e0822ad01da61080422a93379ffd00e7`. The pinned runtime QA receipt is unchanged.

## Limits and acceptance

**Observed:** prior sixty native rays and old source/world/Forest evidence, independently replayed. Historical P35RI_STOP is retained.

**Verified offline:** bounded evidence classification, package preservation, fail-closed protocol/approval/collection branches and installed API references.

**Proposed:** fresh `D:\NotSoJapanToge_Runtime\rural_r2_01`, one empty Bootstrap plus one conditional continuous stock-car Integrated session. Exact procedure and stop conditions: `P3_5R2_INTEGRATED_RUNTIME_PROPOSAL.md`.

**Unknown:** actual execution of this new helper; corrected integrated driving/contact/visual acceptance; exact physical equivalence, grip/friction; wheel contact on remote Option B planes; complete landscape/Forest visual acceptance and reliable FPS/VRAM. Prior accepted P3.1S driving evidence is not a substitute for this route.

Motion samples independently enforce identity, timing, checkpoint positions and the 120 m/s × elapsed + 20 m jump heuristic. No maximum sample gap is enforced; this is not exhaustive proof of uninterrupted motion or wheel contact. Human driving observations remain mandatory. Image association verifies new native full/color job completion, a saved file and bounded position/forward/FOV, not unchanged camera roll. Installed camera-return command is invoked but delayed effective active-camera ownership is not independently read back. Job-ID reuse would fail closed; uniqueness across native runs remains unproven.

No additional ray-only session is needed. No new geometry, GIS acquisition, route change, vegetation deletion, cleanup, third-stage import or artistic decision is part of this milestone.

## Subsequent exact user approval

2026-11-29: user replied `okj` to the exact reviewed two-conditional-start scope. `D:\NotSoJapanToge_RuntimeEvidence\p35r2_runtime01\approval01` preserves the proposal, prior unapproved plan and scope-bound approval. Both one-start budgets are recorded; authorized read-only Bootstrap preflight Passed. Integrated still requires coordinator Bootstrap review. Profile and session directories remain absent, no staging or game launch occurred. Earlier false/zero state in this report is preserved preparation history; it is not the current authorization state.

## Bootstrap native review — 2026-11-30

Human-operated empty-menu session exited 0. Twenty coordinator review checks Passed: exact argv/executable/Bin64 CWD, rural_r2_01/current isolation,0.40.6/D3D12, inactive Steam Cloud, suppression context, medium-integrity intended Windows user, empty mods/no loose overrides,67 protected files unchanged in preparation→before→after→current comparisons, current capacity and source/accepted/code/frozen pins. Log SHA-256 `737615d01153f9865e005e9919f2d821819de743bc6d053c50eb6d5b4012b760`. Full session hashes retained in `D:\NotSoJapanToge_RuntimeEvidence\p35r2_runtime01\review_bootstrap01\review.json`.

Bootstrap is consumed. One already-approved human-operated Integrated session is eligible after authorized read-only preflight Passed. No staging/start by coordinator and no automatic transition. This menu session provides no map/contact/traversal acceptance.

## Integrated interrupted result — 2026-11-30

Both starts are consumed. Native exit0 and complete collection; full protocol correctly remains Failed after user vehicle reset. Three separate prechecks pass. Independent actual-native review verifies263same-stock pre-reset samples and all11ordered checkpoints before STOP. User confirms normal support/two seams/steering/braking and own parking-entry error. Ten driving screenshots retained and inspected; zero prescribed planar views. Source/accepted/staged/frozen/code pins and67 protectedfiles pass. Bounded progression/contact is retained separately; no full protocol or planar contact acceptance. See `P3_5R2_INTEGRATED_NATIVE_RESULT.md` and `review_stop01`; no new staging/start/retry authorized.
