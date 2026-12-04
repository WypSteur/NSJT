# P2.0 — original Akina runtime baseline

Date: 2026-11-06, Europe/Paris. **Current status: one approved original-Akina session completed; map load and exit verified, driving/crash testing reported by the user.** Exact five-sample coverage, low-speed barrier behavior and effective ground models remain unverified. No agent-controlled game launch, source modification, Akagi test or integration work occurred. The single-start authorization is consumed.

## Observed — runtime result and compatibility assessment

The user approved **“Approve staging and one native Akina test”**, ran the reviewed wrapper outside Codex and reported **“everything is ok”**, then clarified **“driving and crashing.”** This supports a qualitative, user-observed driving/crash test with no reported functional problem. Speed, crash target, exact locations and separate steering/braking/barrier subchecks were not specified; no further session is inferred or requested.

| Runtime item | Evidence/result |
|---|---|
| Start / exit, CET | **2026-11-06 11:14:28 → 11:18:35**; native process PID 6660, exit **0** |
| Executable/renderer | **0.40.4.0.296339**, pinned executable, **D3D12** initialized |
| Effective userpath | Exact approved `C:\Users\WypSteur\BeamNG_P20R\probe01\current\` in runtime log |
| Original map | `/levels/gameproject_akina_day_dry/main.level.json` loaded and ended normally; only Akina level-load event recorded |
| Spawn selection evidence | Selector requested Akina `spawn_default`; no exact vehicle/sample position was captured |
| Vehicle | Logged model **`bx`**, configuration **`vehicles/bx/200bx_gtz_M.pc`**; no pickup assumption |
| Display/settings | Window **1280×720**, reported refresh **165 Hz** (not FPS); saved lighting High, mesh/shadows/terrain/textures Normal; no single overall preset inferred |
| Load timing | Engine log reports **18.597 s** for this level load. Cache state/other conditions are not standardized; not a repeatable performance benchmark |
| Human driving/crash result | User reports driving and crashing, overall OK; collision target/speed and sample correspondence Unknown |
| Screenshots/position evidence | No screenshot files or logged capture action found; no position-linked sample evidence |
| Installed mods | Exactly one active database entry/package: original Akina; no Akagi package |
| Steam/Cloud/listener | Steam not in use, Cloud inactive, command listener disabled; telemetry suppression arguments retained |

**Compatibility assessment — Observed:** the unchanged original Akina package loads, spawns a vehicle and supports user-reported driving/crash testing on this BeamNG 0.40.4 D3D12 setup, with normal process exit. This establishes operational compatibility for the observed session. It does **not** establish error-free logs, every material/object, calibrated friction, collision continuity throughout the stage, every endpoint, performance targets or future same-level coexistence.

## Observed issues and unverified physical effects

The runtime log has **29 E-severity lines and 39 W-severity lines**. These are log lines, not 68 distinct map defects; exit 0 and the user's assessment do not erase them.

| Diagnostic | Evidence and attribution | Practical conclusion |
|---|---|---|
| Deprecated controller API | Two `TorqueScriptLua.getVar` messages, plus two E-severity stack-header lines. Stack traces identify the map's `mainLevel.lua:196` and `:198`; read-only source member is actually lowercase `mainlevel.lua`, with those calls present | A real source-controller compatibility issue to retain. Loading continued. Lighting/shadow side effects remain Unknown; no controller edit performed |
| `ASPHALT` internal name collision | `TerrainMaterial::onAdd` warns that `ASPHALT` already exists during Akina load | Standalone runtime naming conflict, before Akagi coexistence. Winning definition/effective ground behavior Unknown; no renaming or mesh-slot edit |
| D3D12 allocation diagnostics | **25** `d3d12ma UNFREED ALLOCATION` lines during shutdown | Observed renderer/allocator diagnostics; unique cause, persistent leak and map attribution not proven. No repair, renderer change or repeat run |
| Cloud noise cache fallback | Missing generated `/temp/art/clouds/volCloudNoise_BC5_mips.dds` and detail cache; log explicitly falls back to procedural generation | A fallback warning, not proof of missing packaged scenery or broken sky |
| Other warnings | Four selector spawnpoint signature warnings, ten transient render-target lifetime warnings, slow-extension timings and inactive achievements | Preserve and compare in later controls; do not classify all as source-map defects or FPS measurements |

No specific visual defect, road fall-through, phantom barrier or collision discontinuity was reported by the user. Without screenshots and exact locations, the P1 `isRenderEnabled:false` visibility lead, road/dedicated-colmesh differences, full texture resolution and ground-model behavior are not individually resolved. No required road/texture dependency failure was identified in this log review; that is not exhaustive visual acceptance.

## Verified by test — session closure and preserved evidence

`reports/p2/akina/session01/` retains launch/exit, staging/closure, native identity/context, preserved bootstrap log/database, stable runtime log/summary/manifest, refreshed discovery and protected snapshots/diff. Runtime log SHA-256: **`add4dddf5aaf2f40e21b5225b619a069a20155bb033845de15d8b3771c145323`**. It is a fresh map-session log, distinct from the successful menu bootstrap.

The source ZIP SHA-256 matched the pinned original **before copying**; source and staged hashes matched **after copying, at closure and on read-only review**. All **13 original archives** were rehashed against P0 and remain byte-identical. Exactly one Akina mod is active. The successful original bootstrap evidence remains preserved.

Normal protected file set and content hashes are unchanged across the map session. Only the permitted global BeamNG version-INI modification timestamp changed; its size/hash remain identical. Registry observation and installation startup.ini are unchanged. Targeted current app284160 Steam entries contain no LaunchOptions, consistent with the earlier observed values; full Steam/account-file identity and unrelated configuration are not certified. No restoration/deletion/repair occurred.

**Twenty post-run evidence/integrity checks passed**, recorded in `reports/p2/akina/postrun/verification.local.json`; original archive hashes and targeted Steam reads are adjacent records. Passing these checks establishes the specified evidence/integrity facts, not complete physical acceptance. Independent read-only QA corroborated map loading, exit 0, hashes, mod isolation and diagnostic counts.

No screenshots manifest was produced and the profile/evidence have no capture files. This wrapper's absent empty screenshot output is an evidence-collection limitation, not proof of screenshot verification. No screenshots are invented or reconstructed. All existing raw session records are retained; no script or original package was changed to hide the diagnostics.

## Observed — scope and proven foundation

Reuse the successful P2.0R environment, not the earlier failed AppData roots:

| Item | Exact prepared value |
|---|---|
| Executable | `D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe` |
| Version | `0.40.4.0.296339` |
| Executable SHA-256 | `fff6bde231d4d676c3e7d94ef0341e66c91d608b8a83104562fefb44ad12e19f` |
| Native working directory | `D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64` |
| Session userpath argument | `C:\Users\WypSteur\BeamNG_P20R\probe01` |
| Observed effective userpath | `C:\Users\WypSteur\BeamNG_P20R\probe01\current` |
| Source ZIP | `C:\Users\WypSteur\Desktop\Not so Japan Toge\Initial D The Arcade Map Ports\gameproject_akina_day_dry.zip` |
| Source size | 300,953,102 bytes |
| Source SHA-256 | `77c4c49f70443f873c80d9c72af1a91ca44df4eca89817fd18d6e6d4d27d4b4e` |
| Staged ZIP | `C:\Users\WypSteur\BeamNG_P20R\probe01\current\mods\gameproject_akina_day_dry.zip` |
| Renderer | Defaults retained; D3D12 observed in both bootstrap and map session |
| Other content | At preparation: empty mod database, no overrides/running process. At closure: exactly one active Akina mod and no game process |

Source `levels/gameproject_akina_day_dry/info.json` names the map **Mount Akina, Japan** and its default spawn **Yaseone Pass Bus Stop** (`spawn_default`). A second original spawn is **Shibukawa Municipal Tokutomiroka Memorial Literary Hall Parking Lot** (`spawn_parking`). These are source metadata, not yet verified selector labels. Rights remain Unknown, private local experimentation only.

The successful bootstrap reached the menu and exited 0 with the exact isolated path, inactive Steam Cloud, disabled telemetry and command listener. Its log SHA-256 is `22b10cb50c5c0ef45c7daf9bb3649458937116fe293dec202f93e4018b10162e`. The earlier startup failure cause is outside this baseline's scope and is not being reinvestigated.

## Verified by test — retained evidence and preparation

- Original successful evidence: `reports/p20r/evidence/isolated-probe01/`, including native launch/exit/context/identity and stable game log.
- Original protected snapshots: `reports/p20r/protected_before_native_probe.local.json`, `protected_after_native_probe.local.json`; only the permitted identical-byte global INI timestamp changed during that bootstrap.
- Additional stable bootstrap copy before staging: `reports/p2/akina/preparation/bootstrap_preserved/`.
- Refreshed preparation discovery and protected snapshot: `reports/p2/akina/preparation/discovery.local.json`, `protected.local.json`.
- Exact plan, pinned hashes and one-start limit: `reports/p2/akina/plan.local.json`.
- Five source-supported sample records, all runtime fields initially Not run/Unknown: `reports/p2/akina/observations.local.json`.

The source ZIP hash matches P0. The original archive has not been extracted, rewritten or repacked. Existing bootstrap evidence and original snapshots are retained; their successful menu result is not relabelled as an Akina map result.

## Reference — performed approved-scope actions, authorization consumed

The human-operated wrapper is `tools/p2_akina_native_baseline.ps1`. It requires both explicit `-Approved` and approval recorded in the local plan. **Do not run its mutating mode before approval.** It must be run in ordinary, non-elevated Windows PowerShell outside Codex. Read-only `-ValidateOnly` does not stage or launch.

The script checks the native final paths, executable/source hashes, original bootstrap-log hash, absence of a running game, empty mod database, no foreign/unpacked mods, no level overrides, no staged destination and no previous session record. It refuses reused destinations or session records. It saves a fresh protected snapshot and a bootstrap-log/database copy before staging; changed protected contents since preparation stop the script before the copy.

The exact staging operation, with overwrite prohibited, is:

```powershell
[System.IO.File]::Copy(
    'C:\Users\WypSteur\Desktop\Not so Japan Toge\Initial D The Arcade Map Ports\gameproject_akina_day_dry.zip',
    'C:\Users\WypSteur\BeamNG_P20R\probe01\current\mods\gameproject_akina_day_dry.zip',
    $false
)
```

Before any start, source and staged SHA-256 must both equal the pinned value above. Only this ZIP may be present; no mod database, meshes, materials, controllers or package members are edited by the wrapper. The game may update its isolated mod database and generate local caches/settings/logs as normal. Source-provided map Lua executes during normal map loading; this is part of the requested original-map test, not an added script/API injection.

The exact game argument array is unchanged from the successful probe:

```text
-userpath C:\Users\WypSteur\BeamNG_P20R\probe01 -nosteam -notelemetry -nosubmitcrashreport -nocmdlistener
```

One `Start-Process` uses the pinned executable, explicit Bin64 working directory, Normal window style and those arguments. There is no `-level`, `-vehicle`, `-gfx`, `-windowed`, Lua/API injection or automatic map selection. D3D12 defaults remain in effect unless the runtime reports otherwise. The wrapper waits for the one process, records its actual exit status, then collects evidence. Null exit code remains Unknown, never converted to 0.

After approval, run this **once** in native PowerShell:

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p2_akina_native_baseline.ps1' -Approved
```

If the script is blocked or stops, retain all files and report its exact message. Do not alter execution/security policies, overwrite a staged ZIP, remove the session marker or rerun it.

## Proposed — human-operated inspection during this one session

1. At the menu, open Freeroam and choose **Mount Akina, Japan**, preferably the default **Yaseone Pass Bus Stop** spawn. If the map is missing, fails to load or crashes, stop and preserve evidence; do not reload/restart or repair. Do not choose another third-party map.
2. Record whether loading completes, the actual spawn, stock vehicle/configuration, controller, graphics preset/resolution and time/weather. Prefer a stock pickup through the existing vehicle selector; record the actual vehicle rather than assuming a requested/default configuration was used. No traffic or VR for this first baseline.
3. Inspect road/markings/shoulders, textures, sky, trees, ground/scenery and distant background. Note missing-material colors, invisible objects, transparent/black surfaces and obvious dependency symptoms. Capture a wide scene and a road/tire close view where possible.
4. At a safe road section, inspect stationary tire contact, slow roll, steering and gentle braking. Test nearby barriers/shoulders at low speed. Report pass-through, hovering, falling, jolts or phantom collision with the location and vehicle; do not infer friction coefficients.
5. Drive toward the five source sample zones where practical. Record which zones were actually reached and how their location was identified. Do not claim exact sample coverage from route progress alone. No guessed teleport API or world-editor edits are introduced. If a sample is inaccessible or unlocated, leave it Unknown/Not run and give the reason.
6. Save local screenshots using the in-game local capture action where practical, then quit normally. In this installed keyboard map, **Ctrl+P** is `doScreenShot`; its action calls the local screenshot function. **Alt+O** is the separate publish action and is not part of this test. No online upload or support submission is requested. Default binding evidence: installed `settings/inputmaps/keyboard.json:56` and `lua/ge/extensions/core/input/actions/general.json:8`.

Human confirmation, screenshot/video and position references support physical observations. Logs alone cannot verify tire contact, barrier collision, texture correctness or artistic quality. An image does not establish numeric friction or complete road coverage.

## Unknown — per-sample verification table after the session

Source XYZ are metres in the reconstructed stage scene, with no fictional-world placement. Road triangles support these static points; AI paths only nominated intermediate zones.

| Sample | Source XYZ | Static support/prediction | Location matched | Rendering | Wheel contact / steer-brake | Barrier / seams | Evidence |
|---|---|---|---|---|---|---|---|
| Upper terminal, ai-start | `[39.659,33.410,1130.000]` | Primary road `MI_akina_dry_road_00`; terminal candidate, not an approved connector | Unknown | Unknown at this point | Unknown at this point | Unknown | No position-linked evidence |
| 25% zone | `[425.889,1042.011,1046.490]` | Source primary-road triangle | Unknown | Unknown at this point | Unknown at this point | Unknown | No position-linked evidence |
| 50% zone | `[707.577,1537.846,906.357]` | Additional asphalt-labelled `MI_akina_dry_roadother_00` triangle | Unknown | Unknown at this point | Unknown at this point | Unknown | No position-linked evidence |
| 75% zone | `[1099.647,2182.368,783.504]` | Source primary-road triangle | Unknown | Unknown at this point | Unknown at this point | Unknown | No position-linked evidence |
| Lower terminal, ai-end | `[2073.325,2126.140,668.017]` | Primary road `MI_akina_dry_road_00`; terminal candidate | Unknown | Unknown at this point | Unknown at this point | Unknown | No position-linked evidence |

Detailed source references are retained in `observations.local.json`; full P1 geometry in `reports/p1/pilot_geometry_catalog.json`. Static location previews: `reports/p1/previews/gameproject_akina_day_dry.png` and `gameproject_akina_day_dry_endpoints.png`. Do not move source geometry to make a candidate match.

## Reference — static P1 leads and their remaining limits

The engine result and identified issues are recorded above. The following P1 leads remain to be correlated with detailed visual/physical evidence; the user's overall driving/crash report does not individually validate them.

P1 inspection leads to compare, not runtime defects:

- Source TSStatic records have `isRenderEnabled:false`; actual visibility remains to be observed.
- Dedicated colmesh and road visible-mesh collision extents differ; correct road contact and barrier continuity need actual checks.
- Asphalt slot/groundType associations are static; effective runtime ground models and friction remain Unknown unless verified tooling/UI exposes them.
- Case-only references and PNG-to-DDS candidates resolved statically; the engine's texture/path resolution needs runtime evidence.
- Shared Akina/Akagi material names concern a later coexistence experiment, not an already observed standalone-map conflict. No material renaming or slot editing is authorized here.
- No explicit checkpoint class was identified statically; do not infer loss/preservation of race behavior from this Freeroam contact test. Warped satellite quads have an engine triangulation uncertainty unrelated to proven road support.

Record new symptoms with evidence and distinguish Observed pass, Observed issue, Not run and Unknown. Assess compatibility only to the scope actually observed; menu/map loading success is not complete physical validation.

## Reference — collection procedure and stop conditions

The wrapper wrote `reports/p2/akina/session01/` with launch/exit/identity/context, staging and closure hashes, preserved bootstrap, current runtime log/summary/manifests and protected records. No screenshot copies were available. Runtime logs remain private local evidence. Source images/textures/geometry are not extracted into evidence or Git.

The collector is reused from the existing tested `p2_runtime.py`. It records source stability/copy hashes. A retained old log after failed startup is not a fresh map log. One collection failure may leave later closure steps incomplete; the wrapper reports this and retains everything for read-only follow-up. Never infer acceptance from a missing record.

Closure must confirm:

- Actual effective userpath under the approved `probe01/current`, exact game version/renderer, stage-level load event and actual exit code.
- Source/staged ZIP hash equality before/after; recheck originals against their P0 hashes after the session.
- Only Akina was installed/enabled as a third-party map; identify any unexpected package/path in logs or mod database.
- Normal-profile contents, startup.ini and registry/Steam options preserved. Only the already observed identical-byte global version-INI timestamp rewrite is permitted outside isolated data. Stop on any unexpected protected change; no automatic restore or retry.
- Actual human observations and evidence populate only samples reached. Vehicle contact, barrier behavior, effective ground model and performance remain Unknown where unobserved/unmeasured.

No second start is authorized, even if the map is absent, loading fails, evidence is incomplete or the process exits 0. Do not delete caches or stage another package to work around a failure.

The protected snapshot helper does not include Steam LaunchOptions. Closure must separately repeat the targeted app284160 configuration read used in P2.0R before claiming those options unchanged; an unchecked value remains Unknown. Neither wrapper nor preparation edits Steam configuration.

## Verified by test — historical preparation commands and results

```powershell
.\tools\p2_akina_native_baseline.ps1 -ValidateOnly
& 'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe' -NoProfile -File .\tools\p2_akina_native_baseline.ps1 -ValidateOnly
python -m unittest discover -s tests -p test_p2_runtime.py -v
```

Read-only preflight passed under PowerShell 7 and Windows PowerShell 5; parser validation passed. Existing runtime-tool tests and preparation integrity results are recorded in `reports/p2/akina/preparation/verification.local.json`. No new tests simulate a map result; no mutating script mode is executed during preparation. Independent read-only script QA found no blocking defect, with the incomplete-collection/null-exit limitations recorded above.

Preparation result: **6 existing runtime-tool tests and 13 preparation checks passed**. An actual invocation without `-Approved` was refused before staging/launch. The destination ZIP and session directory remain absent, the source hash matches P0, the bootstrap log is unchanged and the protected snapshot is unchanged during preparation. These are preparation results only.

That paragraph records the pre-approval state; the ZIP and session now exist. **Do not rerun the launch wrapper or its fresh-state validation to reproduce this finished session.** Read-only post-run comparisons are reproducible from the retained records:

```powershell
python tools/p2_runtime.py compare reports/p2/akina/session01/bootstrap_preserved/beamng.log.summary.json reports/p2/akina/session01/runtime/beamng.log.summary.json --output reports/p2/akina/postrun/bootstrap_vs_map_log_comparison.local.json
python tools/p2_runtime.py compare-protected reports/p2/akina/session01/protected_before.local.json reports/p2/akina/session01/protected_after.local.json --output reports/p2/akina/postrun/repeated_protected_diff.local.json
Get-FileHash -Algorithm SHA256 -LiteralPath 'C:\Users\WypSteur\Desktop\Not so Japan Toge\Initial D The Arcade Map Ports\gameproject_akina_day_dry.zip', 'C:\Users\WypSteur\BeamNG_P20R\probe01\current\mods\gameproject_akina_day_dry.zip'
```

Both comparison commands were run after the test. Normal/control contents match; the global INI's metadata-only change is retained. Log comparison reports diagnostic leads, never a physical pass/fail. Full source/archive closure evidence and the twenty stated checks are in `postrun/verification.local.json` and `archive_integrity.local.json`.

## Proposed — Akagi follow-up and eventual continuous world

This report closes the single authorized Akina session and stops before Akagi. The next Akagi baseline should use a **separate non-AppData native profile**, proposed `C:\Users\WypSteur\BeamNG_P20R\akagi01`, the same pinned executable/Bin64/default renderer/suppression flags, its own isolated bootstrap confirmation, then one original hash-verified Akagi package. Prepare separate samples/logs/screenshots and protected comparisons, and compare the controller/ASPHALT/renderer diagnostics with Akina. Plan at most two separately approved starts (empty bootstrap, then source-map baseline), with failure stops and no blind retry. No Akagi profile, staging or launch is authorized or performed by this Akina request.

The eventual acceptance target remains both stages coexisting in **one level**, joined by physically continuous roads with no map switch or visible loading transition. Separate original-stage baselines are controls for that later engineering work; they are not the intended final world. No connector, combined level, procedural scenery, stage geometry/material/collision/controller edit or artistic placement decision belongs to this baseline.

## Approval boundary — session complete

The explicitly approved copy and one native start are complete; no launch budget remains. Preserve the staged package/evidence and original archives. Do not rerun the fresh-session wrapper, remove its guard or stage Akagi into this profile. Any further Akina session or separate Akagi work needs its own reviewed scope/authorization. No connector, combined level or procedural scenery was built.
