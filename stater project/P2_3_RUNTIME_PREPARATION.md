# P2.3 — Canonical roads native runtime preparation

2026-11-08, Europe/Paris. **Preparation record; all three authorized starts are now complete and consumed.** Bootstrap, Control and Pair passed within bounded scope; see `P2_3_RUNTIME_RESULT.md` and per-session results. Human support/rolling/steering/braking is positive on both patches in one mission. Exact tire physics remains unproven; the user clarified the later body damage as an expected excessive-height F7 placement impact. All authorizations false/budgets0; preserve completed roads01. The procedure below is retained history, not permission to repeat or start a full stage.

## Goal and unchanged inputs

Validate native import, textured rendering, canonical material resolution, retained collision settings and basic vehicle contact for the already prepared small Akina/Akagi road/marking chains in **one loaded `japan_p23_roads` level**. This is not full-stage, exact tire-physics, continuous-connector or production-world acceptance. The final architecture remains one self-contained level with all twelve stages and uninterrupted physical road connections; F8/F7 here is diagnostic access to disconnected samples only.

The accepted source-dependent P2.1 Pair used0.40.5/D3D12 and stock `vivace/vehicles/vivace/ardente_S_410Q_DCT.pc`, with user-confirmed support, driving, steering and braking on both patches. P2.2S established renderer-facing canonical carG identity within its own bounded scope. Neither result substitutes for canonical road contact. Existing P2.1, P2.2R and P2.2S logs/profiles/packages remain immutable history.

The completed `build/p23_roads/release01` packages were **revalidated, not regenerated**:

| Variant / package | SHA-256 | Bytes | Runtime scope |
|---|---|---:|---|
|`control/japan_p23_roads.zip`|`6e90b4d5e17022ae3f1e68bf792369bccc3de6e426259bd56c7ffcafba2bb980`|14,790,256|2TSStatic,3materials,13DDS,160triangles|
|`pair/japan_p23_roads.zip`|`0072f835053fdb9c92b3eeaf57750b140c352ca81c56e6c5f227b72f735ba12a`|39,960,312|4TSStatic,7materials,30DDS,1,659triangles|

Independent checks re-read actual source payloads and existing packages:49approved DAE attribute spans, protected byte/numeric geometry, all37pair DDS occurrences, complete material fields/groundTypes, original collision/render flags, accepted P2.1 transforms and append-only registry identities pass. All89output files match existing release02. No converter change, re-export, new material overlay or package rebuild was needed. There is no terrain, GroundPlane, support floor or substitute collision TSStatic. Original stage ZIPs are not runtime dependencies. Red/blue carG overrides are absent; these are source-equivalent road materials.

## Exact native context

- Profile root: **`C:\Users\WypSteur\BeamNG_P23\roads01`**, fresh; expected effective userpath `roads01\current`.
- Executable: `D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe`, version0.40.5.0.302427, SHA-256 `43f546374d820e7249d0307cb44767f1253922c3334b4c03f59585ca93a53aea`.
- Working directory: that executable's `Bin64` directory.
- Exact arguments: `-userpath C:\Users\WypSteur\BeamNG_P23\roads01 -nosteam -notelemetry -nosubmitcrashreport -nocmdlistener`.
- Renderer: unchanged default selection, verify D3D12 from each log. No `-gfx`, `-windowed`, vehicle or level launch arguments.
- Execution: human-operated ordinary **non-elevated Windows PowerShell outside Codex**, one start per reviewed phase. No automatic transition or retry.
- Plan: `reports/p23_runtime01/plan.local.json`; sessions `session_bootstrap01`, `session_control01`, `session_pair01`. The plan currently has all authorizations false and each budget1.

`tools/p23_runtime.py` prepares/preflights/collects without launching or staging. `tools/p23_native.ps1` owns conditional native mutations only after recorded explicit approval. The wrapper refuses elevation/running BeamNG, reuses no profile/session, consumes the attempt before staging/start, pins exact paths/args/trees, preserves earlier logs/database and performs independent collection steps even after failure.

## Stock vehicle and evidence

Use the accepted P2.1 stock **Cherrier — Ardente S410Q Frisson (DCT)**, internal model `vivace`, configuration **`vehicles/vivace/ardente_S_410Q_DCT.pc`**. Select it through the ordinary Vehicles menu/Ctrl+E, replacing the current vehicle; do not spawn an extra vehicle, edit parts/tuning/tires/assists or save a new default. Capture the configuration card if practical. The isolated initial default may be pickup; do not record that as the accepted comparison vehicle.

Installed `content/vehicles/vivace.zip` is pinned separately (1,165,326,276bytes; SHA-256 `6495efae3597925b0141caf050b329e646b889981f18255918148eac1e6c3498`), and the6950byte PC member hash is `a3ab0caa01acd64c1b6396eb43b659230a901a846a25af666441ffebdef176e6`. Preflight rechecks both. Ordinary native vehicle-spawn logs, as demonstrated in accepted P2.1, provide actual model/configuration evidence. Human selection alone is not silently promoted to a verified log record. Missing/different actual configuration blocks Pair until reviewed, without a blind repeat start.

## Phase A — Bootstrap

After approval is recorded, the coordinator arms Bootstrap only. Native wrapper creates the fresh root and runs one empty menu session. Human reaches menu and quits; no level/vehicle experiment or package staging. Review exit0,0.40.5/D3D12, exact `roads01/current`, inactive Steam/cloud/listener, empty mod database/no loose level, clean collection and source/protected/history/toolchain integrity. Any failure stops the sequence.

## Phase B — Control

Only after actual Bootstrap review is recorded, arm Control. Preserve the bootstrap runtime files and mod database, record screenshot baseline, and copy only the pinned Control ZIP without overwrite into `current/mods/japan_p23_roads.zip`; verify both hashes. Open **NSJT P2.3 canonical roads control** from Freeroam and select the stock configuration above.

At the central Akina spawn, leave controls untouched≥5seconds after settling, capture visible stationary support/road/markings with Ctrl+P, then gently roll, steer and brake while staying on the central sample. Take a few useful views; no exhaustive driving or off-edge testing. Report support, rolling, steering and braking individually plus visible defects. If a vehicle falls or the surface is invisible/missing, stop and quit without corrective resets, repairs or reloads. Road collision must come from original road shapes, never a floor. Quit normally and stop for review.

Review actual load/end/exit, no NoMesh/import failure, both canonical DAE consumers, three material definition names/mapTo/provenance/texture availability, source road collisionType `Visible Mesh Final` and Akina marking collisionType `None`. Preserve actual material groundType readings and all errors/warnings. Human support/driving evidence and actual stock-config evidence are mandatory; two registered materials or screenshots of an untested stationary prop alone are insufficient.

## Phase C — Pair

Only after Control has reviewed exit/isolation/integrity, supported stock config and four human contact checks, arm Pair. The wrapper preserves Control logs/database and screenshot hashes. It verifies exact absolute endpoints and the active Control hash, moves **only its unchanged generated ZIP** without overwrite into `session_pair01/archived_control/japan_p23_roads.zip` outside active mods, verifies that archive hash, then stages the pinned Pair ZIP at the now vacant original destination without overwrite. Exactly one generated variant is active. The mod database is preserved and left for the game to update; no manual database/setting edits occur.

Open **NSJT P2.3 canonical roads pair** once. Use the same stock configuration. Inspect both chains in one view where practical. Independently check Akina stationary support/rolling/steering/braking, then the Akagi sample in that same mission. **F8/F7 is part of the requested explicit scope solely for Akagi diagnostic placement.** No map change or second mission load is allowed.

Measured source-derived central supports/spawns, identical to P2.1:

| Patch | Surface support xyz metres | Spawn xyz metres | Access/orientation |
|---|---|---|---|
|Akina|`[0,0,30]`|`[0,0,31.5]`|Default spawn; original calibrated heading retained|
|Akagi|`[63.61504666666663,0,30]`|`[63.61504666666663,0,31.5]`|Longer narrow patch at positive x; forwardXY≈`[-0.048686,0.998814]`|

Stop the vehicle, use F8 to move the camera above the central visible Akagi roadway at about one vehicle clearance and face along it; press F7 once, settle and capture support. This uses the installed/default F7/F8 behavior and accepted P2.1 access procedure. Human positioning is approximate; rectangular mesh bounds do not guarantee a surface at every point. Do not repeatedly drop/reset a vehicle to conceal failure, use high drops or drive over the edge. A damaged/incorrectly positioned sample cannot establish clean physical equivalence. Stop and preserve the evidence on unexplained failure.

Review all four consumers, seven actual canonical materials,37nonempty texture uses/30DDS, both road collisionTypes and Akagi marking `Visible Mesh Final`. Ask for separate human support/rolling/steering/braking results for both patches. Pair captures are a hash delta from earlier screenshots, so Control captures are not attributed to Pair. Verify archived Control and active Pair hashes, final exit and protected/source/history checks. Then stop; no automatic full-stage start.

## Ground models and limits

Preserve material `ASPHALT_OLD`, `CONCRETE` and omitted decorative groundType exactly. Installed groundmodel evidence confirms ASPHALT_OLD exists and CONCRETE resolves through the base ASPHALT alias. Both may produce the same ASPHALT wheel-contact category, so category IDs do not prove a named friction model. Existing fixture Lua already reads actual Material groundType; it does not measure wheel forces or the named model acting on a tire.

No console/editor path is required in this scope. Optional source-supported contact queries are documented, unexecuted, in `reports/p23_contact/OPTIONAL_READONLY_QUERIES.md`; they are **not included in this approval**. Human stationary support plus ordinary driving/braking and absence of substitute geometry establishes basic contact, not measured friction/braking distance/tire-force or exhaustive original-equivalence. Exact tire-ground selection remains Unknown unless independent supported evidence actually establishes it. Do not infer a missing CONCRETE model merely from absent uppercase top-level keys.

The native `isRenderEnabled()` getter was false despite visible props in P2.2S. Retain original scene flags; use actual rendered screenshots for appearance, not that unvalidated boolean as a visibility gate. Do not modify carG source-native LOD/alpha/shader settings during roads testing. Generic selector/late D3D12 shutdown signatures must be retained and compared by timing/class, never automatically attributed to canonical roads.

## Per-sample record, before runtime

| Session / sample | Native mesh/material/collision records | Stationary support | Roll/steer/brake | Exact tire model / numerical equivalence |
|---|---|---|---|---|
|Control / Akina center|Verified runtime import/definitions/collision fields; textured road/marking views|Human-observed Passed|Human-observed Passed for all three|Unknown|
|Pair / Akina center|Verified runtime import/definitions/collision fields; textured road/marking views|Human-observed Passed|Human-observed Passed for all three|Unknown|
|Pair / Akagi center|Verified runtime import/definitions/collision fields; textured road/marking views|Human-observed Passed|Human-observed Passed for all three|Unknown|

The filled sample fields come from actual native evidence and explicit human observations, not unit tests or inferred steering/braking. Full road extents, all material regions, barriers, forests, terrain, controllers, performance and full-stage compatibility remain outside the sample acceptance. Any unobserved field stays Unknown. See Pair result for the human-reported expected F7 placement damage and remaining undamaged-comparison limit.

## Revalidation, preservation and exit

Preparation pins13immutable source archive hashes/metadata,2441retained historical files including the completed P2.2S profile,21installed engine records,173tool/config/test/build/baseline files,35protected normal/install configuration records and the stock vehicle archive/member. Protected scope is the recorded normal root logs/JSON/settings, version INI, startup files and registry observation, not a whole-OS audit. Only the previously allowed identical-byte global version-INI timestamp bookkeeping is permitted outside the new isolated profile/local evidence.

Independent asset/guard QA: `reports/p23_qa/REVIEW.md`, `assets_verification.json` and final native checks. Targeted guard tests cover review requirements, vehicle evidence, original-ZIP rejection, frozen provenance, safe variant archival and screenshot attribution. Exact test/preflight outcomes are in `P2_3_VERIFICATION.md`.

```powershell
python reports/p23_qa/verify_assets.py
python -m unittest discover -s tests -p test_p23_runtime.py -v
python tools/p23_runtime.py preflight reports/p23_runtime01/plan.local.json Bootstrap
& tools/p23_native.ps1 -Phase Bootstrap -ValidateOnly
```

These are read-only with respect to runtime/source profiles; QA writes only new local reports. The Python verifier may reconstruct expected bytes in memory for comparison, never overwrite completed packages. No renewed game start or staging follows from these commands.

After successful Pair acceptance, recommend the smallest **complete Akina importer control** using existing `P2_2_STAGE_ASSEMBLY_DESIGN.md` inventories/transforms/forest/dependency evidence, with complete collision chains, original forest items, explicit terrain/environment owner, one centralized controller and preserved AI/gameplay references. Unsupported resources become explicit blockers, not silent omissions. Complete-stage native testing requires its own reviewed scope. No full-stage conversion, connector, landscape generation or artistic placement decision occurs in this P2.3 preparation.
