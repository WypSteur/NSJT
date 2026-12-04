# P2.3 — Later canonical road collision runtime proposal

2026-11-08. **Proposed only; no road staging or launch authorized.** First resolve the P2.2S diagnostic effective-binding gate. This document is not a request to run roads now. No road runtime plan/authorization is armed.

## Minimum sequence after separate renewed approval

1. Fresh `C:\Users\WypSteur\BeamNG_P23\roads01` empty-menu bootstrap, one start. Review native exit0, expected `roads01/current`,0.40.5/D3D12, inactive Steam Cloud, empty mods and all integrity checks. Stop on failure.
2. Stage **only** `build/p23_roads/release01/control/japan_p23_roads.zip`, SHA-256 `6e90b4d5e17022ae3f1e68bf792369bccc3de6e426259bd56c7ffcafba2bb980`, without overwrite; one Akina canonical road/marking control session. Review evidence before proceeding.
3. Only after control acceptance, preserve its logs/captures/mod database and move its unchanged generated ZIP into the session archive outside active mods. Stage only `build/p23_roads/release01/pair/japan_p23_roads.zip`, SHA-256 `0072f835053fdb9c92b3eeaf57750b140c352ca81c56e6c5f227b72f735ba12a`, without overwrite; one pair session. Source ZIPs never mounted. Review then stop; no retry.

The later guarded wrapper must pin both package trees and exact old-profile/source/protected snapshots before approval; verify the archived control hash and exactly one active generated package at every transition. It must consume each one-start budget before copying/starting and require manual evidence review between gates. It will use the already reviewed `p22s_native.ps1` pattern, adapted only for these distinct future gates after authorization scope review. No road wrapper is runnable/armed in the current material scope.

## Exact native launch context proposed

Ordinary non-elevated native PowerShell outside Codex, executable `D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe`, Bin64 working directory, hash `43f546374d820e7249d0307cb44767f1253922c3334b4c03f59585ca93a53aea`, version0.40.5.0.302427. Default renderer. The future guarded start invokes precisely this command, with **no extra arguments**:

```powershell
# PROPOSAL ONLY — do not execute before separate reviewed approval/wrapper preparation.
Start-Process -FilePath 'D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe' -WorkingDirectory 'D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64' -ArgumentList @('-userpath','C:\Users\WypSteur\BeamNG_P23\roads01','-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener') -WindowStyle Normal -PassThru
```

Staging is a single `[IO.File]::Copy($reviewedPackage, $reviewedModsDestination, $false)` surrounded by source/staged SHA checks and reviewed bootstrap/isolation guards; do not execute that operation separately to bypass the future wrapper. No original-ZIP copying, extraction, repairs or installation/profile changes.

## Verification scope

Open only `japan_p23_roads`. Check road and marking native imports/rendering/textures, actual canonical material definitions/provenance/mapTo/maps and retained `ASPHALT_OLD`/`CONCRETE` fields. Logs expose declared definitions and consumer targets; these are not actual tire-material measurements. Collect exit/load logs, package hashes, screenshots and user observations.

At the default measured spawn, leave controls untouched briefly to check heading/support, then slow roll, steer and brake on the central patch. There is no floor/terrain beneath either patch; falling/invisible surfaces trigger immediate stop. In the pair, use the recorded second spawn/free-camera vehicle placement only to reach the disconnected diagnostic patch; this temporary test access is not a production transportation architecture. Apply the same low-speed checks on each stage. Do not drive off patch bounds or infer barrier/full-stage behavior from absent assets. No connectors are present.

Separate contact support, steering/braking, absence of discontinuities in the tested central samples, material provenance and ground-model behavior. **GroundType registration is not proof of actual wheel ground-model contact**. If no supported read-only wheel/contact inspection has been verified, record actual ground association Unknown despite successful driving; investigate an installed supported reader before claiming that subcriterion passed. Never infer numerical friction or physics equivalence from static equality or subjective driving alone.

**Pass within scope:** native shapes/materials load, visible surface/markings match reference within observed conditions, vehicle is supported and drives/brakes on each tested sample, no unexplained new relevant diagnostics, and all integrity checks pass. Any unobserved surface/material region, ground association, tire-force equality or terminal remains Unknown. Comparison must distinguish inherited generic shutdown diagnostics from load/contact failures.

## Exit and next milestone

Stop after pair review. Successful small canonical patches support proceeding to a complete Akina importer control; they do not establish full-stage or all-twelve coexistence, forests, terrain, controllers or precision/performance. Preserve complete original stage systems in analysis and document any necessary generated-world substitutions before their own approval. No landscape, artistic layout or connector work is authorized here.
