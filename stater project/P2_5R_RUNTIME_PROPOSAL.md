# P2.5R — bounded combined-world visual observation

2026-11-14. **Prepared, not authorized. No staging, profile creation or game launch has occurred.** The user's P2.5R section7 explicitly requires renewed approval. Both P2.5 starts remain consumed; its completed profile and package are retained unchanged.

## Exact proposed scope

Two conditional, human-operated starts from ordinary non-elevated native PowerShell outside Codex:

1. Fresh empty-menu Bootstrap in `C:\Users\WypSteur\BeamNG_P25R\visual01`; quit normally and stop for coordinator review.
2. Only after reviewed exit0, effective `visual01/current`,0.40.5/D3D12, empty mods and integrity: stage the single revised generated ZIP and separate read-only visual logger, then load the same combined level once for map/3D observation. No driving-baseline repeat or vehicle placement is needed.

Pins:

| Item | Reviewed value |
|---|---|
|Package|`build/p25r_combined/release01/not_so_japan_toge.zip`,571,784,587bytes|
|Package SHA-256|`af2d3ce8992a2ffcb6f0a77af75b6f8c5fb238be5dc310ba27d8106c334e1e9d`|
|Logger|`tools/nsjtP25rVisual.lua`|
|Logger SHA-256|`d5bff399b51394d923289783e98927dc48701872d48a4aeb3b9adf35bbb2f05b`|
|Executable|`D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe`,0.40.5.0.302427|
|Executable SHA-256|`43f546374d820e7249d0307cb44767f1253922c3334b4c03f59585ca93a53aea`|
|Working directory|The same `Bin64` directory|
|Renderer|Unchanged default selection; verify D3D12|
|User root/effective path|`C:\Users\WypSteur\BeamNG_P25R\visual01` / `...\visual01\current`|
|Arguments|`-userpath C:\Users\WypSteur\BeamNG_P25R\visual01 -nosteam -notelemetry -nosubmitcrashreport -nocmdlistener`|
|Plan|`reports/p25r_runtime01/plan.local.json`, both authorization flagsfalse/budgets0|
|Native wrapper|`tools/p25r_native.ps1`; no automatic transition or retry|

The revised ZIP preserves all2,025accepted payloads byte-for-byte and adds only the zero-byte child file for the retained cloud group. No circle-related geometry, shader, material, LOD, forest or visibility correction is included. The existing `not_so_japan_toge` identifier, stage transforms, registry, forest, terrain and world controller are unchanged. Original stage ZIPs are not staged.

## Commands after explicit approval is recorded

```powershell
Set-Location -LiteralPath 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter'
& .\tools\p25r_native.ps1 -Phase Bootstrap -Approved
```

The wrapper refuses before mutation without a newly recorded exact-scope approval and one-start budget. Bootstrap creates the fresh root, opens the empty menu, and collects evidence after normal exit. Do not select a map. The coordinator must verify native exit/build/renderer/isolation, suppression/cloud state, empty mods and protected/source/retained-state integrity before arming Observation under the same conditional approval.

Only after that review:

```powershell
& .\tools\p25r_native.ps1 -Phase Observation -Approved
```

The wrapper preserves bootstrap evidence and copies only the pinned ZIP into `current/mods` and logger into `current/lua/ge/extensions`. It verifies source/staged hashes and consumes the one-start budget before staging or launch. No completed profile is reused. A failure does not confer retry permission.

## In-session procedure: map first

Select **Not so Japan Toge - Akina + Akagi technical candidate** in Freeroam. This is the same unified authored mission, not a regional map. No vehicle-selector replacement, driving/contact repeat, safeTeleport or F7 placement is part of this scope.

Run once in **GE Lua**:

```lua
extensions.load("nsjtP25rVisual"); extensions.nsjtP25rVisual.precheck()
```

Continue only at **`P25R_PRECHECK_PASSED`**. This verifies the mission, one Forest, two TerrainBlocks, retained cloud group and eleven named visual candidates. It does not replay P2.5's complete driving or material acceptance. Getter failures for optional camera/metrics/bounds information remain explicitly Unknown; they never cause scene mutation to manufacture a value.

1. Open the ordinary map view using its normal control (`M` in the default bindings). Pan/zoom to include both regions and the reported six circles where practical. Before unrelated driving, record:

```lua
extensions.nsjtP25rVisual.capture("map_overview")
```

Close the console without changing the view and press **Ctrl+P** for a local screenshot. The installed keyboard/action code maps this to `screenshot.doScreenshot()` with no upload request. Do not publish or upload. The capture must produce an actual image in the new profile's `screenshots` directory; merely opening a photo UI is not image evidence. If the normal shortcut cannot capture the view, report that limitation; do not remap controls, add a capture API or improvise another launch.

2. Zoom to one region while keeping the relevant rings visible. Record and save a second screenshot:

```lua
extensions.nsjtP25rVisual.capture("map_close")
```

3. Exit map view normally. Use **F8 free camera and ordinary camera movement only** to inspect corresponding Akina and Akagi landscape views, including the suspected distant-view surfaces where practical. Do not move the vehicle or mutate objects. At each corresponding view:

```lua
extensions.nsjtP25rVisual.capture("scene_akina")
extensions.nsjtP25rVisual.capture("scene_akagi")
```

These are separate commands at their respective viewpoints, each followed by closing the console and Ctrl+P. Keep camera pose/zoom stable between a label and its screenshot. Record which circles/surfaces are actually visible; lack of a practical matching viewpoint remains Unknown. No requirement to visit or drive every spawn/terminal is introduced.

4. Finish once, then quit normally at the explicit marker:

```lua
extensions.nsjtP25rVisual.finish()
```

**`P25R_CAPTURE_COMPLETE - you may quit normally`** is the closure signal. Missing views remain Unknown. Leave PowerShell open until collection completes. At `P25R_STOP`, missing required marker, unexplained import/scene/rendering failure, freeze, crash or integrity mismatch, stop and preserve the message/evidence; no reload, retry, original-map control, repair or alternative package.

## Read-only observations and limits

The helper records supported installed getters only: camera position/quaternion/FOV, active/global camera names, bigmap/orthographic state, actual LevelInfo visible distance/fog/border flag, and eleven candidate TSStatic identities, shape paths, positions, world boxes, hidden/render/instance/collision/scale/rotation fields. Expected candidates are the eight distant-view instances, two satellite overlays and one Akina sky object already examined statically. It never calls setters, hides objects, swaps materials, moves cameras or vehicles, changes missions, enables a metrics overlay or saves scenes.

Raw instantaneous/average FPS and native CPU/GPU time values may accompany each manual snapshot if available. `Engine.Render.getMemoryInfo()` is guarded and records native adapter fields only when valid. These are console-time observations, not a sustained performance benchmark, percentile capture or project-owned VRAM measurement. Negative/unsupported values remain Unknown. Graphics settings are not changed. The wrapper retains the proven approximately1Hz whole-process memory sampler and preserves native exit before optional measurements.

No F11, Material/Terrain Editor, source controller, original source ZIP, shader discriminator, object visibility change, additional mod, regional transition, vehicle placement, connector or terrain generation is allowed. Ordinary engine effects of opening/closing its map view and isolated game-created settings/caches/logs are within the proposed scope; they are not a persistent authoring change. The only protected-file exception is the previously reviewed global version-INI timestamp rewrite with identical bytes. No normal/completed-profile, installation, Steam, registry, permissions or security settings changes are authorized.

## Native acceptance questions

- Exactly one authored combined level loads with only the generated package; normal exit and integrity preserved.
- The specific empty-cloud-group missing-child error is absent. All other native scene/import failures remain explicit failures. Static closure alone does not close this native gate.
- Useful map overview/close screenshots and corresponding3Dviews are preserved where practical, with labelled camera/candidate provenance.
- Determine whether the actual textured surfaces correspond to source-native distant shells, overlays or another mechanism. Four authored shells per region versus three reported bands must remain explicit until observed.
- Preserve cases where source-controller map swapping, increased visible distance or fog differences explain a condition only as inference. A matching silhouette alone is not per-draw causal proof. If identity remains ambiguous, report Unknown rather than remove candidates.
- Retain D3D12MA shutdown records and transient warnings separately; do not diagnose a leak from record counts. No extra health-only starts are included.

P2.5's basic-driving RAS stays accepted within its earlier scope. Numerical friction, flat-terrain contact, exhaustive forest/material rendering, unvisited barriers/routes and optional gameplay/weather/audio remain open; this observation does not expand those claims.

## Verification and approval boundary

Prepared checks:23/23automated tests, independent original-source59/59, exact revised/repeat23/23 and runtime-guard18/18checks. Evidence and reproduction instructions are in `P2_5R_VERIFICATION.md`. The reviewed protected baseline contains66files; integrity scope retains17,774historical/build/completed-profile files plus13source archives and39installed records. Historical November9/13drift is preserved without restoration or attribution. The fresh runtime root remains absent.

**Approval requested:** at most the two conditional human-operated starts above, staging only after reviewed Bootstrap, the pinned generated ZIP/read-only logger, ordinary map/F8camera controls and local screenshots, bounded read-only observations, isolated game data and local memory/evidence collection. No automatic next start, repair or speculative visual correction. P2.5R section7 is the source of this explicit authorization boundary.

After the observation and evidence review, stop. Any reversible visual correction identified by that evidence needs a separate generated release, preservation tests and a concrete reviewed scope. No additional original-map session is presently justified.
