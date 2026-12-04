# P2.1 — first same-level road-chain probe

**Final runtime outcome, 2026-11-07:** approved 0.40.5 Bootstrap, Control and Pair tests completed. Pair passed within scope: both patches in one loaded level, seven actual materials resolved in both snapshots, user-confirmed support/driving/steering/braking on both, exit0 and30 final evidence checks. See `P2_1_PAIR_RESULT.md` for logs/captures/integrity, limitations, a statically reachable shared-material challenge and full-stage proposal. All start budgets are consumed; phase stopped. Earlier preparation statements below are historical. No connector, shared-material runtime challenge or full-stage integration is built.

2026-11-06. **Current status: Akina Control completed on0.40.4 with observed road/material/contact success; Pair has not run and remains unauthorized.** The first requested runtime scope is one empty isolation bootstrap, followed only after evidence review by one Akina-only control. Pair and shared-conflict tests remain separately gated. No connector or final world layout is built.

## Updated runtime preparation — approval pending

The user closed the external game. A separate 0.40.5 scope is now prepared in `P2_1_RUNTIME_0405.md`: fresh `probe0405_01`, empty bootstrap, corrected same-version Akina Control, then conditional road Pair. All authorization flags remain false; no profile/staging/launch has occurred. Seventy-seven tests and independent QA pass. The old0.40.4 pins/profile/session are retained, and the historical outcome below remains valid.

## Current outcome — successful control, later runtime drift

See `P2_1_CONTROL_RESULT.md` for the executed Control result: exit0, five captures, actual three-material/13-texture resolution and user-confirmed support/steering/braking. Twenty-four session evidence checks passed. Generated spawn orientation needs correction; unstaged release03 contains that candidate fix, early/settled diagnostics and a selector card, with 71 passing static tests.

Current discovery now shows installed0.40.5 and other running BeamNG processes, plus normal-profile changes after the frozen0.40.4 closure. The successful session and later environment are recorded separately. Original pins/snapshots are retained; no automatic rebase, rollback or further launch. **Both approved starts are consumed; do not rerun Bootstrap or Control.** A fresh stable version-specific runtime scope is required before Pair approval. Preparation procedures/results below are historical, not new launch instructions.

## Historical — empty bootstrap complete

The approved native bootstrap ran **13:13:54–13:15:03 CET**, PID **23356**, exit **0**. The log confirms **0.40.4 / D3D12**, exact effective `C:\Users\WypSteur\BeamNG_P21\probe01\current\`, main menu, inactive Steam/cloud and disabled command listener. The level selector was browsed, but no level load occurred. Mods are empty, with no level overrides. No road runtime claim follows from this bootstrap.

**Twenty evidence/integrity checks passed** in `reports/p21/bootstrap_review/verification.local.json`. All 13 source archives and 122 completed-baseline fingerprints match; protected contents/registry observations match, with only the permitted identical-byte global INI timestamp change. Frozen log SHA-256: `da6769f334f8543029c398d4cf158efd810fd60e73d89e958dff93370cd3494c`; source/copy/current hashes match. Log summary has 0 E and 2 W lines (UI signature and swapchain extent), not map diagnostics.

The log includes a standalone non-UTF-8 byte in native text. The original strict evidence decoder stopped before enabling Control. Its read-only decoding now tolerates such text, matching the existing P2 collector, without changing raw bytes. **All 14 P2.1 regression tests passed** after this narrow tool fix; executable, native wrapper, arguments and generated packages are unchanged. Control read-only preflight passed. At that checkpoint Bootstrap's budget was consumed and one conditional Control start remained; that Control has now completed and its budget is also consumed. Pair remains disabled. Do not rerun Bootstrap. The preparation results below are retained historical evidence.

## Observed — minimum meaningful road chains

Independent geometry and installed-engine investigations are preserved in `reports/p21/research/road_chain.md`, `road_chain.json` and `conventions.md`. ZIPs were read in memory. The minimal selection is **two shapes per pilot**, not one road DAE assumed to provide the entire visual/physical chain.

| Pilot / shape suffix | Exported JSONL line | Triangles | Original collisionType | Original rendering field |
|---|---:|---:|---|---|
| Akina `sm_akina_dry_road_00_0a4b6d79_01ad46b0.dae` | 673 | 40 | `Visible Mesh Final` | `isRenderEnabled:false` |
| Akina `sm_akina_dry_roadline_00_579f59ef_516383a2.dae` | 733 | 120 | `None` | false |
| Akagi `sm_akagi_dry_road_00_6a158619_61066039.dae` | 1084 | 816 | `Visible Mesh Final` | false |
| Akagi `sm_akagi_dry_roadlinea_00_4d4fb694_1d232bd6.dae` | 1144 | 683 | `Visible Mesh Final` | false |

Full source scene paths are each `levels/<stage>/main/missiongroup/exported/items.level.json`. Akina shapes are under `levels/gameproject_akina_day_dry/art/gameproject/shapes/`; Akagi shapes under `levels/gameproject_akagi/art/gameproject/content/ind/assets/course/akagi/`. Exact source records, original case-sensitive spellings, member hashes and references are in each build manifest.

All four selected DAEs use metre/Z_UP coordinates and normal geometry instances, with identity internal and source scene transforms. No separate visible-road instance was found in forest placement data. All source TSStatics serialize the false rendering flag, including scenery seen in accepted original-map captures. **Unknown:** how the actual engine interprets that field in these source scenes. The first probe preserves it. No render-enabled duplicate or automatic visibility correction is included. If invisible, stop; a separately labeled generated rendering diagnostic would need a new reviewed scope.

The markings relationship matters physically. At one independently inspected Akagi anchor the collidable marking is approximately **9.808 mm above** the roadway. At Akina's inspected anchor the noncolliding marking is **10 mm above** it. Those are static triangle separations, not wheel-contact measurements. Both shapes receive the same rigid placement, preserving their original separation. Separate whole-stage colmesh AABBs are disjoint from these selected patches; adding them would not replace the local road collision test.

## Observed / implemented — explicit dependencies and materials

**Option A for geometry/textures:** unchanged original ZIPs provide all DAE/texture bytes. A deliberately generated current-level **material metadata bridge** contains only the original selected definitions, byte-equivalent as parsed JSON values: names, `mapTo`, stages, texture references, ground types and unknown fields are retained. This bridge is derived private metadata, excluded from Git. It is not a claim that foreign-level packages automatically register their materials.

Installed `lua/ge/server/server.lua:199–214` scans the active level for material files before loading objects. Therefore the probe's `art/road_subset.materials.json` uses that observed convention, with no speculative material-registration API. Selected definitions originate in each source's `art/gameproject/unrealengine.materials.json`.

| Chain | Material definitions | Distinct compiled texture candidates | Ground relationships retained |
|---|---:|---:|---|
| Akina | 3 | 13 DDS | road `ASPHALT_OLD`; both marking slots omit groundType |
| Akagi | 4 | 17 DDS | road00/02 `ASPHALT_OLD`, road01 `CONCRETE`; marking omits groundType |

Original mixed-case PNG references remain unchanged; same-stem DDS payloads are recorded with hashes as compiled candidates. Runtime inspection checks both original and compiled availability. A false PNG existence result alone is not classified as a missing texture. Installed common groundmodel definitions include ASPHALT_OLD and a concrete alias. Neither ZIP supplies custom groundmodel files. Effective tire-selected material/model remains Unknown, particularly for Akagi's overlapping collidable marking.

Neither original startup hook calls the dry/wet writer; weather/editor hooks can change state later. The probe does not import those controllers or simulate weather. This retains selected serialized material relationships while leaving complete controller/physical equivalence unproven. Do not activate the editor/weather controls during the first baseline.

## Implemented — private minimal level and placements

Generator: `tools/p21_probe.py`. Reviewed candidate build: **`build/p21/release02/`**. Both variants use internal level name **`japan_p21_probe`**, with distinct packages; they must never be active simultaneously.

```text
build/p21/release02/{control,pair}/
  manifest.json                    # dependencies, original records, transforms, hashes
  files.sha256.json                # complete file ledger
  levels/japan_p21_probe/
    info.json
    mainLevel.lua                  # generated read-only diagnostics
    art/road_subset.materials.json  # exact selected source definitions
    main/items.level.json
    main/MissionGroup/items.level.json
    main/MissionGroup/p21_roads/items.level.json
    main/MissionGroup/PlayerDropPoints/items.level.json
    main/MissionGroup/p21_environment/items.level.json
```

Control has **2 TSStatics / 3 materials / 1 spawn**; pair has **4 / 7 / 2**. No DAE, texture, cdae, terrain, ground plane, water, forest, AI road or source controller is copied into either package. Eight generated level files are packaged per variant; manifests stay outside the runtime mod. All generated scene/material metadata and installed template excerpts remain in ignored `build/` and `reports/`.

Installed template metadata supplies only one LevelInfo and one ScatterSky record, with selected fog/visibility changes for diagnostic clarity. Terrain, support floors, clouds, scenery and duplicate legacy template branches are excluded. Engine-required names `MissionGroup`, `PlayerDropPoints` and `theLevelInfo` are retained; other objects are prefixed `p21_`, and every persistent ID is deterministic and unique within the level. Scene files follow the installed NDJSON hierarchy, also documented by the [official items format](https://documentation.beamng.com/modding/levels/level_formats/items/). Collision fields follow the [official TSStatic reference](https://documentation.beamng.com/modding/levels/level_classes/tsstatic/); runtime behavior is still unverified.

Both the road and markings use the same translation, identity rotation (**yaw 0°**) and **scale 1**. Values below are rounded for reading; manifest arrays are authoritative.

| Chain | Translation XYZ, metres | Road bounds after placement | Proposed spawn XYZ |
|---|---|---|---|
| Akina, both variants | `[-67.918820,-59.971120,-1100.020000]` | `[-33.013,-31.187,29.980]` → `[29.310,27.276,30.000]` | `[0,0,31.5]` |
| Akagi, pair only | `[-1929.155620,-1904.266667,-433.647400]` | `[54.424,-68.977,24.800]` → `[72.024,67.763,36.399]` | `[63.615047,0,31.5]` |

Combined road/marking X bounds have a **25 m empty gap**. No support floor exists anywhere beneath the patches: falling cannot be disguised by template collision. Road support anchors are original-triangle centroids, not AI-only coordinates. Proposed spawn clearance is 1.5 m; this is a chosen test parameter, not verified safe settling. Spawn yaw uses geometry PCA and the installed vehicle/spawn correction. The nine-value serialization convention and actual vehicle heading require first-frame verification; generated diagnostics log position/forward. Misaligned, falling or inaccessible initial placement is a stop condition, not an automatic corrective teleport or scene edit.

![Static road-chain placement preview](<C:/Users/WypSteur/Desktop/Not so Japan Toge/beamng-japan-codex-starter/reports/p21/previews/placements.png>)

## Proposed — material/contact evidence and runtime gates

The generated `mainLevel.lua` performs one guarded inspection after mission start: actual object render flag, collision mode, material names, resolved Material definition filename, `mapTo`, groundType, auto-generated status and per-layer texture paths/existence. It also logs the vehicle pose under `P21_PROBE`. Methods have installed 0.40.4 callsites recorded in `conventions.md`; callback execution in this new level is unverified. `pcall` errors become explicit diagnostic fields. No mesh, material, controller, physics or vehicle state is changed by this script.

| Check | Evidence needed before accepting a variant |
|---|---|
| Isolation/lifecycle | Correct effective userpath and D3D12; requested probe level loaded/ended; exit 0; expected mod database; no source-level switch |
| Rendering | Human road/markings screenshots; no missing-material colors or obviously absent road; actual visibility interpretation recorded |
| Material resolution | Runtime object material list plus non-auto-generated Material identity, expected generated definition file, unchanged mapTo/texture fields, compiled/original availability and visual appearance. Slot spelling alone never passes |
| Collision | Runtime source settings; human vehicle settling/support on selected roadway, rolling, gentle steering and braking; no floor underneath; exact observed issues retained |
| Ground models | Runtime material groundType where exposed; no inferred friction coefficient or wheel-selected groundmodel from a screenshot |
| Logs | Preserve full log and one-shot diagnostics; compare with empty bootstrap and original-map baselines. Separate map/controller failures from D3D12 shutdown diagnostics |
| Integrity | All 13 originals, staged packages, protected normal-profile controls and 122 retained completed-baseline fingerprints; only identical-byte global version-INI timestamp bookkeeping allowed |

Test control first: Freeroam → **P2.1 Road Probe - control**, Akina road patch. Check initial alignment/settling before moving. Keep the same vehicle configuration for later pair comparison and record its actual identity. Use only a short central section; stop before open ends. Capture a wide view, wheel/road side view and markings with **Ctrl+P**, then quit. Do not infer controlled barrier contact: no barrier is included. No changes to renderer, weather, editor scene or graphics settings are needed. On missing level, invisible road, falling, texture/diagnostic failure or crash, stop and preserve evidence; no reload/retry.

**Pair remains gated:** after control's log/integrity and human rendering/material/contact review pass, obtain separate Pair staging/launch approval. The wrapper then archives the hash-pinned generated control ZIP outside active mods, retains the original Akina dependency, adds unchanged Akagi plus the pair metadata ZIP and makes at most one start. It never stages Pair automatically. Both road chains must be visible together in one loaded mission. For contact on both separated patches, a future pair approval must explicitly include human test-fixture repositioning using the documented free-camera/F7 operation, without reloading the level; it is not a travel connection. The [official vehicle-placement instructions](https://documentation.beamng.com/tutorials/features_showcase/teleport_vehicle/) and installed `lua/ge/server/commands.lua:82–96` establish that operation. Until approved and observed, second-patch contact is Unknown. The final world still requires uninterrupted physically drivable roads with **no teleportation, switching or loading transition**.

## Prepared — exact first runtime approval scope

**Historical preparation scope:** both Bootstrap and Control below have now occurred; their commands must not be repeated. Local plan: `reports/p21/runtime/plan.local.json`; wrapper: `tools/p21_native_probe.ps1`. The user approved “Approve bootstrap and conditional Akina control.” The two approved starts are now consumed; Bootstrap and Control authorization flags are disabled, and Pair authorization remains false with zero budget. New root is **`C:\Users\WypSteur\BeamNG_P21\probe01`**, separate from both completed profiles and normal data. Its `current` child is expected, never assumed accepted before bootstrap review.

Requested first scope is **two conditional, user-operated native starts outside Codex**:

1. Create only the new P2.1 root and run one **empty bootstrap** to the main menu; quit. Review exit 0, actual isolated `current` path, default D3D12, empty mods, no level loaded and protected/source integrity before enabling Control. Failure ends the experiment.
2. Only after that review, copy the original Akina ZIP and pinned control metadata package without overwriting, compare hashes, then run one Akina-only probe session for the human checks above. No Akagi staging, Pair, shared-conflict variant or retry is included.

Executable: `D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe`; working directory: its **Bin64** directory; SHA-256 **`fff6bde231d4d676c3e7d94ef0341e66c91d608b8a83104562fefb44ad12e19f`**. Both starts use exactly:

```text
-userpath C:\Users\WypSteur\BeamNG_P21\probe01 -nosteam -notelemetry -nosubmitcrashreport -nocmdlistener
```

No renderer/window/level/API launch override. Native commands, **only after recorded approval**, with a mandatory review between them:

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p21_native_probe.ps1' -Phase Bootstrap -Approved
# STOP for coordinator evidence review. Control refuses an unreviewed bootstrap.
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p21_native_probe.ps1' -Phase Control -Approved
```

Exact Control staging uses no-overwrite `[System.IO.File]::Copy(source,destination,$false)` for these two files only:

| Source | Destination under confirmed `current/mods` | SHA-256 |
|---|---|---|
| Original source directory `gameproject_akina_day_dry.zip` | `gameproject_akina_day_dry.zip` | `77c4c49f70443f873c80d9c72af1a91ca44df4eca89817fd18d6e6d4d27d4b4e` |
| `reports/p21/runtime/japan_p21_probe_control.zip` | `japan_p21_probe_control.zip` | `44787419520094e542c0aa352aff2b26d7104788179fc8ba95a2ed0b548ba672` |

Allow isolated game-authored settings/caches/mod database/logs, the generated read-only diagnostic Lua, local screenshot copies and identical-byte global version-INI timestamp bookkeeping. No original controller is intentionally loaded in the probe. No normal-profile/installation/Steam-option/registry/security/permission edit, repair, deletion or cache clearing is authorized. Root, package, executable, wrapper, previous-log and completed-baseline fingerprints are guarded; a phase session directory prevents reuse. Evidence collection steps fail independently so one failed collector does not suppress other closure records. An integrity collection error exits unsuccessfully after saving evidence.

## Verified by test — reproducibility and static results

**68 tests passed** (`11.531 s`), including **13 P2.1 tests** with actual local source/template data. They verify deterministic builds, original material equality, texture candidates, source triangle support, actual scene/spawn consistency, rejection of extra files/support floors/collision or material rewrites and no-overwrite packaging. Source-specific tests explicitly skip if private inputs are absent; no game compatibility is simulated.

Static results are recorded in `reports/p21/verification.local.json`. Independent QA also passed all 68 tests and reviewed the final report/plan/packages. Framework dependency observations, including installed sky gradients, named cubemap/moon definitions and case-folded flare/night candidates, are in `reports/p21/preparation/framework_dependencies.local.json`; runtime environment resolution remains unverified. At the preparation checkpoint all 13 original archives and 122 retained completed-baseline fingerprints passed the read-only check; no runtime profile or game process existed then. The completed Control and current external process/version observations supersede that historical state.

```powershell
python -m unittest discover -s tests -v
python tools/p21_probe.py verify build/p21/release02
python tools/p21_runtime.py preflight reports/p21/runtime/plan.local.json Bootstrap
.\tools\p21_native_probe.ps1 -Phase Bootstrap -ValidateOnly
```

PowerShell parser, native PowerShell 7 and Windows PowerShell 5 read-only Bootstrap validation passed. An unapproved invocation was refused before action. Control validation correctly refused the absent bootstrap review. At that preparation checkpoint the new runtime root and all runtime session directories were absent; preparation itself started no BeamNG process. Bootstrap and Control were subsequently user-operated as documented above.

For a fresh build location (existing outputs are intentionally refused):

```powershell
python tools/p21_probe.py build --sources '..\Initial D The Arcade Map Ports' --template 'D:\SteamLibrary\steamapps\common\BeamNG.drive\content\levels\template.zip' --output build/p21/reproduction01
python tools/p21_preview.py --build build/p21/reproduction01 --sources '..\Initial D The Arcade Map Ports' --output reports/p21/previews/reproduction01.png
```

Plan/package preparation is likewise reproducible with `p21_runtime.py prepare --discovery <fresh-discovery.json> --build <fresh-build> --sources <original-directory> --output <fresh-report-directory>`. It creates report metadata/packages only, never user data. Current evidence is retained rather than regenerated over the approved candidate.

## Integration-readiness verdict and subsequent gates

**Verified by static tests:** two bounded road/marking chains and their exact material subset are implemented, source references resolve to original geometry/texture candidates, placements are rigid and isolated, and staged/runtime actions are guarded. **Observed for the executed 0.40.4 Akina control:** new level load/exit, visible road/markings despite reported false render flags, three actual material definitions with 13 available texture candidates, and user-confirmed support/steering/braking. **Unknown:** pair coexistence, revised spawn alignment, exact native rendering-flag semantics, friction/contact coverage and compatibility with the subsequently installed0.40.5 build. Further runtime testing is blocked pending a fresh stable version-specific scope and approval.

After pair acceptance, inspect one **actually reachable** differing shared material chain (`MI_mirror`, `MI_Comn_car_A_00` or `rastMat`). Record exact asset/material/texture reachability and winning definitions. Shared-conflict testing has its own approval gate; prefixed road slots do not exercise it. Do not fix conflicts by load-order assumptions or source-slot edits. Supported explicit scoping/remapping is evaluated only if evidence requires it.

Then propose full-stage coexistence in one new level: preserve full rigid stage geometry, original collision/marking/ground/checkpoint relationships; namespace 35 shared scene names and 10 shared named IDs in generated metadata; investigate forest data discovery/placement and collision ownership; review controller assumptions about current-level paths/global objects and preserve their behavior through a separately tested design. Choose one technical owner for terrain, sky, environment and groundmodels rather than loading competing full-level owners. Resolve material namespaces before importing broad art trees. Measure load time, memory/VRAM and representative frametimes against repeatable original baselines without promising VR/traffic targets. This future test needs no artistic connector yet and cannot be inferred from two patches.

**Current boundary:** Bootstrap and Control are complete; all approved start budgets are consumed. Pair remains unauthorized and blocked by the subsequent runtime-version/protected-reference drift. Do not run the historical commands again. Source archives and completed baseline profiles remain unchanged; the original Akina ZIP and release02 control package remain in the approved isolated profile. No Pair assets were staged, and no full-stage coexistence scene, connector, settlement or generated terrain was built.
