# P3.5R — Corrected integrated native proposal

2026-11-27. **New exact approval required. Both Forest-reference starts and all earlier integrated approvals are consumed. No new staging or launch has occurred.**

## Exact context and assets

- New isolated profile: `D:\NotSoJapanToge_Runtime\rural_recovered01`, effective path `rural_recovered01/current`. No completed profile is reused.
- New evidence: `D:\NotSoJapanToge_RuntimeEvidence\p35ri_runtime01`.
- BeamNG executable/CWD: `D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe` / its `Bin64` directory.
- Version0.40.6.0.312033, executableSHA `e3d05c05332676aa0b90c869b61002e9ab0aaee020a93611715ae7871a4c929a`.
- Default renderer; Bootstrap must verify D3D12. No `-gfx` or `-windowed` additions.
- Exact flags: `-userpath <new root> -nosteam -notelemetry -nosubmitcrashreport -nocmdlistener`.
- Stage only `D:\NotSoJapanToge_Geodata\p35r\integrated01\not_so_japan_toge.zip`,584,032,285bytes, SHA-256 **`73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d`**.
- Read-only helper: `tools/nsjtP35RIntegrated.lua`, SHA-256 `e1b9b8bfc9f33f827b8355a60f077f05fbc75838bc94d5fe61a484e73683cb80`.
- Source-proof contract: `integrated01/diagnostic_contract.json`, SHA-256 `6defe13efcdd07bbc6451a94530b13fd770c62b10c4ca618b086ac8caf0f1b69`.
- Human-operated ordinary, non-elevated native PowerShell **outside Codex** only. No coordinator game launch.

The standalone package contains complete rigidly placed Akina/Akagi, all69,337Forest placements, the unchanged7.5km rural road/landscape, corrected two finite OptionB mesh planes, eight noncolliding camera markers and the existing remote2×2m ray-only control. No hidden road-support floor, original ZIP, old viaduct or rejected road is active. The production architecture remains one continuously drivable level.

## Conditional two-start scope

1. **Bootstrap:** create the fresh profile and start once at the empty main menu. Quit normally without loading a level. Wait for coordinator review of exit0, exact effective path/version/D3D12, inactive Steam Cloud, empty mods, storage reserves and protected/source/code/old-evidence integrity.
2. **Integrated:** only after that review, copy the pinned ZIP plus read-only helper/contract without overwriting. Start once, choose **Not so Japan Toge - P3.5R Corrected Integrated Rural Test**, original **Akina Parking** spawn. Use the stock **Cherrier Ardente S410Q Frisson (DCT)** via ordinary vehicle selector. Remain stationary until the mandatory precheck passes.

At Akina Parking, GE Lua once:

```lua
extensions.load('nsjtP35RIntegrated'); extensions.nsjtP35RIntegrated.start()
```

Wait for **`P35RI_START_PASSED`**. It confirms only bounded registration/transform/probe checks. If **`P35RI_STOP`** appears, quit normally immediately; no movement to bypass the check, no retry or repair.

If passed, inspect the original road/trees/scenery near the reported Parking defect, then drive continuously **Akina → preserved rural connector → Akagi**. No F7, teleport, vehicle reset/replacement after start, mission switching or shortcuts. Check support at both joints, gentle steering/braking, road twists/discontinuities, Forest/scenery preservation, gaps/voids and first landscape impressions. Stop on an unexplained defect. Capture useful local Ctrl+P images at roads/junctions if practical; no publication.

At the final Akagi parking checkpoint, stop safely on the road. The helper logs ordered progress; finish requires all11checkpoints. Obtain four finite-plane views using these camera-only commands, one at a time:

```lua
extensions.nsjtP35RIntegrated.view('akina_whole')
extensions.nsjtP35RIntegrated.view('akina_edge')
extensions.nsjtP35RIntegrated.view('akagi_whole')
extensions.nsjtP35RIntegrated.view('akagi_edge')
```

After each command, wait for **`P35RI_VIEW_READY`** with that ID, then take **Ctrl+P** before requesting the next. These commands move only the camera, not the vehicle. Broader shell-free appearance may be observed with ordinary map/F8 camera controls; return to the car without moving/resetting it. After all four captured views:

```lua
extensions.nsjtP35RIntegrated.resume()
extensions.nsjtP35RIntegrated.finish()
```

Resume is required exactly once before finish. Quit normally at **`P35RI_CAPTURE_COMPLETE`**, not merely an echoed command. Leave PowerShell open until evidence collection finishes. Capture completion does not itself prove human visual/contact acceptance.

## Allowed effects and stop conditions

Allow only new isolated game-authored settings/caches/logs, the generated world controller/read-only diagnostics, local screenshots,1Hz process-memory sampling and identical-byte global version-INI timestamp bookkeeping. No original/accepted geometry, scale, collision, material or Forest edits. No normal/completed-profile, installation, Steam/security changes, editor, extra mod, third stage, new terrain, route change, automatic phase transition or retry.

The guarded wrapper verifies exact hashes/context, prior Bootstrap review, source/registry/old-evidence retention, fresh watched protected reference and declared C:/D: headroom before staging/start. Native exit is saved before optional memory/diagnostic collection; collection failure remains a failure. Stop after any import, transform, material, contact, rendering or integrity failure and retain evidence.

Both finite surfaces remain open two-triangle diagnostic representations. Native short rays and views assess their footprint/contact behavior, but do not claim wheel/friction equivalence. No attempt to drive or teleport onto the distant flat planes is included. Load duration and sampled working set/private bytes may be reported; FPS/VRAM/exact friction remain Unknown without reliable available measurements. No graphics setting change is included.

## Commands after recorded approval only

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p35ri_native.ps1' -Phase Bootstrap -Approved
```

After coordinator review only:

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p35ri_native.ps1' -Phase Integrated -Approved
```

The plan is preparation-only: authorizationsfalse/budgets0 until the user explicitly approves this exact scope. No runnable command is authorization by itself. Static and measured-Forest results are summarized in `P3_5R_INTEGRATED_RECOVERY_RESULT.md`; corrected integrated native appearance, physical support and crossing await this test.

Preparation is now complete: authorizedfalse Bootstrap preflight Passed; fresh profile absent; reviewed67file protected reference has zero drift from the completed Forest session; C:/D: reserves Passed.79tests and independent actual-package/runtime QA Passed. No new staging or game start occurred.
