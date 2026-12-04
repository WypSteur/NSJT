# Independent P2.3 runtime-preparation QA

2026-11-08, Europe/Paris. Static/read-only review only. QA has not launched BeamNG, staged a package, created a runtime profile, rebuilt completed assets or modified the installation. Runtime acceptance remains pending explicit approval and actual evidence.

## Verified static asset revalidation

`python reports/p23_qa/verify_assets.py` passed against the existing release01 candidates. This reuses the independent XML/material/source verifier from the completed P2.2S QA without invoking its report-writing entry point or changing its historical reports. The generator/converter is not the independent preservation oracle.

- Control ZIP remains `6e90b4d5e17022ae3f1e68bf792369bccc3de6e426259bd56c7ffcafba2bb980`; pair remains `0072f835053fdb9c92b3eeaf57750b140c352ca81c56e6c5f227b72f735ba12a`.
- All 89 files across release01 control/pair still match the existing release02 repeats exactly. Neither build was regenerated.
- Four source/generated DAE comparisons independently validate exact authorized attribute spans, unchanged byte complements and complete parsed XML, unique IDs and resolved references. Counts are 7/14/21/7 spans.
- All seven actual material definitions retain every source property except canonical identity/mapTo and typed texture references. ASPHALT_OLD and CONCRETE values and decorative marking groundType omissions remain unchanged. Red/blue carG diagnostic overrides are absent.
- All 37 pair DDS occurrences match actual source-archive payloads; 30 distinct DDS payloads are packaged. Control has 13 occurrences/payloads. No original source ZIP is a runtime dependency.
- Source TSStatic rendering and collision settings match the accepted P2.1 road/marking chains. Akina road and both Akagi shapes use Visible Mesh Final; Akina markings use None. Exact placements and scale1 are preserved.
- Actual scene object classes are limited to SimGroup, LevelInfo, ScatterSky, TSStatic and SpawnSphere. There is no TerrainBlock, GroundPlane, floor or extra hidden collision instance. Two control or four pair TSStatics are the original bounded chains.
- Persistent canonical identity mappings remain append-only relative to the accepted carG registry. Control/pair registries match.
- Installed executable currently hashes to `43f546374d820e7249d0307cb44767f1253922c3334b4c03f59585ca93a53aea`, size45918840bytes. Read-only Windows FileVersion observation is0.40.5.0.302427.

Detailed source/canonical identities, material fields, source/generated hashes and independent XML results are retained in `assets_verification.json`.

## Native guard review

The finalized `tools/p23_runtime.py`, `tools/p23_native.ps1` and prepared plan were reviewed. Exactly three phases exist: Bootstrap, Control and Pair. Each has one attempt, unique session marker, explicit recorded approval plus human `-Approved`, and no retry or automatic transition. The native wrapper rejects elevation or an existing BeamNG process. It retains the proven executable, Bin64 working directory and exact suppression flags with default renderer; no editor or console mutation path is added.

Bootstrap-to-Control requires actual exit0, frozen/current matching log, exact isolated path/build/D3D12/suppression, no level load, empty mods, empty integrity errors and the session's protected-after snapshot. QA suggested hardening the inherited bootstrap helper to require actual integrity/protected review; the agent implemented this locally and added negative tests. Pair requires the same actual reviewed Control lifecycle plus explicit human support/rolling/steering/braking acceptance and hash-pinned stock-vehicle evidence from inside the completed Control session.

The Pair transition preserves the preceding raw logs and mod database. Before moving a generated Control ZIP, it checks exact absolute source/destination, fixed source hash, new destination and no overwrite. It verifies the archived copy outside active mods, then copies only the fixed Pair ZIP. No original ZIP is eligible. Both phases require exactly one active package, exact generated contents/pins and no loose level override. Screenshot delta baselines prevent attribution of older Control captures to Pair. Failures consume the attempt, preserve evidence and stop.

`python reports/p23_qa/verify_native_preparation.py` passed actual Python Bootstrap preflight and Windows PowerShell wrapper `-Phase Bootstrap -ValidateOnly` (both exit0), with plan bytes unchanged. All three authorization values remain false, all three budgets remain1, and `C:\Users\WypSteur\BeamNG_P23\roads01` plus all three runtime session directories remain absent. This exercised only the wrapper's read-only path; no native game launch or staging occurred. The prepared plan verifies2441 retained files,173 tool/config/test/build records,21 installed fingerprints,13 source archives and35 protected files. Detailed command results are in `native_preparation_verification.json`.

The stock vehicle archive and exact `vehicles/vivace/ardente_S_410Q_DCT.pc` payload are independently hash-validated against the new recorded pin. The required configuration matches the accepted P2.1 baseline. Pinning the installed file alone does not prove the human selects it in the new session; native vehicle-load evidence and review remain required.

**Verdict: static runtime preparation accepted within scope; no unresolved preparation blocker found.** This is not permission to stage or start, and not a native canonical-road acceptance result. QA inspected the completed root-run suite summary in `reports/p23_preparation/full_tests.txt`:212 tests passed in96.752s, no skips. QA did not claim or perform a second whole-suite run. `git diff --check` also exited0; Git's two pre-existing line-ending notices are retained as notices, not test failures.

## Runtime acceptance limits

The immutable road Lua records actual source-shape paths, collision fields, consumer target/material names, definition file/mapTo, groundType and cooked DDS availability. It does not measure wheel contact/friction or emit vehicle configuration. Use native vehicle-load evidence plus human confirmation for the specified installed stock Vivace configuration, and human stationary-support/rolling/steering/braking observations for contact. A registered groundType is not proof of the ground model acting at an actual tire.

The TSStatic isRenderEnabled getter was inconsistent with visible rendering in the accepted carG diagnostic. Do not use its result as a reliable draw-state acceptance gate. Source serialized flags remain protected and screenshots establish visible road pixels.

Native import, actual rendered appearance, all canonical material draw bindings, road support, ground behavior and numerical physical equivalence remain Unknown before these newly authorized sessions. A bounded successful road result will not establish full-stage/forest/terrain/controller/global material isolation or twelve-stage performance. Temporary F8/F7 access to disconnected test patches must not become a production-world transition mechanism.

## Reproducible checks

```powershell
python reports/p23_qa/verify_assets.py
python reports/p23_qa/verify_native_preparation.py
```

Both commands write only their derived results under `reports/p23_qa`. Re-running final native preparation QA is meaningful only before the approved Bootstrap is executed; once the planned runtime phase is consumed, its new-profile/unused-budget checks are expected to reject reuse.
