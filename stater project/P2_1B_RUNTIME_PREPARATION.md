# P2.1B first runtime gate — preparation only

2026-11-07. **Both approved starts have completed and are consumed/disabled.** The user approved “Approve bootstrap + conditional order_ab”; approval is retained in `reports/p21b_runtime01/approval.local.json`. Bootstrap passed22checks; Characterize exited0 with32evidence checks and an observed **hybrid shared material**, not isolated originals. See `P2_1B_CHARACTERIZATION_RESULT.md` for the raw evidence, six captures,6shutdown allocator errors/8warnings and unknowns. No more staging/launch is authorized. Completed P2.1 Bootstrap/Control/Pair sessions remain preserved and were not repeated. The commands/checkpoints below are history; **do not rerun either phase**.

## Observed / verified — fresh Bootstrap passed

The user-operated session ran **2026-11-07 22:22:00–22:22:33 CET**, PID **19968**, exit **0**. Frozen log SHA-256 **`7e37b2f20774ca5bec3209684c14787da81280a18f8995833711174cf4ec952c`**, 57,195 bytes, matches its current-profile source. Actual version/build is **0.40.5.0 /302427**, default D3D12, effective **`C:\Users\WypSteur\BeamNG_P21B\conflict01\current\`**. Steam/cloud/listener are inactive, no level loaded and mods contain only empty `db.json`. The user reports “closed.”

**22 closure/evidence checks passed**, recorded in `reports/p21b_bootstrap_review/verification.local.json`; independent read-only QA corroborates them. All13 original archive pins,308 completed-evidence/profile fingerprints,11 toolchain pins and17 installed fingerprints match. All35 protected file contents/sizes and registry observations match; only the permitted identical-byte global INI timestamp changed. No BeamNG process remains. Log has **0 E /2 W**, one UI-router signature mismatch and one swapchain-extent warning; neither comes from a map, since no map loaded. Material rendering/binding remains untested.

The Bootstrap review gate is recorded and its budget is zero. Read-only **Characterize preflight passed** under the existing conditional approval before that phase occurred. Characterize is now also consumed; do not rerun either phase, activate reverse-order/skin, or stage any full-stage candidate.

## Verified preparation

`P2_1B_MATERIAL_CONFLICT.md` documents exact source chains, the Akina-only opacity field, supported-but-unverified skin candidate and per-instance evidence limits. `P2_2_STAGE_ASSEMBLY_DESIGN.md` documents complete full-stage metadata candidates and packaging blockers. The final architecture is one level containing all 12 original stages, with uninterrupted physically connected roads; temporary fixtures do not provide a regional travel system.

**108 tests passed** in 53.415 seconds using `python -m unittest discover -s tests -v`. Output is retained in `reports/p21b_preparation/full_tests.txt`. This includes 16 source/material tests, eight complete-stage preparation tests and seven new native guard tests. The remaining 77 tests cover prior tools. Static tests do not establish skin isolation or full-stage runtime compatibility.

Independent QA passed: `reports/p21b_p22_qa/final_review.md`. Its 18 source-to-prepared-data comparisons cover all 2,448 scene records and 69,337 forest placements; final candidate ledgers contain 38 files plus the ledger. No source records or forest items were dropped. Source TerrainBlocks, controllers and original global managers remain explicitly represented. Full-stage outputs are **not stageable**, with no ZIP or loader hierarchy. They require material isolation, controller/global/forest/terrain ownership, reserved names and background-bounds treatment before a truthful complete-stage session can be prepared.

The first material package is `build/p21b/release02/japan_p21b_material_order_ab.zip`, SHA-256 **`19182d1e201a367f441914c27b5ba58cbf8336aa2ac3251e5e1c6b561301105d`**. It contains 11 generated level files, not source DAE/texture/terrain binaries. Runtime plan: `reports/p21b_runtime01/plan.local.json`; **308 completed-evidence/profile fingerprints**, 11 code/config fingerprints, 17 prior installed fingerprints, selected installed template/support provenance and all 13 source archive pins are checked. Source pilot hashes remain those in the accepted Pair report.

## Approved exact scope — one phase at a time

Allow at most **two conditional, human-operated native starts**, with coordinator evidence review between them:

1. Create **`C:\Users\WypSteur\BeamNG_P21B\conflict01`** and perform one empty menu bootstrap. Quit normally. Verify exit0, effective **`conflict01\current`**, default D3D12, empty mods, inactive Steam/cloud/listener and protected/source integrity. This validates the fresh separate profile before any asset staging.
2. Only after that review passes, copy the two hash-verified original Akina/Akagi ZIPs and the pinned **order_ab only** fixture into its `current\mods`, without overwrite. Select **P2.1B material - order_ab**. Use F8/free camera to inspect the original-flag props and the clearly labelled visibility diagnostics; capture a few Ctrl+P screenshots, then quit normally. Collect local logs and captures and stop.

The generated fixture preserves both original DAE/texture dependencies, source rotations/material slots and noncolliding prop settings. Two additional clearly named diagnostic copies set `isRenderEnabled:true` solely in generated scene metadata. One installed-convention **diagnostic GroundPlane** stabilizes the entry vehicle; it supplies no evidence about source-road collision. Template lighting is an explicit technical fixture choice. Generated Lua only reads shape/material/target/provenance fields and logs observations. Any unsupported target-inspection method is recorded explicitly.

This first gate characterizes duplicate identity and effective opacity/provenance. **One shared winning material is a possible useful result, not successful isolation.** Correct material names or a present skin string alone cannot prove per-instance skin binding. The prepared reverse-order and skin packages require later review and separate authorization; neither is staged or launched in this scope.

Executable: **`D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe`**, version **0.40.5.0.302427**, SHA-256 **`43f546374d820e7249d0307cb44767f1253922c3334b4c03f59585ca93a53aea`**. Working directory: **`D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64`**. Exact unchanged native arguments:

```text
-userpath C:\Users\WypSteur\BeamNG_P21B\conflict01 -nosteam -notelemetry -nosubmitcrashreport -nocmdlistener
```

No renderer/display/level/console argument was added. The approved sessions used ordinary non-elevated **Windows PowerShell outside Codex**. **Both commands below are retained history and must not be rerun.** Their one-time starts are consumed:

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p21b_native_material.ps1' -Phase Bootstrap -Approved
# Quit and STOP for coordinator review. Do not load a map.

& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p21b_native_material.ps1' -Phase Characterize -Approved
# Only after reviewed bootstrap acceptance. Inspect order_ab, quit and STOP.
```

Approval allows only these new isolated profile data, immutable source dependency copies, generated fixture, local game settings/caches/logs/captures and identical-byte global version-INI timestamp bookkeeping. No normal/completed-profile, installation, Steam-option, registry, security, permission, source-content, reverse-order, skin, full-stage, connector or terrain-generation changes. No automatic transition or retry. A unique session marker consumes an attempt even if staging or startup fails. Failure stops the procedure and preserves partial evidence; it does not authorize repair or a replacement attempt.

## Reproducible read-only checks

These were preparation checks before the sessions existed. Both runtime preflight commands now intentionally refuse reuse of completed sessions. Use the read-only frozen-evidence verifier in `P2_1B_CHARACTERIZATION_RESULT.md` for current review; do not launch or re-create a session to reproduce preparation.

```powershell
python tools/p21b_material.py verify build/p21b/release02
python tools/p21b_runtime.py preflight reports/p21b_runtime01/plan.local.json Bootstrap
.\tools\p21b_native_material.ps1 -Phase Bootstrap -ValidateOnly
git diff --check
```

Read-only native validation passed before the sessions; Windows PowerShell parsing passed and an unapproved invocation was refused before mutation. The Characterize gate was blocked until real bootstrap evidence and coordinator review, then passed before its single session. It now refuses session reuse. Existing code/profile/evidence fingerprints continue to match; later drift requires investigation, not silent re-pinning. No artistic decision is needed for this diagnostic.
