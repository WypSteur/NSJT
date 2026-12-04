# P3.5 integrated native procedure

2026-11-26. **Prepared implementation only. The user's Option B adoption authorizes static preparation, not staging or starting BeamNG.** The exact final package/helper/contract pins and approval question belong to the integrated runtime proposal and its frozen plan. This document does not authorize either start.

## One combined session after an empty bootstrap

The new runtime profile is `D:\NotSoJapanToge_Runtime\rural_integrated01`; evidence is `D:\NotSoJapanToge_RuntimeEvidence\p35i_runtime01`. The profile must not exist before the approved Bootstrap. Completed profiles are neither reused nor edited. There are exactly two independently guarded starts, no automatic transition:

1. **Bootstrap:** empty main menu, then normal exit. Coordinator reviews exit0, actual `rural_integrated01/current` userpath, build312033, D3D12, inactive Steam Cloud, empty mod directory/database and protected-file integrity.
2. **Integrated:** only after that reviewed evidence, stage one pinned `not_so_japan_toge.zip`, the read-only diagnostic extension and its JSON contract. Load the existing `not_so_japan_toge` mission, inspect and drive the preserved Akina → selected7.5km rural road → preserved Akagi route continuously. Four bounded camera views inspect the two experimental terrain meshes after the crossing; they never move the car.

Use ordinary **non-elevated native Windows PowerShell outside Codex**. The executable is the reviewed `D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe`, version0.40.6.0.312033, SHA-256 `e3d05c05332676aa0b90c869b61002e9ab0aaee020a93611715ae7871a4c929a`, working directory its `Bin64` parent. Arguments remain:

```text
-userpath D:\NotSoJapanToge_Runtime\rural_integrated01 -nosteam -notelemetry -nosubmitcrashreport -nocmdlistener
```

No renderer override, editor, F7, vehicle teleport, original ZIP, source mutation, normal-profile/install/Steam/security change or additional mission is allowed. The exception for identical-byte global version-INI timestamp bookkeeping is explicit; content changes remain failures.

## Preparation and launch commands

Preparation runs read-only discovery and creates evidence metadata only, after the final package, helper, contract and independent exact-code review are ready:

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p35i_runtime.py' prepare
```

The script refuses an existing preparation or target profile. It hashes the actual package members,13immutable originals and accepted P3.1S package/registry, current code and frozen P3.4 native evidence. It records a fresh protected-state baseline and compares historical drift without restoration or attribution. It does not pretend the4,415dematerialized historical retention paths still exist, modify old retention records, or reconstruct old trees. Current C:/D: reserve checks use the retained engineering policy, not an invented official minimum.

**After separate exact user approval has been recorded against the immutable scope**, the human executes only the currently released phase:

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p35i_native.ps1' -Phase Bootstrap -Approved
```

Quit normally from the empty menu and wait for coordinator review. Only after reviewed bootstrap success:

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p35i_native.ps1' -Phase Integrated -Approved
```

`-Approved` alone cannot grant permission: the plan must carry the matching approval-record hash and exactly one remaining start budget for that phase. Session creation consumes the budget before any staging/start; any failure stops the scope. Read-only `-ValidateOnly` does not create the profile, stage or start anything. Do not repeat an attempted phase.

## Human integrated session

Select the experimental rural world and the original Akina Parking spawn; use stock **Cherrier Ardente S410Q Frisson (DCT)** via the ordinary vehicle selector. Confirm the car is stationary and on a visible original road. GE Lua console:

```lua
extensions.load("nsjtP35Integrated"); extensions.nsjtP35Integrated.start()
```

Wait for the actual `P35I_START_PASSED` log marker. A console echo of the command is not an observation. `P35I_STOP` means quit safely and preserve evidence, no retry.

Drive carefully without discontinuity through the original Akina road, both junctions and rural connector into Akagi. Note support/rolling/steering/braking, unusual contact, scenery/forest orientation, road-edge gaps and unfinished landscape/voids. Capture useful local Ctrl+P images near both junctions and along the connector. Do not force a crossing over a missing road or unexpected collision.

Once at Akagi, park on the road. The following views inspect the finite source-terrain alternatives without transporting the car. Run one view command, wait for its effective post-update camera observation, take Ctrl+P, then proceed to the next:

```lua
extensions.nsjtP35Integrated.view("akina_whole")
extensions.nsjtP35Integrated.view("akina_edge")
extensions.nsjtP35Integrated.view("akagi_whole")
extensions.nsjtP35Integrated.view("akagi_edge")
extensions.nsjtP35Integrated.resume()
extensions.nsjtP35Integrated.finish()
```

Each line above is a separate operation, with the wait/capture between views. `resume()` restores camera ownership only. Quit normally **after the actual `P35I_CAPTURE_COMPLETE` marker**, then leave PowerShell open until evidence collection finishes. That marker establishes protocol completion, not visual or physical acceptance. Any refusal or missing view marker should be reported; do not silently retry the whole session.

## Evidence and acceptance limits

The wrapper records native identity, exact executable/arguments/CWD, timestamps, package/helper/contract staging hashes, logs, current protected snapshots, optional process-memory samples, screenshots and diagnostic output. ExitCode is written immediately after process completion **before optional memory output**. The collector result is inspected as data: a zero process return cannot conceal a failed or incomplete diagnostic. Collection failure, diagnostic failure, native exit and human acceptance stay separate.

Actual final camera position/orientation/FOV after update, matrix columns, scene/material ownership, forest type registrations, road progress and probe distances are bounded observations. Rays without object attribution do not prove wheel contact or identify a physical ground model. Plane appearance, terrain shader/UV equivalence, actual terrain-mesh contact, exact friction, complete source gameplay and full forest-instance enumeration remain separate acceptance items. Camera observations and static numerical equivalence cannot upgrade them automatically.

After normal exit, ask the human whether continuous crossing completed, both joints supported the wheels, ordinary steering/braking worked, both stage regions appeared intact, and what landscape gaps were visible. A successful short drive does not establish numerical physical equivalence. Retain all native warnings and D3D12 shutdown allocator diagnostics without declaring a memory leak from counts alone.

## Verification

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B -m unittest discover -s tests -p test_p35i_runtime.py -v
```

The runtime tests exercise actual retained menu/world logs, foreign-mission/NoMesh/renderer failure paths, real ZIP member validation, exact approval binding and budgets, consumed-session rejection, bootstrap-review gating, disk reserves, actual collector subprocess/error propagation and PowerShell parsing without execution. No test starts BeamNG or writes a runtime profile.
