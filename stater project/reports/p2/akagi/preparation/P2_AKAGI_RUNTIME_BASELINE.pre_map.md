# P2.0 — original Akagi runtime baseline

Date: 2026-11-06, Europe/Paris. **The approved empty Bootstrap is verified; Map is Not run.** The user created the separate Akagi profile through the native wrapper; no ZIP is staged. The accepted Akina baseline and its records remain unchanged. One conditional Map start remains under the existing approval; no new approval or automatic start is implied by this verification. Akagi map compatibility is not yet established.

## Observed / Verified by test — empty bootstrap completed

The user approved **“Approve bootstrap and conditional Akagi test”**, ran Bootstrap and reported **“done.”** Native process **17876** exited **0** at `2026-11-06T10:45:19.3455193Z` (**11:45:19 CET**). Frozen bootstrap evidence is under `reports/p2/akagi/bootstrap01/`.

The log confirms version **0.40.4.0.296339**, **D3D12** initialized, menu shown and exact effective path **`C:\Users\WypSteur\BeamNG_P20R\akagi01\current\`**. Steam/Cloud are inactive and the command listener is disabled. No level loaded; the mod database is empty and no foreign package or level override exists. Runtime log SHA-256: **`5862708e6bbfd989771044e5d6942103625438d65aee346314a8d5132c4d6537`**, matching the stable source/copy and current log.

**Seventeen bootstrap review checks passed**, including source/executable pins, native paths, protected content hashes, Akina retention and absent staged ZIP/Map session. Only the permitted identical-byte global INI timestamp changed. The plan now records the observed bootstrap hash/protected snapshot and enables Map under the existing conditional approval. Full read-only Map preflight subsequently passed in **PowerShell 7 and Windows PowerShell 5**, without staging or launching. The Bootstrap command below is historical; do not run it again.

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
| Renderer | Defaults retained; D3D12 observed in successful P2.0R/Akina sessions, to be confirmed for Akagi |
| Source map / default spawn labels | **Mount Akagi, Japan** / **Akagisan Tourist Information Centre** (`spawn_default`) |
| Other original spawn | **Himeyuri Parking Lot** (`spawn_himeyuri`) |

Map/spawn labels come from read-only `levels/gameproject_akagi/info.json`, not an observed Akagi selector yet. Rights remain Unknown and restricted to private local technical experimentation. Nothing is extracted, repacked or edited inside the original archive.

Both proposed starts reuse the proven flags, changing only the userpath from Akina:

```text
-userpath C:\Users\WypSteur\BeamNG_P20R\akagi01 -nosteam -notelemetry -nosubmitcrashreport -nocmdlistener
```

No `-gfx`, `-windowed`, `-level`, vehicle override or injected Lua/API command is added. Source-provided map Lua runs through ordinary original-map loading in the Map phase. Human operation remains in ordinary non-elevated PowerShell outside Codex; no game is launched through the agent command tool.

## Proposed — two conditional starts, one reviewed approval scope

Wrapper: `tools/p2_akagi_native_baseline.ps1`. Exact machine plan: `reports/p2/akagi/plan.local.json`. **Both conditional phases were explicitly approved; Bootstrap is complete and one Map start remains.** Each mutating phase requires `-Approved` and the recorded approval flag. Unique session directories and profile/destination guards prevent an automatic retry. Each invocation contains only one game start; it never advances to another phase itself.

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

## Proposed — bounded human test

1. Freeroam → **Mount Akagi, Japan** → **Akagisan Tourist Information Centre**, if those source labels appear. Confirm loading finishes. Record the actual spawn, vehicle/configuration, controller, graphics/resolution and weather/time; do not assume the Akina vehicle was selected.
2. Inspect road, markings, shoulder, barriers, trees, sky, ground/terrain and surrounding scenery. Note missing-material colors, invisible/black surfaces, obvious dependency omissions or discontinuities.
3. Drive a short representative section, steer gently, brake and inspect tire/road contact. Test **one identified roadside barrier at low speed**, recording which barrier/location and whether contact behaves plausibly. Distinguish this from unspecified vehicle crash testing.
4. Inspect upper/lower road terminals where practical. The table below gives P1 source-coordinate targets, not confirmed runtime vehicle positions. If a zone cannot be reached/identified, report that limit. No guessed teleport API or editor/world modification is introduced.
5. Capture a few local images: a wide road/scenery view, road/tire contact, barrier location and a terminal if reached. Installed default **Ctrl+P** is the local screenshot action; **Alt+O** publishes and is not requested. No uploads/support submission. Then quit normally.

No exhaustive stage traversal, high-speed crash, VR or traffic workload is required. A concise human report should separate **visuals**, **driving/braking/contact**, **low-speed barrier**, **terminals** and **captures**. No screenshot or exact sample coverage is inferred from a general “OK.” No FPS/friction measurement is invented.

## Unknown — runtime and sample record before the test

| Check/sample | P1 source scene XYZ, metres | Runtime result |
|---|---|---|
| Load / vehicle spawn / exit | Not applicable | Not run |
| Visuals, driving/braking/tire contact | Actual location to be recorded | Not run |
| Identified low-speed barrier | Actual barrier/speed to be recorded | Not run |
| Upper terminal | `[1987.970,1969.861,469.891]` | Not run; exact position match Unknown |
| 25% zone, optional | `[1982.158,1356.216,368.536]` | Not run |
| 50% zone, optional | `[1637.138,489.243,241.117]` | Not run |
| 75% zone, optional | `[905.345,188.640,115.853]` | Not run |
| Lower terminal | `[1.176,1.541,0.082]` | Not run; exact position match Unknown |
| Effective ground models/friction | P1 associations are static only | Unknown |

Detailed source triangle references and unrun observation fields are in `reports/p2/akagi/observations.local.json`. P1 road/endpoint previews remain in `reports/p1/previews/gameproject_akagi*.png`. Coordinates are source scene metres, not geographic coordinates or an approved fictional-world placement.

## Observed reference / Unknown Akagi — diagnostic comparison

| Relevant issue | Accepted Akina session | Akagi result |
|---|---|---|
| Load/exit/basic driving | Loaded 0.40.4/D3D12, exit 0; user reported driving and crashing, overall OK | Not run |
| Deprecated map-controller calls | Two `TorqueScriptLua.getVar` calls at controller lines 196/198, plus two E-severity stack headers | Not run. Akagi source has analogous calls at 187/189 and another branch at 822; execution/diagnostic count Unknown |
| Terrain/material name collision | One `ASPHALT` internal-name warning during standalone Akina load; winning definition/physical effect Unknown | Not run; record actual names/winners if exposed, do not assume an Akina–Akagi coexistence cause |
| Required dependency/texture symptoms | No required road/texture load failure identified; no itemized visual evidence | Not run. P1 plant03/07 basecolor/opacity references remain inspection leads, not verified missing dependencies |
| D3D12 shutdown allocator messages | 25 `UNFREED ALLOCATION` lines at shutdown; map-specific cause and persistent leak not proven | Not run; compare against **Akagi empty bootstrap** as well as Akina, preserving context |
| Other diagnostics | 29 E / 39 W lines overall, including UI signature, generated cloud-cache fallback, transient-target/slow-extension warnings | Not run; line counts are not distinct map-defect counts |
| Precise terminals/barrier/images | Not established in Akina | Not run; aim for a small amount of better located evidence |

Use existing `p2_runtime.py compare` on the frozen bootstrap, Akagi and Akina summaries after runtime. Its normalized signatures identify leads, not physical acceptance. Different source-path strings or resource counts do not alone prove different defects. No source controller/material/slot/collision edits or D3D12 changes are part of this baseline.

**Akagi compatibility verdict: Unknown until runtime evidence.** Later assessment will state only what load/exit, human checks and captured evidence actually establish.

## Verified by test — preparation and evidence retention

Existing Akina report, wrapper, session/evidence files and key profile files are fingerprinted in `reports/p2/akagi/preparation/akina_retention.local.json`. They are not overwritten, copied into Akagi or used as Akagi runtime evidence. Preparation discovery and protected hashes are adjacent files. The source package matches P0; the new root remains absent.

Read-only preparation commands:

```powershell
.\tools\p2_akagi_native_baseline.ps1 -Phase Bootstrap -ValidateOnly
& 'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe' -NoProfile -File .\tools\p2_akagi_native_baseline.ps1 -Phase Bootstrap -ValidateOnly
python -m unittest discover -s tests -p test_p2_runtime.py -v
```

Bootstrap preflight passed under PowerShell 7 and Windows PowerShell 5; parser passed. Unapproved invocation was refused. Map read-only validation correctly stopped on absent reviewed-bootstrap evidence; it is **not claimed to have passed full Map preflight**. Six existing runtime-tool tests passed. The actual JSON evidence writer was checked with an empty screenshot list and produced `[]`, addressing the real absent-empty-manifest limitation in the Akina wrapper. Akina's completed script was not changed. No tests simulate game compatibility. Preparation results are in `reports/p2/akagi/preparation/verification.local.json`.

**Final preparation result: 17 integrity/preparation checks and 6 existing runtime-tool tests passed.** Recorded Akina evidence/key profile hashes and protected contents are unchanged. Akagi root, staged destination and both phase-session directories remain absent. Independent read-only script/report QA passed; no mutating mode was executed.

After either phase exits, the wrapper collects stable local logs/hashes, source/staged hashes as applicable, native launch/exit/context, protected before/after/diff, refreshed discovery and local screenshot copies/manifests. One collection failure may leave later closure work incomplete; the script reports that and preserves all available files. Missing evidence never means pass. Source ZIPs and generated captures remain outside Git/distribution.

Post-run review must recheck all original source hashes, normal protected contents, installation startup.ini, registry observation, targeted Steam LaunchOptions and Akina retention. The snapshot helper does not cover Steam LaunchOptions; read those app284160 values separately before asserting preservation. Only the already authorized identical-byte global version-INI timestamp bookkeeping is proposed outside isolated data. No settings restoration, deletion or automatic repair is performed.

## Proposed only — smallest P2.1 experiment after Akagi review

Refine this recommendation using the actual Akagi baseline; **no new level is built now**. First inspect the installed/official level and material-loading conventions needed for a tiny separate probe; do not guess an engine API or start a full-stage importer.

1. **One unchanged source road shape as a control.** Reference it through its original ZIP dependency with original material bindings and original `Visible Mesh Final` collision configuration. Verify actual binding/texture appearance, ground-model behavior as exposed and low-speed vehicle contact. Importing a whole scene, forest or controller is unnecessary for this control.
2. **One shape from each source simultaneously in one new level.** Candidate P1 source records are Akina `.../shapes/sm_akina_dry_road_00_0a4b6d79_01ad46b0.dae` and Akagi `.../content/ind/assets/course/akagi/sm_akagi_dry_road_00_6a158619_61066039.dae`. Preserve their metre scale, banking, mesh slots and collision mode. Use only documented rigid translations/yaw for an engineering test placement, with names/IDs unique to the probe; no artistic world layout or connector. Akina binds `MI_akina_dry_road_00`; the Akagi shape binds three original road slots `MI_akagi_dry_road_00/01/02`. These prefixed roads do **not** exercise all shared-name conflicts.
3. **One reachable real shared-name conflict as a separate next gate.** If the pair works, add a minimal asset chain using an actually differing shared definition such as `MI_mirror`, a common-car material or `rastMat`, chosen after inspecting that chain's exact dependencies. Establish which definition/material actually wins, independent of mesh-slot spelling. Evaluate explicit isolation/alias/loader scoping only against observed supported mechanisms; no silent material-slot rewrite or blind load-order solution.

The probe must record virtual shape/material/texture paths, actual material resolution, collision mode and contact, source hashes and load logs. Dedicated invisible colmesh chains must not silently replace the road's original visible-mesh collisions. P1's 35 shared scene names, 10 shared named persistent IDs, forest scoping and current-level/global controllers are separate full-stage integration constraints. Keep controllers out of the initial road-pair control, then design a distinct authorized controller/dependency test before claiming complete-stage coexistence. Do not discard checkpoint/ground-model relationships when later scaling up.

**Success means two source assets render and support verified contact simultaneously in one new level**, not merely that two ZIPs appear in a mod list. A material-control success is not a proof of complete-stage import. This bounded sequence tests dependency-based integration first while keeping original packages immutable. Failure should identify the next smallest isolation experiment, not trigger mesh modification.

The final world requirement remains **one continuous level**, both original stages preserved and eventually joined by uninterrupted physically drivable roads, with no map switching, teleportation or visible loading transition. The road-pair probe is a prerequisite, not the final architecture or an authorized connector. No scenery, terrain generation, connector or art-layout choice is included here.

## Approval boundary and phase stop

Request explicit approval for **two conditional user-operated native starts maximum**: create `akagi01` and run its empty bootstrap; only after reviewed success, copy exactly the pinned original Akagi ZIP into the observed `current/mods` and run its original-map baseline. Allow isolated game-created settings/caches/logs, source map Lua, human checks/local captures and the known identical-byte global INI timestamp bookkeeping. No Akina, normal-profile, registry, Steam-option, permission, security or installation edits. No retry on failure and no automatic phase transition. After Map closure, stop and present the Akagi results, comparison and refined P2.1 proposal; do not implement P2.1 under this approval.
