# P2.3 — Exact three-phase canonical roads runtime proposal

2026-11-08. **Prepared for renewed explicit approval; no road staging or launch authorized yet.** P2.2S passed its bounded renderer-facing diagnostic. The existing road packages were revalidated without rebuilding. Detailed method/evidence/acceptance: `P2_3_RUNTIME_PREPARATION.md`; verification and independent QA: `P2_3_VERIFICATION.md`. The earlier proposal is preserved in `reports/p23_preparation/docs_before`.

## Approval requested

Approve **up to three conditional human-operated starts** from ordinary non-elevated native Windows PowerShell outside Codex: Bootstrap, then Control only after reviewed bootstrap evidence, then Pair only after reviewed Control and human contact/configuration acceptance. Use only the fresh root and exact native context below. The coordinator records each gate separately; no automatic progression.

Permit the fresh `roads01` isolated game data/caches/settings/logs, generated read-only fixture diagnostics, ordinary stock-vehicle selector replacement, Ctrl+P captures, and **F8/F7 solely for diagnostic placement on the disconnected Akagi patch during Pair**. Preserve and hash-archive the generated Control ZIP outside active mods before the Pair copy. Allow only identical-byte global version-INI timestamp bookkeeping outside that isolated profile/local evidence. No original-ZIP staging, additional mods, console/editor commands, F11/Material Editor, source or geometry edits, completed/normal-profile/install/Steam/security/permission changes, full-stage tests, connectors or terrain. Stop on failure; no retry or extra level load.

## Minimum sequence after separate renewed approval

1. Fresh `C:\Users\WypSteur\BeamNG_P23\roads01` empty-menu bootstrap, one start. Review native exit0, expected `roads01/current`,0.40.5/D3D12, inactive Steam Cloud, empty mods and all integrity checks. Stop on failure.
2. Stage **only** `build/p23_roads/release01/control/japan_p23_roads.zip`, SHA-256 `6e90b4d5e17022ae3f1e68bf792369bccc3de6e426259bd56c7ffcafba2bb980`, without overwrite; one Akina canonical road/marking control session. Review evidence before proceeding.
3. Only after control acceptance, preserve its logs/captures/mod database and move its unchanged generated ZIP into the session archive outside active mods. Stage only `build/p23_roads/release01/pair/japan_p23_roads.zip`, SHA-256 `0072f835053fdb9c92b3eeaf57750b140c352ca81c56e6c5f227b72f735ba12a`, without overwrite; one pair session. Source ZIPs never mounted. Review then stop; no retry.

The prepared guarded wrapper pins both package trees and prior-profile/source/protected snapshots, verifies archived Control and exactly one active variant, consumes each one-start budget before staging/start, and requires explicit recorded evidence review between gates. It preserves each prior log/mod database and records a screenshot baseline to keep Pair captures distinct from Control. Files: `tools/p23_runtime.py`, `tools/p23_native.ps1`, `tests/test_p23_runtime.py`. Plan: `reports/p23_runtime01/plan.local.json`, all3authorization flags false/budgets1. Fresh profile and three session directories are absent. Preparation pins2441historical files,173tool/config/test/build/baseline files,21engine records,13source archives and35protected configuration files, plus the stock vehicle archive/member.

## Native commands, only after authorization and gate review

Each command is performed by the human outside Codex. Run only the gate specifically armed by the coordinator, once; later commands are blocked until actual evidence is reviewed.

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p23_native.ps1' -Phase Bootstrap -Approved
```

Main menu only; quit and stop for review. After that review:

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p23_native.ps1' -Phase Control -Approved
```

Open **NSJT P2.3 canonical roads control**, select the stock configuration below, test/capture, quit and report the four contact checks. After reviewed Control acceptance:

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p23_native.ps1' -Phase Pair -Approved
```

Open **NSJT P2.3 canonical roads pair** once; independently test both patches, then quit and stop. Neither `-Approved` nor this document replaces renewed explicit user approval/recorded review. No command is currently armed.

## Exact native launch context proposed

Ordinary non-elevated native PowerShell outside Codex, executable `D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe`, Bin64 working directory, hash `43f546374d820e7249d0307cb44767f1253922c3334b4c03f59585ca93a53aea`, version0.40.5.0.302427. Default renderer, verified D3D12 from logs. The prepared wrapper invokes precisely this context with **no extra arguments**. The following is explanatory internal launch code, not a separate command to bypass the wrapper:

```powershell
# PROPOSAL ONLY — do not execute before separate reviewed approval/wrapper preparation.
Start-Process -FilePath 'D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe' -WorkingDirectory 'D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64' -ArgumentList @('-userpath','C:\Users\WypSteur\BeamNG_P23\roads01','-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener') -WindowStyle Normal -PassThru
```

Staging uses `[IO.File]::Copy($reviewedPackage, $reviewedModsDestination, $false)` surrounded by source/staged SHA checks and reviewed bootstrap/isolation guards. Pair first verifies exact absolute paths, moves only the old generated Control ZIP to `session_pair01/archived_control/japan_p23_roads.zip` without overwrite, and verifies that hash. Do not execute these operations separately to bypass the wrapper. No original-ZIP copying, extraction, repairs or installation/profile changes.

## Verification scope

Open only `japan_p23_roads`. Check road and marking native imports/rendering/textures, actual canonical material definitions/provenance/mapTo/maps and retained `ASPHALT_OLD`/`CONCRETE` fields. Logs expose declared definitions and consumer targets; these are not actual tire-material measurements. Collect exit/load logs, package hashes, screenshots and user observations.

Use the exact stock P2.1 baseline configuration: **Cherrier Ardente S410Q Frisson (DCT)**, internal model `vivace`, PC `vehicles/vivace/ardente_S_410Q_DCT.pc`, via the ordinary Vehicles selector/Ctrl+E, replacing the current vehicle. No part/tuning/tire/assist changes or saved defaults. Installed archive/member hashes are pinned in `stock_vehicle.local.json`; actual native spawn log/configuration evidence and a configuration-card capture corroborate selection. A fresh profile's default pickup is not silently treated as this Vivace. Missing/different actual config evidence blocks Pair pending review.

At the default measured spawn, leave controls untouched briefly to check heading/support, then slow roll, steer and brake on the central patch. There is no floor/terrain beneath either patch; falling/invisible surfaces trigger immediate stop. In the pair, use the recorded second spawn/free-camera vehicle placement only to reach the disconnected diagnostic patch; this temporary test access is not a production transportation architecture. Apply the same low-speed checks on each stage. Do not drive off patch bounds or infer barrier/full-stage behavior from absent assets. No connectors are present.

Akina support is`[0,0,30]`; Akagi center support is`[63.61504666666663,0,30]`, clearance spawn z31.5. After stopping on Akina, F8/F7 may place the same pristine stock vehicle once above the central visible Akagi road, facing approximately+Y, and settle. Human placement is approximate, not a verified coordinate-setting API. Capture stationary support before movement. No repeated drops/resets to conceal a failure; no teleportation/mission-transition system is proposed for production.

Separate contact support, steering/braking, absence of discontinuities in the tested central samples, material provenance and ground-model behavior. **GroundType registration is not proof of actual wheel ground-model contact**. Installed evidence confirms CONCRETE is an ASPHALT alias; wheel category IDs alone cannot distinguish it from ASPHALT_OLD. Record actual named tire-ground selection Unknown absent stronger evidence. Optional console queries are documented separately but not part of this scope. Never infer numerical friction or physics equivalence from static equality or subjective driving alone.

**Pass within scope:** native shapes/materials load, visible surface/markings match reference within observed conditions, vehicle is supported and drives/brakes on each tested sample, no unexplained new relevant diagnostics, and all integrity checks pass. Any unobserved surface/material region, ground association, tire-force equality or terminal remains Unknown. Comparison must distinguish inherited generic shutdown diagnostics from load/contact failures.

## Exit and next milestone

Stop after pair review. Successful small canonical patches support proceeding to a complete Akina importer control; they do not establish full-stage or all-twelve coexistence, forests, terrain, controllers or precision/performance. Preserve complete original stage systems in analysis and document any necessary generated-world substitutions before their own approval. No landscape, artistic layout or connector work is authorized here.

## Authorization update

The user explicitly approved **Bootstrap + conditional Control and Pair**. Approval and original plan are retained separately under `reports/p23_runtime01`; read-only preflight and protected-state comparison passed. Only Bootstrap is armed. Control and Pair remain disabled until their preceding actual evidence reviews pass. No profile has been created and no package staged or game launched by the coordinator. The preparation/approval-request text above is retained as history; this update records the latest gate state.

**Bootstrap completed/reviewed:**23:26:32–23:27:26 CET, exit0, correct0.40.5/D3D12/roads01/current, empty mods and all integrity checks passed. Coordinator21checks and independent18checks passed. See `P2_3_BOOTSTRAP_RESULT.md`. Bootstrap is consumed; **Control is now armed**, with its read-only preflight passed; Pair remains disabled. No generated road package has yet been staged or launched.

**Control completed/reviewed:**23:31:00–23:32:54 CET, exit0. Both canonical Akina meshes, three definitions,13texture references and original collision fields passed native review; five PNGs show textured asphalt/markings. The user explicitly confirmed support/rolling/steering/braking with the specified stock car; native logs confirm the exact PC. Source/protected/history checks,32mechanical checks and independent QA pass. See `P2_3_CONTROL_RESULT.md`. Bootstrap/Control are consumed; **Pair is now the only armed gate**, budget1, with actual preflight passed. Control remains active until the human wrapper archives it and stages Pair. No Pair start or staging has occurred.

**Pair completed; authorization closed:**23:39:18–23:43:08 CET, exit0. Four consumers/seven definitions/37texture uses and both rendered chains are present in one mission; human confirms all four checks on both patches with the recorded stock PC. Source/protected/history checks,39mechanical checks and independent QA pass within bounded scope. See `P2_3_PAIR_RESULT.md` and `P2_3_RUNTIME_RESULT.md` for caveats, including cached database size, human-reported expected F7 placement damage and unknown exact tire physics. **All three authorizations are false; all budgets0.** Earlier command blocks are retained history, never permission to repeat. Preserve completed roads01; no further staging or launch is authorized.
