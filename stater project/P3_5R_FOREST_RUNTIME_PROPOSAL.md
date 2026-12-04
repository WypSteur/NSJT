# P3.5R — Exact Forest orientation witness proposal

2026-11-27. **Proposal only. No staging or launch authorized.** Both earlier P35I starts remain consumed; their failed package/profile/session are not reused.

## Why this test comes before another full-world drive

Scene native column serialization is established. Forest JSON ordering is not: available native getter calls and format documentation do not settle it. P3.5R §13 explicitly requires a narrow native observation rather than guessing if this prerequisite remains unresolved.

This fixture uses six actual asymmetric source instances, including tilted bases and differing scales. Each has an unchanged-number source reference and two clearly labelled candidate copies. A total of 18 items in one Forest distinguishes native row/column order, composition order and scale embedding without visual symmetry assumptions. No driving or camera placement is needed.

## Pinned assets and context

- Package: `D:\NotSoJapanToge_Geodata\p35r\forest05\nsjt_p35r_forest.zip`.
- SHA-256: **`8a175a97c226eedc30cd1a301ddac22334ab83556458c2fab51c2f15a2ec6e9c`**.
- Size: 6,961,968 bytes. Packaged read-only logger and contract; no separate loose helper staging.
- Fresh profile: `D:\NotSoJapanToge_Runtime\forest_rotation01`; effective userpath must be its `current` subfolder.
- Fresh planned evidence: `D:\NotSoJapanToge_RuntimeEvidence\p35r_forest02`.
- Executable: `D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe`, version **0.40.6.0.312033**.
- Executable SHA-256: `e3d05c05332676aa0b90c869b61002e9ab0aaee020a93611715ae7871a4c929a`.
- Working directory: the executable's `Bin64` folder. Default renderer; reviewed Bootstrap must establish D3D12.
- Unchanged arguments: `-userpath <fresh root> -nosteam -notelemetry -nosubmitcrashreport -nocmdlistener`.
- Human-operated, non-elevated native Windows PowerShell **outside Codex**. No coordinator game launch.

The fixture contains only bounded canonical dependencies, accepted world illumination, one Forest, and a clearly labelled project-owned 12×12 m stationary vehicle pad. No original road, TerrainBlock, complete stage, original ZIP or CK controller is active. The pad cannot establish or mask road contact: there is no driving acceptance test. Original reference positions/rotations/scales/ctxid remain exact except canonical type aliases. A +100 m X shift separates the labelled row-hypothesis copy only; it is not an original-stage placement change.

## Two conditional starts, review between them

1. **Bootstrap:** after exact authorization, create the fresh profile and make one empty-menu start. Quit normally without loading a level. Preserve native identity/CWD/argv, exit, logs, capacity and protected snapshots. Coordinator must verify exit0, effective `forest_rotation01/current`, exact version/D3D12, inactive Steam Cloud, empty mods and integrity before Witness is eligible.
2. **Witness:** only after that review, copy only the pinned generated ZIP, without overwriting. Hash-check staged bytes and confirm the active mod set. Make one start; select **NSJT P3.5R Forest Rotation Witness — NOT DRIVABLE** in Freeroam. Leave the default vehicle stationary on the diagnostic pad. Execute the single GE Lua command below. Quit normally at the capture-complete marker or STOP. Leave PowerShell open for collection.

No automatic transition, retry, profile reuse, F7, teleport, editor, material mutation, camera relocation, mission switching or driving. Missing/invisible items need no manual repair. Any isolation, import, dependency, capture or integrity failure stops the scope.

```lua
extensions.load('nsjtP35rForest'); extensions.nsjtP35rForest.capture()
```

Wait for **`P35R_FOREST_CAPTURE_COMPLETE`**, not merely the echoed command. This means evidence was collected, not that it Passed. On **`P35R_FOREST_STOP`**, quit normally without repeating the command. No screenshot is required to prove the numeric basis contract.

Guarded wrapper commands, **usable only after recorded exact approval**:

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p35r_native.ps1' -Phase Bootstrap -Approved
```

After coordinator review only:

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p35r_native.ps1' -Phase Witness -Approved
```

The wrapper refuses consumed starts, elevated execution, an existing BeamNG process, unapproved budgets, modified inputs, insufficient declared C:/D: reserves, unreviewed Bootstrap and unexpected mods/loose overrides. It records native exit before diagnostic collection; collector failure is preserved and propagated separately.

## Acceptance and allowed file effects

All six native source bases must consistently select one ordering. The corresponding candidate must match independently calculated `R @ native_reference_basis`; the competing candidate must fail. Positions, data-block/type identity, shape paths and scale must agree. STOP, unknown IDs, ambiguous lookup, nonfinite data, wrong completion mission, extra/incomplete capture or mixed conventions mean **Unknown**, not Passed.

Allow only the new isolated profile's ordinary game-authored data, the generated read-only fixture/logger, local evidence, and identical-byte global version-INI timestamp bookkeeping. Preserve all original ZIPs, canonical accepted resources, completed profiles, old helpers/packages/evidence, normal profile, installation and Steam/security settings. Current protected-state reference must be captured/reviewed with the game closed; retain historical drift without restoration or attribution.

## Preparation history and next gate

An initial **read-only preparation** at `p35r_forest01` stopped because a normal-profile BeamNG session was open. Only discovery evidence was written; no profile, staging, native start or approval was consumed. The user subsequently confirmed closure. That discovery is retained; a fresh `p35r_forest02` plan is used instead of overwriting it.

After reviewed witness success, complete the Forest converter, bind the new integrated precheck to the measured contract, stream one fresh full-world ZIP from retained resources, and request a **separate** integrated traversal scope. This proposal does not authorize that future build's staging or driving. Full native corrected world/plane/contact acceptance remains open.

Fresh02 preparation and read-only Bootstrap preflight have now Passed with both authorizations false and budgets0. The profile is absent. The reviewed current protected reference contains67files; historical13changed+1added/zero-removed drift is retained without attribution/restoration. Exact tests, capacity and integrity results are in `P3_5R_VERIFICATION.md` and `p35r/verification01/result.json`.
