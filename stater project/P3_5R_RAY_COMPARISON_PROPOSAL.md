# P3.5R — Targeted native ray comparison

2026-11-28. **Preparation only. Renewed exact runtime approval required; no staging or launch authorized.**

## Question and bounded scope

The stopped integrated session loaded normally and its source scene/Forest basis checks matched. Two Akina physics rays nevertheless returned z=0 hits outside the finite authored plane. Current evidence cannot identify the cause. Do not retry the consumed integrated session or relax its crossing gate.

This new scope reuses the **identical complete-world ZIP**, not a geometry workaround or a new converted world. One read-only capture compares twenty ten-metre ray segments using three installed methods:

- `castRayStatic` with normalized direction and distance: physics observation.
- Installed `castRay(..., false, false)`: gameengine collision observation.
- Installed `castRay(..., false, true)`: gameengine render-geometry observation.

The last parameter requests inclusion of render geometry; this is not asserted to be an exclusive rendering-only query or the same collision implementation as the physics ray.

The twelve previous segments remain unchanged. Five new controls distinguish far-empty z=0 crossings, an elevated empty segment, entirely above-zero and entirely below-zero segments. Three reverse segments observe direction/sidedness without assuming a result. Native observations may disagree: disagreement is evidence, not automatic acceptance or an excuse to drive. Point/normal and available scalar fields are retained; no undocumented hit-object identity is assumed.

## Exact native context

- Fresh profile: `D:\NotSoJapanToge_Runtime\rural_ray01`; expected effective path `rural_ray01/current`.
- Fresh evidence: `D:\NotSoJapanToge_RuntimeEvidence\p35rr_rays01`.
- Executable: `D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe`, version 0.40.6.0.312033, SHA-256 `e3d05c05332676aa0b90c869b61002e9ab0aaee020a93611715ae7871a4c929a`.
- Working directory: that executable's `Bin64` directory. Default renderer; Bootstrap must establish D3D12.
- Flags unchanged: `-userpath <fresh root> -nosteam -notelemetry -nosubmitcrashreport -nocmdlistener`.
- ZIP: `D:\NotSoJapanToge_Geodata\p35r\integrated01\not_so_japan_toge.zip`, 584,032,285 bytes, SHA-256 `73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d`.
- Helper: `tools/nsjtP35RRays.lua`, SHA-256 `2db492a24303e37ebdd18c26d8a60e0890a06304c0e2fdbe4fa299aeb0acac5f`.
- Contract: `D:\NotSoJapanToge_Geodata\p35r\ray_comparison01\contract.json`, SHA-256 `f3e0e349140821cdd095756f7a352aeccfd503bf290514af0a915865581590f5`.

The prepared immutable plan and independent QA record pin exact helper/wrapper/collector code hashes in addition to these assets. No new full materialized asset tree or duplicate release ZIP is created. The native profile's single staged copy is required only after approval and reviewed Bootstrap.

## Two conditional human-operated starts

1. **Bootstrap:** native non-elevated PowerShell outside Codex creates the fresh root and starts once at the empty menu. Quit normally without a level. Coordinator must review exit 0, exact userpath/version/D3D12, inactive Steam Cloud, empty mods, space reserves, source/frozen/current protected integrity.
2. **Observation:** only after that review, stage this ZIP and the new read-only helper/contract without overwriting. Start once, select **Not so Japan Toge - P3.5R Corrected Integrated Rural Test**, Akina Parking. Stay stationary. No vehicle replacement or driving test is needed. Execute once in GE Lua:

```lua
extensions.load('nsjtP35RRays'); extensions.nsjtP35RRays.capture()
```

Quit normally at **`P35RR_CAPTURE_COMPLETE`**, then let PowerShell finish collection. This marker means complete observations only; it does not mean terrain/contact or cause acceptance. If `P35RR_STOP`, an API exception, load/integrity failure or other unexplained failure occurs, quit and preserve the evidence. No second capture, restart, automatic phase transition or repair.

Only new isolated game-authored settings/caches/logs, existing generated world controller, bounded read-only logger, process-memory samples and identical-byte global version-INI timestamp bookkeeping are permitted. No original ZIP staging, driving, F7, teleport, editor, camera changes, visibility/collision reloads, material/geometry changes, completed/normal-profile, installation, Steam or security edits.

## Gates and interpretation

Static preparation must pass deterministic contract regeneration, exact source query preservation, far-control geometry isolation, collector negative cases, wrapper syntax/review, frozen evidence/source hashes, installed API provenance and independent QA. Current protected baseline and C:/D: headroom must be reviewed before requesting starts.

Native acceptance is limited to **complete read-only comparison evidence**. Invalid/missing/duplicate/out-of-order observations, nonfinite or off-segment results, wrong mission/consumer/source basis, API exceptions and nonzero exit fail that capture. Complete but divergent valid observations remain **cause Unknown pending review**. No finite-plane or tire-contact acceptance is produced by this tool.

A far-empty z=0 physics hit would support a wider physics-query/ground behavior; it would not prove an infinite drivable floor. Engine-render and physics disagreement would justify investigation of those representations, not automatic substitution of one for the other. If the results do not discriminate causes, retain Unknown and propose a separately justified minimal follow-up. No source or plane topology change is part of this scope.

## Commands — only after exact recorded approval

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p35rr_native.ps1' -Phase Bootstrap -Approved
```

After coordinator evidence review only:

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p35rr_native.ps1' -Phase Observation -Approved
```

Both authorizations remain false and both budgets zero until the user approves this exact scope. The previous P35RI helper/profile/package/session remain frozen. The new scope is required by the user's P3.5R section 13 runtime boundary.

## Completed static preparation

- Seventeen focused tests Passed. Independent QA re-ran them, parsed the PowerShell wrapper, checked installed API implementations and exercised actual collection branches for complete versus incomplete captures with native exit0 retained separately.
- Independent QA: `D:\NotSoJapanToge_Geodata\p35r\ray_comparison01\independent_qa01\review.json`, binding the five new code/test files, relevant dependencies and exact package/contract.
- Independent finite-geometry isolation: `D:\NotSoJapanToge_Geodata\p35r\integrated_stop_geometry02\result.json`. The original twelve query definitions are unchanged. All eight new/reverse segments miss known finite physical and authored mesh geometry, including checks against all2,367 captured TSStatic bounds and fresh bounds for69,337 Forest placements. A hidden satellite's loose bounding box nominated the elevated control, but its actual source polygon vertex bounds exclude the segment without guessing a triangulation. This remains static evidence, not a native-result prediction.
- New plan prepared with both authorizations false/budgets0; `rural_ray01` absent, no staged assets or launch. Read-only Bootstrap preflight Passed.
- New watched protected reference:67files, no added/changed/removed entries versus the stopped session's snapshot; older historical drift retained.
- Observed preparation free space: C:7,358,849,024 bytes; D:60,411,138,048 bytes. Declared engineering reserves Passed; the wrapper checks again before staging/start.

Reproducible test command, run from the project root:

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B -m unittest discover -s tests -p test_p35rr_probe.py -v
```

Read-only preflight:

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p35rr_runtime.py' preflight
```

No original/accepted assets were reconverted and no new release ZIP was generated.
