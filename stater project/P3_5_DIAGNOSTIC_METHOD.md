# P3.5 — Versioned collection and a discriminating terrain test

2026-11-26. **Verified by test:** the new offline collector executes its actual Diagnostic branch on retained P3.4 evidence. **Unknown:** a future planar/native comparison has not been built or run. This document is a method and acceptance contract, not a runtime proposal or an authorization request.

## Historical recovery, without rewriting the failed experiment

`tools/p35_collect.py` imports the actual installed project helper `p31_native_health.scene_failures`. It does not import the nonexistent `classify_mission_load`, edit any `p34*` tool, rerun its consumed collector, stage content or start BeamNG.

The actual command was:

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B tools\p35_collect.py collect --protocol p34 --log 'D:\NotSoJapanToge_RuntimeEvidence\p34_terrain02\session_diagnostic01\runtime\beamng.log' --exit 'D:\NotSoJapanToge_RuntimeEvidence\p34_terrain02\session_diagnostic01\exit.local.json' --contract 'D:\NotSoJapanToge_Geodata\p35\collector_inputs01\p34_contract.json' --screenshot-root 'D:\NotSoJapanToge_RuntimeEvidence\p34_terrain02\recovery_diagnostic01\screenshots' --output 'D:\NotSoJapanToge_Geodata\p35\collector01'
```

Exit **1 is intentional diagnostic rejection**, not a game crash or collection exception. `result.json` records native exit **0**, collection **Complete**, no collection errors, nine observations, four copied PNGs, two matching reference transforms and two failed yaw transforms. Collision and effective camera evidence remain **Unknown**. Its 17-file frozen-session manifest was rehashed after collection: all bytes unchanged. Existing P3.4 closure/history is retained, including its collector failure.

The output directory is already consumed and must not be reused. No new native session occurred. A repeat offline test uses a different temporary output, without touching the old session.

## What the new collector proves

Its three independent fields are `native_exit_code`/`native_process`, `collection_status`/`collection_errors`, and `diagnostic.verdict`/failures/unknowns. Exit 0 cannot erase failed geometry or an incomplete collection. Collection itself always returns `accepted: false`; visual interpretation and wheel-contact acceptance require their own reviewed evidence.

The parser accepts only native log records with exact producer `GELua.nsjtP35Terrain.P35` (or the explicitly historical P34 producer). Console command echoes and unrelated text containing marker names do not count. One parsed capture-complete marker is required; a native stop marker refuses acceptance. Duplicate, missing or unexpected observation identities fail.

For future `nsjt-p35-diagnostic-contract/1`, the validator requires:

- One exact `not_so_japan_toge/main.level.json` mission; expected native surface transforms.
- Per-surface finite-footprint inside, outside, rotated-only and unrotated-only vertical probes; independent positive and negative collision controls, unique coordinates, declared expected hit states and elevations.
- Matching ray origins/lengths, finite results, expected hit elevations and actual target attribution. A distance-only result can remain **Unknown**, even when every distance agrees.
- Per-surface camera targets with actual delayed pose, normalized quaternion, independently consistent forward direction, FOV and a content-hash-associated screenshot. A requested pose or same-frame getter is insufficient.
- A fresh disjoint output; input fingerprints and copy hashes. No overwriting completed collection or input-directory outputs.

This schema deliberately rejects the old P3.4 contract. Its strict synthetic tests are **collector tests**, not evidence that a new native fixture, ray target-attribution API or camera timing has passed.

## Supported camera getters and proposed sequencing

**Observed installed code:** `D:\SteamLibrary\steamapps\common\BeamNG.drive\lua\ge\extensions\core\camera.lua`, SHA-256 `a95a24a1d95c98235d7dfa58978c413778e83f129a3abce1f0bc5a0039c168d0`. Lines 1812–1876 implement and export `core_camera.getPosition()`, `getQuat()`, `getForward()` and `getFovDeg()`. They read the main context's **finalCameraData**; the forward getter rotates the native forward vector using the final quaternion. `onPreRender` calls `cameraUpdate.onPreRender`; a setter return is not an update/readback guarantee. Hashed excerpts are retained in `collector01/installed_camera_evidence.json`.

The installed `mcp/tools/camera.lua` also uses the position/quaternion/FOV getters. Its presence is evidence of API usage, not permission to activate MCP, camera tools or the Material Editor.

**Proposed future helper state machine:** switch to free camera once; wait at least one update; apply the explicit target pose; wait for later updates; read actual position, quaternion, forward and FOV. Require several consecutive readbacks within declared tolerances and stable mode before declaring the view ready. Log applied/readback update counters and the final getter values, not the setter arguments. Timeout, missing getter, mismatching orientation or a horizon-level result must prevent a ready marker. The collector requires a strictly later readback and quaternion/forward consistency; repeated stability and update ordering must additionally be verified in the actual helper before runtime approval.

Use bounded overhead and oblique views with clearly colored project-authored corner/edge markers, labels and known world coordinates. Diagnostic markers must have collision disabled and occupy no tested ray column. Determine altitude/FOV from the finite footprint and screenshot aspect ratio; do not reuse P3.4's 40 m view above a 3584 m square. Capture near a footprint edge as well as the whole shape so a small yaw difference is distinguishable. Read back again adjacent to each capture and associate its actual image hash during collection. The current collector only verifies that a supplied hash matches a collected image; reliable timestamp/capture association still needs a reviewed helper or manual evidence record, not an invented promise.

## Physical interpretation and target attribution

The future comparison needs separated native reference and planar candidate surfaces with no generic support plane. Put a small known project-authored collision deck at a distinct elevation as the positive control; the negative control must be an empty ray column outside all collider bounds. Use expected hit elevations, not merely a nearer/no-nearer comparison. Add target-inside/outside, rotated-only/unrotated-only points with finite margins derived from the actual transformed polygon. Keep the vehicle and all diagnostic markers out of every ray volume.

**Observed installed code:** `editor/rayCastTest.lua` explicitly distinguishes “Gameengine Raycast” (`Engine.castRay`, returning `pt`/`norm`) and “Physics Raycast” (`castRayStatic`, distance only). It temporarily disables forest collision in its editor branch; that mutating operation is **not** adopted here. Its game-engine ray hit is not proof of physics target identity. No supported read-only physics target-ID API has been established by this investigation.

Consequently a future distance-only physics ray needs an independently reviewed isolation certificate covering the complete swept ray volume and all active colliders, plus working positive/negative controls and correct elevation. The present strict collector has **no certificate bypass**: without actual target attribution it returns Unknown. If such a certificate path is implemented later, it needs separate negative tests and review; do not fabricate a target name in the logger. Wheel support and ordinary vehicle contact still require explicit human/native tests. Neither render picking nor a static ray proves friction or full TerrainBlock query equivalence.

## Tests and next boundary

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B -m unittest discover -s tests -p test_p35_collect.py -v
```

Twelve tests Passed, zero skips. They cover real CLI/import/Diagnostic execution on frozen P3.4 evidence, native yaw rejection, marker echoes, missing screenshots, failed negative control, wrong hit elevation, missing target attribution, camera readback failures, duplicate records, incomplete contracts, refusal to overwrite, original-session hash preservation and native exit/collection error separation.

**No runtime-ready diagnostic is claimed.** Before any new scope is proposed, finish the planar/source-role decision, build the explicit markers/controls, implement and test the delayed camera helper, close attribution or retain Unknown, independently review the actual packaged fixture, pin current executable/package/helper hashes, recheck C:/D: space and obtain fresh user approval. No staging, launch, source-disposition acceptance or repeated empty-world test is authorized by this work.
