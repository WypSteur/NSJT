# P2.0 — original Akagi runtime baseline

Date: 2026-11-06, Europe/Paris. **The approved Bootstrap and original Akagi Map sessions are complete.** Akagi loaded on BeamNG 0.40.4/D3D12 and exited 0. The user reports driving/crash testing and eight local screenshots were preserved and visually reviewed. Akina remains unchanged. Both approved starts are consumed; no additional launch or P2.1 implementation is authorized.

## Observed — original-map result and compatibility verdict

User report: **“I'v crtl+P driving and crashing.”** The fresh engine log, exit record and screenshots provide real runtime evidence, with the following scope:

| Item | Observed result |
|---|---|
| Native map session | **2026-11-06 12:04:09 → 12:10:28 CET**, PID **3304**, exit **0**, no wrapper failure |
| Version / renderer | **0.40.4.0.296339 / D3D12**; pinned executable and unchanged suppression flags/Bin64 |
| Effective userpath | Exact approved `C:\Users\WypSteur\BeamNG_P20R\akagi01\current\` |
| Map lifecycle | `/levels/gameproject_akagi/main.level.json` loaded and ended normally; no other level-load event |
| Vehicle | **`sunburst2`**, configuration **`vehicles/sunburst2/sport_RS_DCT.pc`** |
| Source/mod state | Original Akagi ZIP unchanged; only one active Akagi mod in this profile |
| Engine load timing | **20.794 s**, as logged for this load; not a standardized benchmark or a fair speed comparison with Akina |
| Images/display | Eight local PNGs, each **1920×1009**. Initial display log reports 1280×720/165 Hz; capture dimensions differ. Refresh is not FPS; no frame-rate measurement |
| Human/visual evidence | User reports driving/crashing; road, markings, roadside scenery, vegetation, buildings, walls/barriers and sky render in reviewed captures. Several car/road positions and vehicle damage are visible |
| Remaining physical limits | No source XYZ, exact P1 terminal/sample match, controlled impact speed/target, braking-distance or effective friction/ground-model measurement |

**Compatibility verdict — Observed within the tested scope:** the unchanged original Akagi package loads, spawns a vehicle and supports user-reported driving/crash testing on this BeamNG 0.40.4/D3D12 configuration, with exit 0 and corroborating captures. The reviewed images show no widespread missing-texture pattern or obvious whole-scene rendering failure. This is basic operational compatibility, not complete mesh/material/contact coverage or proof of eventual combined-world compatibility.

### Observed screenshot evidence

All eight source/copy hashes match. Manifest: `reports/p2/akagi/session01/screenshots.local.json`; individual review notes: `reports/p2/akagi/postrun/screenshot_review.local.json`. Times below are local capture filenames, not measured physics events.

| Capture, CET | Visible evidence | Limit |
|---|---|---|
| 12:07:14 | Spawn/parking apron, car, road and broad scenery; HUD 0 km/h | No exact source XYZ |
| 12:07:24 | Car on apron; buildings and vegetation; HUD 9 km/h | A frame is not a braking test |
| 12:07:34 | Road/markings, signage and rail; HUD 6 km/h | Full material bindings not inspected |
| 12:08:02 | Car straddles curb/vegetated shoulder; HUD 4 km/h | No contact impulse/impact captured |
| 12:08:24 | Car alongside white guardrail on a bend; HUD 11 km/h | Does not establish collision with that rail |
| 12:08:40 | Side view of damaged car with wheels visually on road at a hairpin; HUD 0 | Not a full contact/collision survey |
| 12:09:13 | Front-quarter damage and cracked windshield; road/retaining edge visible; HUD 0 | Cause/target/speed of preceding impact Unknown |
| 12:10:16 | Damaged car adjacent to barrier, front-left tire deflation message; HUD 2 | **Aftermath speed is not impact speed**; controlled low-speed barrier test remains unverified |

Road/scenery example:

![Akagi road, vehicle and scenery](<C:/Users/WypSteur/Desktop/Not so Japan Toge/beamng-japan-codex-starter/reports/p2/akagi/session01/screenshots/fcc69227c0e17bf578be65742bafd74f90a50db730cdcb43c2228a91365ef13f.png>)

Crash-damage example:

![Akagi post-crash vehicle and road](<C:/Users/WypSteur/Desktop/Not so Japan Toge/beamng-japan-codex-starter/reports/p2/akagi/session01/screenshots/d3eb9cc948311141e549dcdb357395efbfb5635398d2b6ac2c54580dda129da1.png>)

The images support limited visual/contact observations; they do not resolve the P1 `isRenderEnabled:false` field semantics per source object, prove every texture dependency, or establish collision continuity along the stage. No visual asset, geometry, material slot or controller was changed to obtain them.

## Verified by test — post-run evidence and integrity

**Twenty-one post-run evidence/integrity checks passed**, recorded in `reports/p2/akagi/postrun/verification.local.json`. The checks do not certify complete physical acceptance.

- Source hash matched P0 before copying; source and staged ZIP matched after copy, at native closure and on read-only review. All **13 original ZIPs** were rehashed and still match P0.
- Only Akagi is active in its profile. The bootstrap log/database was preserved before staging. Stable fresh map log SHA-256: **`bbae45172a0a67dbac12cb93914ac29965f0206edf2ee1ff585ff10dc46f6fc4`**.
- All eight source screenshot files match their preserved copies and manifest hashes. Native launch/exit/context, runtime log/summary, staging/closure and protected snapshots remain under `reports/p2/akagi/session01/`.
- Normal protected file set/content hashes and installation startup.ini are unchanged across the map session. Only the permitted global version-INI modification timestamp changed, with identical size/hash. Registry observation is unchanged. Current targeted app284160 Steam entries still have no LaunchOptions; unrelated/account-file identity is not certified.
- All recorded Akina report/session/key-profile fingerprints remain unchanged. No source meshes, banking, collision meshes, material slots, controllers or original archives were modified. No game process remained at review.

Independent read-only QA corroborated the lifecycle, diagnostic counts, archive/mod isolation, Akina retention, protected-file comparison and screenshot hashes. The pre-map version of this report is retained at `reports/p2/akagi/preparation/P2_AKAGI_RUNTIME_BASELINE.pre_map.md`.

Final read-only closure recheck also passed: **39 Akina fingerprints**, all eight screenshot source/copy pairs, all 13 source archives and the frozen runtime log still match; the plan has zero starts remaining and no game process remains. Final document QA found two stale historical phrases (bootstrap/current-log identity and root absence); both were corrected. The P2.1 proposal remains unimplemented.

## Observed / Verified by test — empty bootstrap completed

The user approved **“Approve bootstrap and conditional Akagi test”**, ran Bootstrap and reported **“done.”** Native process **17876** exited **0** at `2026-11-06T10:45:19.3455193Z` (**11:45:19 CET**). Frozen bootstrap evidence is under `reports/p2/akagi/bootstrap01/`.

The log confirms version **0.40.4.0.296339**, **D3D12** initialized, menu shown and exact effective path **`C:\Users\WypSteur\BeamNG_P20R\akagi01\current\`**. Steam/Cloud are inactive and the command listener is disabled. No level loaded; the mod database is empty and no foreign package or level override exists. Runtime log SHA-256: **`5862708e6bbfd989771044e5d6942103625438d65aee346314a8d5132c4d6537`**, matching the stable source/copy at bootstrap review; the subsequent map log was preserved separately.

**Seventeen bootstrap review checks passed**, including source/executable pins, native paths, protected content hashes, Akina retention and absent staged ZIP/Map session. Only the permitted identical-byte global INI timestamp changed. The plan recorded the observed bootstrap hash/protected snapshot and enabled Map under the existing conditional approval; both phases are now complete. Full read-only Map preflight subsequently passed in **PowerShell 7 and Windows PowerShell 5**, without staging or launching. The Bootstrap command below is historical; do not run it again.

## Observed — source and launch reference

| Item | Prepared value |
|---|---|
| Original package | `C:\Users\WypSteur\Desktop\Not so Japan Toge\Initial D The Arcade Map Ports\gameproject_akagi.zip` |
| Size / SHA-256 | **253,634,036 bytes** / **`8573b3f93ac05dd3aab333a59218518917544c6f3f0ec4fbcf1661bd207ff63f`**, matching P0 |
| New userpath | `C:\Users\WypSteur\BeamNG_P20R\akagi01` — created by the approved user bootstrap |
| Observed effective path | `C:\Users\WypSteur\BeamNG_P20R\akagi01\current` — confirmed before enabling staging |
| Executable | `D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe` |
| Version / pinned executable hash | `0.40.4.0.296339` / `fff6bde231d4d676c3e7d94ef0341e66c91d608b8a83104562fefb44ad12e19f` |
| Working directory | `D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64` |
| Renderer | Defaults retained; D3D12 confirmed in both Akagi sessions |
| Source map / default spawn labels | **Mount Akagi, Japan** / **Akagisan Tourist Information Centre** (`spawn_default`) |
| Other original spawn | **Himeyuri Parking Lot** (`spawn_himeyuri`) |

Map/spawn labels come from read-only `levels/gameproject_akagi/info.json`, selector wording was not independently captured. Rights remain Unknown and restricted to private local technical experimentation. Nothing is extracted, repacked or edited inside the original archive.

Both completed starts reused the proven flags, changing only the userpath from Akina:

```text
-userpath C:\Users\WypSteur\BeamNG_P20R\akagi01 -nosteam -notelemetry -nosubmitcrashreport -nocmdlistener
```

No `-gfx`, `-windowed`, `-level`, vehicle override or injected Lua/API command is added. Source-provided map Lua runs through ordinary original-map loading in the Map phase. Human operation remains in ordinary non-elevated PowerShell outside Codex; no game is launched through the agent command tool.

## Reference — performed two-phase scope, approval consumed

Wrapper: `tools/p2_akagi_native_baseline.ps1`. Exact machine plan: `reports/p2/akagi/plan.local.json`. **Both approved phases are complete; no start remains. Do not rerun the commands below.** They are retained for reproducibility of the reviewed procedure. Unique session/profile/destination guards prevent reuse; no automatic phase transition occurred.

### 1. Empty bootstrap

After approval, run once in native PowerShell:

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p2_akagi_native_baseline.ps1' -Phase Bootstrap -Approved
```

The wrapper refuses an existing Akagi root/session, an elevated shell, another BeamNG process, changed executable/source hashes or unexpected final parent path. It snapshots protected controls before creating the new root, compares content hashes with preparation, creates only `akagi01`, verifies its final filesystem path, records native context and starts the empty profile. **No package is copied.** Reach the menu, quit normally and report the result. Logs, exit, protected comparisons and closure evidence go to `reports/p2/akagi/bootstrap01/`.

Stop for read-only review. Before enabling Map, the coordinator must confirm actual version/renderer, menu and exit 0, exact isolated `akagi01/current` path, no map/foreign mods, empty mod database and no level overrides, stable log copy and unchanged protected contents apart from the permitted identical-byte global INI timestamp. It then records `bootstrap_verified`, the observed log hash and the protected closure snapshot in the plan. **The Map phase refuses to stage anything without these reviewed fields.** A failed/crashed/mismatched bootstrap ends the test; no retry or Map start follows.

### 2. Original-map baseline

Only after that review, using the same explicitly approved conditional scope, run once:

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p2_akagi_native_baseline.ps1' -Phase Map -Approved
```

The script checks native root/current/mods final paths, the reviewed bootstrap log, an empty database, no foreign/unpacked mods or level overrides, a fresh Map-session record and absent destination. It preserves the bootstrap log/database and takes a new protected snapshot before staging.

Exact copy operation, **Map phase only**, refuses overwriting:

```powershell
[System.IO.File]::Copy(
    'C:\Users\WypSteur\Desktop\Not so Japan Toge\Initial D The Arcade Map Ports\gameproject_akagi.zip',
    'C:\Users\WypSteur\BeamNG_P20R\akagi01\current\mods\gameproject_akagi.zip',
    $false
)
```

Source and staged hashes must both match the pinned source after copying and before one game start. The source hash was already checked before the copy. The wrapper keeps the same executable/Bin64/flags and lets the user select the map. No database entry, source asset or normal-profile file is manually edited. Isolated game-generated settings, mod database, caches and logs are expected outputs.

If the map is missing, fails to load or crashes, quit/stop and retain evidence. Do not reload/restart, replace dependencies, clear caches or run another phase to repair it. Null exit status remains Unknown, never converted to zero. No further start is authorized by either successful exit or incomplete evidence.

## Reference — requested human test and coverage limits

1. Freeroam → **Mount Akagi, Japan** → **Akagisan Tourist Information Centre**, if those source labels appear. Confirm loading finishes. Record the actual spawn, vehicle/configuration, controller, graphics/resolution and weather/time; do not assume the Akina vehicle was selected.
2. Inspect road, markings, shoulder, barriers, trees, sky, ground/terrain and surrounding scenery. Note missing-material colors, invisible/black surfaces, obvious dependency omissions or discontinuities.
3. Drive a short representative section, steer gently, brake and inspect tire/road contact. Test **one identified roadside barrier at low speed**, recording which barrier/location and whether contact behaves plausibly. Distinguish this from unspecified vehicle crash testing.
4. Inspect upper/lower road terminals where practical. The table below gives P1 source-coordinate targets, not confirmed runtime vehicle positions. If a zone cannot be reached/identified, report that limit. No guessed teleport API or editor/world modification is introduced.
5. Capture a few local images: a wide road/scenery view, road/tire contact, barrier location and a terminal if reached. Installed default **Ctrl+P** is the local screenshot action; **Alt+O** publishes and is not requested. No uploads/support submission. Then quit normally.

No exhaustive stage traversal, high-speed crash, VR or traffic workload is required. A concise human report should separate **visuals**, **driving/braking/contact**, **low-speed barrier**, **terminals** and **captures**. No screenshot or exact sample coverage is inferred from a general “OK.” No FPS/friction measurement is invented.

## Observed / Unknown — physical and sample coverage after the test

| Check/sample | P1 source scene XYZ, metres | Runtime result |
|---|---|---|
| Load / vehicle spawn / exit | Not applicable | Observed pass in logs; exit 0 |
| Visuals, driving/tire contact | Several photographed road/apron/curb locations; XYZ not captured | User driving report + limited visual support/contact evidence; braking not separately established |
| Identified low-speed barrier | Impact target/speed not recorded | Crash aftermath beside barrier captured; controlled low-speed check Unknown |
| Upper terminal | `[1987.970,1969.861,469.891]` | Exact position/terminal correspondence Unknown |
| 25% zone, optional | `[1982.158,1356.216,368.536]` | No source-coordinate correspondence established |
| 50% zone, optional | `[1637.138,489.243,241.117]` | No source-coordinate correspondence established |
| 75% zone, optional | `[905.345,188.640,115.853]` | No source-coordinate correspondence established |
| Lower terminal | `[1.176,1.541,0.082]` | Exact position/terminal correspondence Unknown |
| Effective ground models/friction | P1 associations are static only | Unknown |

Detailed source triangle references, runtime notes and screenshot evidence are in `reports/p2/akagi/observations.local.json`. P1 road/endpoint previews remain in `reports/p1/previews/gameproject_akagi*.png`. Coordinates are source scene metres, not geographic coordinates or an approved fictional-world placement. No exact sample is marked verified from road progress alone.

## Observed — Akina / Akagi diagnostic comparison

| Relevant issue | Accepted Akina session | Akagi result |
|---|---|---|
| Load/exit/basic driving | Loaded 0.40.4/D3D12, exit 0; user reported driving and crashing, overall OK | Loaded 0.40.4/D3D12, exit 0; driving/crash report + eight reviewed images |
| Deprecated map-controller calls | Two `TorqueScriptLua.getVar` calls at controller lines 196/198, plus two E-severity stack headers | Same two call families at 187/189 + two stack headers. No extra branch-822 diagnostic observed. Source untouched |
| Terrain/material name collision | One `ASPHALT` internal-name warning during standalone Akina load; winning definition/physical effect Unknown | Same one-name collision during standalone Akagi load; no proof of an Akina–Akagi cross-map cause |
| Required dependency/texture symptoms | No required road/texture load failure identified; no itemized visual evidence | No required road/texture load failure identified; visible scenery in captures. P1 plant03/07 references remain unproven individually |
| D3D12 shutdown allocator messages | **25** `UNFREED ALLOCATION` lines | **213** at shutdown; **0** in Akagi empty bootstrap. Larger count does not establish a map-specific leak; vehicle, run conditions and captures differ |
| Other diagnostics | **29 E / 39 W** lines overall | **217 E / 37 W**: E = 2 deprecated calls + 2 stack headers + 213 allocator lines. W = 30 transient-target + 3 selector-signature + 1 ASPHALT + 1 generated-cloud-cache fallback + 1 inactive-achievement + 1 swapchain-extent |
| Precise terminals/barrier/images | Exact coverage/images not established | Eight image hashes/contents verified; exact terminal coordinates and controlled low-speed impact not established |

Use existing `p2_runtime.py compare` on the frozen bootstrap, Akagi and Akina summaries after runtime. Its normalized signatures identify leads, not physical acceptance. Different source-path strings or resource counts do not alone prove different defects. No source controller/material/slot/collision edits or D3D12 changes are part of this baseline.

The **Akagi empty bootstrap** had **0 E / 2 W** lines. The map session's legacy-controller calls are directly attributed by stack traces to the map controller. Shader/cache/UI/allocator diagnostics are retained with context; they are not all classified as map defects. No source fix, driver change or renderer switch was attempted. No general D3D12 leak or leak-size measurement is claimed.

Frozen comparisons: `postrun/akina_vs_akagi_log_comparison.local.json` and `postrun/bootstrap_vs_map_log_comparison.local.json`. They are diagnostic leads, not physical pass/fail decisions.

## Verified by test — historical preparation and evidence retention

Existing Akina report, wrapper, session/evidence files and key profile files are fingerprinted in `reports/p2/akagi/preparation/akina_retention.local.json`. They are not overwritten, copied into Akagi or used as Akagi runtime evidence. Preparation discovery and protected hashes are adjacent files. At preparation the source package matched P0 and the new root was absent; the approved bootstrap subsequently created it.

Read-only preparation commands:

```powershell
.\tools\p2_akagi_native_baseline.ps1 -Phase Bootstrap -ValidateOnly
& 'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe' -NoProfile -File .\tools\p2_akagi_native_baseline.ps1 -Phase Bootstrap -ValidateOnly
python -m unittest discover -s tests -p test_p2_runtime.py -v
```

At initial preparation Bootstrap preflight passed under PowerShell 7 and Windows PowerShell 5; parser passed. Unapproved invocation was refused. Map read-only validation correctly stopped on absent reviewed-bootstrap evidence; full Map preflight was not claimed at that initial preparation point. After successful bootstrap review it passed, as recorded above. Six existing runtime-tool tests passed. The actual JSON evidence writer was checked with an empty screenshot list and produced `[]`, addressing the real absent-empty-manifest limitation in the Akina wrapper. Akina's completed script was not changed. No tests simulate game compatibility. Preparation results are in `reports/p2/akagi/preparation/verification.local.json`.

**Historical preparation result: 17 integrity/preparation checks and 6 existing runtime-tool tests passed.** The six tests were rerun after report closure with the same command and all passed (0.014 s); they exercise tools, not game physics. Root/destination/sessions were absent then; the user subsequently ran both authorized phases. Current runtime closure is recorded above. Do not rerun fresh-state validation or the native wrapper on this completed profile.

Read-only post-run comparisons were executed and can be reproduced without starting a game:

```powershell
python tools/p2_runtime.py compare reports/p2/akina/session01/runtime/beamng.log.summary.json reports/p2/akagi/session01/runtime/beamng.log.summary.json --output reports/p2/akagi/postrun/akina_vs_akagi_log_comparison.local.json
python tools/p2_runtime.py compare reports/p2/akagi/bootstrap01/runtime/beamng.log.summary.json reports/p2/akagi/session01/runtime/beamng.log.summary.json --output reports/p2/akagi/postrun/bootstrap_vs_map_log_comparison.local.json
Get-FileHash -Algorithm SHA256 -LiteralPath 'C:\Users\WypSteur\Desktop\Not so Japan Toge\Initial D The Arcade Map Ports\gameproject_akagi.zip', 'C:\Users\WypSteur\BeamNG_P20R\akagi01\current\mods\gameproject_akagi.zip'
```

After either phase exits, the wrapper collects stable local logs/hashes, source/staged hashes as applicable, native launch/exit/context, protected before/after/diff, refreshed discovery and local screenshot copies/manifests. One collection failure may leave later closure work incomplete; the script reports that and preserves all available files. Missing evidence never means pass. Source ZIPs and generated captures remain outside Git/distribution.

Post-run review must recheck all original source hashes, normal protected contents, installation startup.ini, registry observation, targeted Steam LaunchOptions and Akina retention. The snapshot helper does not cover Steam LaunchOptions; read those app284160 values separately before asserting preservation. Only the already authorized identical-byte global version-INI timestamp bookkeeping is proposed outside isolated data. No settings restoration, deletion or automatic repair is performed.

## Proposed only — smallest P2.1 experiment after both baselines

Both original maps now have scoped operational runtime evidence. **No new level is built now.** The recommendation is a separate dependency/material/collision probe, detailed in `P2_1_INTEGRATION_PROPOSAL.md`. First inspect the installed/official level and material-loading conventions needed for it; do not guess an engine API or start a full-stage importer.

1. **One unchanged source road shape as a control.** Reference it through its original ZIP dependency with original material bindings and original `Visible Mesh Final` collision configuration. Verify actual binding/texture appearance, ground-model behavior as exposed and low-speed vehicle contact. Importing a whole scene, forest or controller is unnecessary for this control.
2. **One shape from each source simultaneously in one new level.** Candidate P1 source records are Akina `.../shapes/sm_akina_dry_road_00_0a4b6d79_01ad46b0.dae` and Akagi `.../content/ind/assets/course/akagi/sm_akagi_dry_road_00_6a158619_61066039.dae`. Preserve their metre scale, banking, mesh slots and collision mode. Use only documented rigid translations/yaw for an engineering test placement, with names/IDs unique to the probe; no artistic world layout or connector. Akina binds `MI_akina_dry_road_00`; the Akagi shape binds three original road slots `MI_akagi_dry_road_00/01/02`. These prefixed roads do **not** exercise all shared-name conflicts.
3. **One reachable real shared-name conflict as a separate next gate.** If the pair works, add a minimal asset chain using an actually differing shared definition such as `MI_mirror`, a common-car material or `rastMat`, chosen after inspecting that chain's exact dependencies. Establish which definition/material actually wins, independent of mesh-slot spelling. Evaluate explicit isolation/alias/loader scoping only against observed supported mechanisms; no silent material-slot rewrite or blind load-order solution.

The probe must record virtual shape/material/texture paths, actual material resolution, collision mode and contact, source hashes and load logs. Dedicated invisible colmesh chains must not silently replace the road's original visible-mesh collisions. P1's 35 shared scene names, 10 shared named persistent IDs, forest scoping and current-level/global controllers are separate full-stage integration constraints. Keep controllers out of the initial road-pair control, then design a distinct authorized controller/dependency test before claiming complete-stage coexistence. Do not discard checkpoint/ground-model relationships when later scaling up.

**Success means two source assets render and support verified contact simultaneously in one new level**, not merely that two ZIPs appear in a mod list. A material-control success is not a proof of complete-stage import. This bounded sequence tests dependency-based integration first while keeping original packages immutable. Failure should identify the next smallest isolation experiment, not trigger mesh modification.

The final world requirement remains **one continuous level**, both original stages preserved and eventually joined by uninterrupted physically drivable roads, with no map switching, teleportation or visible loading transition. The road-pair probe is a prerequisite, not the final architecture or an authorized connector. No scenery, terrain generation, connector or art-layout choice is included here.

## Approval boundary and phase stop — complete

Both explicitly approved user-operated starts are complete and **zero starts remain**. Source/staged assets and Akina records are retained; no original geometry, banking, collisions, material slots or controllers were edited. No P2.1 level, connector, combined-stage scene or procedural landscape was built. Stop with this report/comparison and the separate P2.1 proposal. Any new profile/staging/runtime integration experiment needs its own reviewed scope and authorization.
