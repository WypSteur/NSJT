# Observed — P0 source audit, 2026-11-05

P0 only. Read `AGENTS.md`, `ROADMAP.md`, all four `docs/*.md`, the inventory tool/tests, README, stage sample and rights template. The user remains artistic director. No geometry editing, importer/exporter, source extraction, game installation changes, publication or BeamNG execution occurred. Authored deliverables are local metadata, audit code and proposals under `reports/p0/`; the existing inventory tool, tests, roadmap and stage sample are unchanged. This directory is not currently a Git repository; no commit or push was made.

Evidence labels throughout: **Observed** = local file/document inspection; **Verified by test** = a stated automated check; **Proposed** = a future contract or approach; **Unknown** = not established. No static finding establishes in-game compatibility, friction, road continuity, visuals or performance.

## Observed — input and coverage

Exact source directory: `C:\Users\WypSteur\Desktop\Not so Japan Toge\Initial D The Arcade Map Ports`.

The unchanged inventory tool found **13 direct-child ZIPs**. Twelve are map packages; `beamng-japan-codex-starter.zip` is the starter project (16,085 bytes, 19 non-directory entries), excluded from map conclusions but included in the inventory and integrity manifests. The 12 map ZIPs total **2,960,691,158 compressed bytes** and **11,423 non-directory entries**. These are archive sizes/counts, not memory or game-load measurements.

| Observed archive | ZIP bytes | File entries | DAE members | TSStatic records | `.forest4.json` members |
|---|---:|---:|---:|---:|---:|
| gameproject_akagi.zip | 253634036 | 860 | 611 | 1354 | 15 |
| gameproject_akina_day_dry.zip | 300953102 | 1058 | 744 | 1008 | 20 |
| gameproject_akinako_day_dry.zip | 133249644 | 710 | 434 | 580 | 17 |
| gameproject_hakone_day_dry.zip | 296055914 | 1339 | 1018 | 1135 | 27 |
| gameproject_happo_day_dry.zip | 229948726 | 932 | 650 | 698 | 22 |
| gameproject_iroha_day_dry.zip | 299577635 | 955 | 644 | 953 | 25 |
| gameproject_momiji_day_dry.zip | 254162811 | 1255 | 954 | 1048 | 28 |
| gameproject_myogi_day_dry.zip | 279655226 | 1247 | 964 | 942 | 19 |
| gameproject_odawara_day_dry.zip | 205283727 | 437 | 157 | 137 | 22 |
| gameproject_sadamine_day_dry.zip | 289774637 | 958 | 642 | 621 | 21 |
| gameproject_tsuchisaka_day_dry.zip | 270297242 | 994 | 697 | 664 | 23 |
| gameproject_usui_day_dry.zip | 148098458 | 678 | 368 | 397 | 16 |

`map_inventory.json` preserves every observed path, member size and ZIP CRC32. The tool reports **no archive errors, duplicate normalized paths within an archive, suspicious paths, or shared normalized paths across archives**. This is central-directory evidence, not an exhaustive payload integrity or runtime dependency check.

The map packages contain 7,883 `.dae` meshes, 2,752 textures (`.dds`, `.png`, `.jpg`), 124 material JSON files, 132 `items.level.json` files, 12 `.ter` files with 12 `.terrain.json` companions, and 12 `.lua` controllers. Other observed suffixes include `.mp3`, `.ogg`, `.html` and one `.link`. No `.fbx`, `.obj`, `.glb` or `.gltf` was observed. These are packaged ports with BeamNG-style scene data, not raw FBX/Unreal project exports; directory names containing `unrealengine` do not establish their source format.

The original classifier counts **zero forest files** because it recognizes `.forest4`, not the actually present `.forest4.json`. The supplemental scan observes **255 forest instance members**, plus managed forest definitions. They are included under `other` by the unchanged original tool. Do not interpret that classifier result as absent vegetation.

## Observed — formats, paths and reuse leads

Every map has its own `levels/gameproject_.../` root and eight additional files under `vehicles/common/licenseplates/<stage>/`. The apparent common vehicle prefix still has distinct stage subfolders; no shared full paths were found. Map content is not confined to the level root.

All selected scene JSONL and material/terrain metadata parsed without reported issues in `text_metadata.json`. The supplemental collector reads JSON members up to 2 MiB each, complete small terrain payloads for hashes, and at most 8,192 bytes per sampled DAE header. It executes no source Lua/HTML. It is a bounded inspection utility, not a geometry/dependency importer. The independent archive analyst additionally inspected selected COLLADA nodes and AI-road records in memory.

Concrete pilot candidates:

- Akina road: `levels/gameproject_akina_day_dry/art/gameproject/shapes/sm_akina_dry_road_00_0a4b6d79_01ad46b0.dae`.
- Akagi road: `levels/gameproject_akagi/art/gameproject/content/ind/assets/course/akagi/sm_akagi_dry_road_00_6a158619_61066039.dae`.
- Akina collision candidate, spelling preserved: `levels/gameproject_akina_day_dry/art/gameproject/shapes/collsision.dae`.
- Akagi collision candidate: `levels/gameproject_akagi/art/gameproject/content/ind/assets/course/akagi/collision.dae`.

The sampled DAE headers declare COLLADA **1.4.1**, `unit name="meter" meter="1"`, and `Z_UP`. Akina's sampled road binds `MI_akina_dry_road_00-material`. Akina's separate collision candidate contains a `colmesh-1` node and `road_invisible-material` binding. These are observed authoring declarations, not validated road scale, coordinate frames or functioning contacts.

Scene references in `main/missiongroup/exported/items.level.json` place road-named TSStatic objects, including explicit `collisionType: "Visible Mesh Final"` and some `isRenderEnabled: false`. The separate Akina collision object in `main/missiongroup/items.level.json` omits `collisionType`; no engine default was inferred. No `MeshRoad` class was observed. AI `DecalRoad` records are present: Akina's `main/missiongroup/airoads/items.level.json` has a 478-node road; Akagi's equivalent has 429 nodes, with `road_invisible`, `drivability: 1`, `overObjects: true`. Node counts are serialized-data observations, not route-length or endpoint measurements.

Myogi and Odawara lack a member literally named `collision.dae`, but have 360 and 107 TSStatic records respectively declaring `Visible Mesh Final`. Absence of that filename is not absence of collision. Momiji has opaque `m000_...dae` names as well as `seg_road00_5b46cff3_7d3c4e17.dae`; a search for `road_` alone would miss road candidates. Filename counts must not become road-piece counts.

Terrain is concretely represented by `TerrainBlock` scene objects, binary `terrain.ter` and companion `terrain.terrain.json`. All 12 `.ter` payloads are **196,625 bytes** with SHA-256 **`cec7446f08428f7dd5fb1bb06ccbfe4d0630c104f7e757ab3b519cef80a11104`**. Companions declare version 9, size 256, material `ASPHALT`; scene objects declare `squareSize: 14`, `maxHeight: 0`, with differing placements/rotations. Odawara's terrain object is marked hidden. This suggests a shared base, but does not establish terrain's visible/driving contribution. No elevations or terrain dimensions were measured.

Forest reuse would require both `art/forest/managedItemData.json` definitions and `forest/*.forest4.json` placement data. Independent inspection found Akina definitions linking `TSForestItemData` to DAE `shapeFile` paths; forest placements include `pos`, `rotationMatrix`, `scale`, `type`. They cannot safely be treated as loose trees without dependencies.

**Proposed:** keep whole stages, their scene transforms, road/collision associations and checkpoints as the first reuse units. AI roads/spawns are inspection aids only. Vegetation, signs, barriers, building props and materials are later palette candidates after provenance/dependency review and artistic selection. None is cleared for reuse merely by this audit.

## Observed — conflicts and dependencies

Virtual paths are distinct, but material identifiers are not. Independent QA read all **124 material JSON files**: 943 dictionary definitions, comprising 871 `Material`/`material`, 48 `CubemapData` and 24 `TerrainMaterial` declarations. Among the Material declarations: **632 unique names**, **39 names repeated across archives**, **27 repeated names with different serialized definitions**. Even after normalizing each stage's level-root prefix, 14 repeated names still differ. Normalization uses case-insensitive `(/?levels/)gameproject_[^/]+/`, retaining the leading-slash convention and replacing the stage segment with `_stage_`; relative and absolute paths are both handled. `mapTo` has 607 unique values, 38 cross-archive repeats, 28 with differing definitions. These counts use the Material class filter; raw all-class duplicate groups in the JSON report have different totals.

| Observed candidate | Exact definition location / difference |
|---|---|
| `MI_Comn_car_A_00` | Akagi and Akina: `levels/<stage>/art/gameproject/unrealengine.materials.json`; each references its stage's textures and Akina additionally specifies `opacityMap` |
| `MI_mirror` | Same files; Akagi specifies a normal map and `normalMapStrength: -1`, while Akina omits them |
| `road_invisible` | `levels/<stage>/art/road/main.materials.json` across all 12; stage-specific `art/road/invisible.dds` references |
| `rastMat` | `levels/<stage>/art/satview/main.materials.json` across nine maps; different satellite-view textures |

Different definitions can merely reference equivalent local copies; they are conflict candidates, not proven visible failures. Actual material load scope/order was not tested. Official documentation defines `mapTo` as the mesh-slot binding and advises unique names in loaded scope; distinct folders alone do not settle this issue. [Official material JSON documentation](https://documentation.beamng.com/modding/file_formats/materials/).

Scene paths sometimes use `GameProject`/`SM_...` capitalization where ZIP members are lowercase. Preserve literal references and record case-only matches; do not assume a future packaging/runtime handles them identically. Many texture references end in `.png` while same-stem `.dds` members exist, e.g. Akagi `art/ck_prototype/godray_emitter_d.color.png` versus packaged `.dds`. These are unresolved resolution questions, not confirmed missing textures.

Odawara includes `levels/gameproject_odawara_day_dry/art/main.materials.json.link` targeting `/levels/east_coast_usa/art/road/main.materials.json`. That target is not supplied in these ZIPs; it is a base-game dependency lead, not proof of a broken map. BeamNG documents shared assets and virtual links, but the installed version and resolution behavior were not checked. [Official shared-assets documentation](https://documentation.beamng.com/modding/levels/assets/).

Akina/Akagi controllers at `levels/<stage>/mainlevel.lua` contain named group/material/light/weather logic. Blindly combining controllers or scene object names can create semantic conflicts even when all file paths are distinct. Controllers were read selectively, never executed; a complete object-name/controller dependency audit remains open.

## Unknown — major gaps and risks

| Area | Established evidence | Remaining gap / risk |
|---|---|---|
| Road surface | Road-named DAE, scene TSStatic, AI DecalRoad | Which triangles provide visual/physical surface; width, topology, banking, bounds, checkpoints and road continuity |
| Terrain | Binary plus companion metadata and TerrainBlock; common payload | Actual height/layer data, terrain versus scenery-mesh contribution, seam treatment and rotated-block constraints |
| Coordinates | Sample files declare metres/Z-up; raw scene transforms exist | Validated source-to-world composition, handedness, north/forward axes, origin, unit consistency and numerical range |
| Collisions/ground model | Named collision meshes, colmesh node, explicit scene modes | Wheel contact, coverage, barriers, mesh/material-to-ground-model links, invisible obstacles and friction |
| Dependencies/materials | Repeated logical names, case differences, link and texture leads | Complete dependency closure, loaded material/object namespace behavior, controller requirements, target-version compatibility |
| Rights | Akina/Akagi info lists `Car_Killer, SEGA` and describes an Initial D The Arcade port; Lua has a bCDDL header | Source URLs/version, permission evidence, separate holders for original game assets and port additions, allowed private use/modification/redistribution, required credits |
| Runtime/performance | Counts and compressed sizes only | BeamNG version, clean baseline, hardware, CPU/GPU/VRAM, desktop/VR, traffic budget, load time and measured frametimes |

All source usage permissions remain **unknown**, with **restricted local handling** under project policy. `rights.csv` records a hash-pinned row for each map and leaves permissions unknown. A Lua header or author credit does not establish rights for mesh/texture/audio content. No legal clearance is asserted.

Official file-format pages were examined to distinguish scene JSONL, binary terrain and material bindings; no BeamNG API signature was invented or implemented. Terrain companion metadata is descriptive; official documentation notes legacy text in `binaryFormat`, so that string alone is not a binary parser specification. [Level object files](https://documentation.beamng.com/modding/levels/level_formats/items/), [terrain files](https://documentation.beamng.com/modding/levels/level_formats/terrain/). Documentation was accessed on 2026-11-05; the user's installed game version remains unknown.

## Proposed — two separate-test-level integration alternatives

Both are future P1/P2 options, not implemented or verified. Both retain source ZIPs byte-for-byte, avoid the game installation, preserve stage road/collision geometry and relative placement, and use newly authored connectors outside approved stage boundaries. Neither justifies changing road meshes or material slots silently.

| Proposed approach | How it would work | Tradeoffs and prerequisites |
|---|---|---|
| **A. Dependency-based test level** | A new local level stores its own scene/placement/connector data while referring to approved assets in the original stage packages. Retain exact source-relative geometry placement under validated rigid transforms. Use one deliberately reviewed environment/controller configuration. | Least asset duplication and easiest source updates; still requires proof that assets/materials/forest data are available from another level's paths, material-name resolution, controller separation and installed dependencies. Co-loading two stage scenes is not assumed to work. A clear runtime binding conflict may block this route. |
| **B. Isolated local assembly** | A new restricted sandbox package contains permitted local copies of the required dependency closure with generated scene/manifest metadata under a new namespace. Keep geometry bytes and road/collision relationships intact. Map references explicitly and keep original source hashes in provenance. | Better control of dependency/version pinning, scene names and environment; greater disk usage and more reference-maintenance work. Requires local-copy/modification permissions. Folder relocation alone does not fix `mapTo` clashes; investigate binding aliases or approved metadata changes first. If a solution requires changing a DAE material slot or road/collision asset, stop for explicit approval or reject that solution. No such patch is authorized by choosing this proposal. |

**Proposed recommendation:** first assess A with the Akina–Akagi pilot in a later phase, because it has the smallest copying footprint. Choose B only if approved local handling and dependency/binding isolation justify it. Neither option promises compatibility. A future reviewable pilot plan must specify its local output location and any game user-folder changes before implementation. P0 created no test level and made no game-folder changes.

## Proposed — catalog and endpoint deliverables

`catalog_and_endpoints.proposed.md` specifies typed source, asset, stage and endpoint records, evidence states, immutable identities, separate rights permissions, dependency/binding identity, frames, uncertainties and rigid-placement constraints. `catalog.proposed.json` seeds all 12 source/stage records plus four Akina/Akagi inspection candidates. It is not a full extracted asset catalog. **Every stage has empty endpoints, null bounds and null placement**; unit/axis hints are kept separate from validated frame fields. No endpoint location, tangent, width or tolerance was invented.

## Verified by test — commands and scope

Run from `C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter` with observed Python **3.13.0**:

```powershell
python -m unittest discover -s tests -v
python tools/audit_map_archives.py '..\Initial D The Arcade Map Ports' --output reports/p0/map_inventory.json
python reports/p0/inspect_text_metadata.py '..\Initial D The Arcade Map Ports' --output reports/p0/text_metadata.json
```

The existing suite passed **3/3**: classification examples, suspicious-path examples, and differing cross-archive CRC/size plus absence of an extracted `levels` directory in a temporary fixture. Inventory exited 0: **13 ZIPs, zero shared paths**. Supplemental inspection exited 0: **12 maps, 943 material definitions, zero reported parse/size-limit issues**. No unit tests were added; no production importer/exporter was written.

`verification.json` records the final existing-suite result and additional local assertions: repeat inventory equals the saved report after removing `generated_utc`; repeat supplemental scan is identical; observed counts reconcile with the inventory; all catalog source/asset references resolve; endpoints remain empty; and before/after source SHA-256, byte size and modification timestamp match for all 13 original ZIPs. The exact verification commands are saved in `verify_p0.py` and `verification_commands.ps1`.

Before hashes were taken before the main inventory run; delegated read-only analysis may already have started. `archive_integrity_before.json` and `archive_integrity_after.json` establish content stability across that recorded interval, not an upstream authenticity guarantee. Full ZIP payload decompression/CRC validation was not performed. The original inventory timestamp intentionally changes on repeat; its evidence content is repeatable after excluding that timestamp. This is not a world-generator determinism test.

An initial supplemental consistency check found an audit-only normalization oversight: relative `levels/...` paths had not been normalized alongside `/levels/...`, yielding 15 instead of 14 residual material-name groups. The collector was corrected to handle both observed forms, then regenerated and reverified. The raw 39/27 counts and source files were unaffected.

Independent archive-format analysis and independent QA were delegated to different read-only agents. Neither edited files or ran the game. QA reviewed the current tool/test limits and material definitions; the format analyst reviewed stage representations and selected mesh/controller/forest evidence.

## Proposed — decisions retained by the artistic director

Before authorizing P1:

1. **Pilot scope:** confirm Akina + Akagi, as proposed by the roadmap, or name a different pair. P1 would inspect frames/surfaces/endpoints only; it would not build the world.
2. **Intended use and provenance:** select private local experimentation, eventual dependency-based sharing, or eventual redistribution. Supply source/version links and permission evidence you hold; decide whether to seek permission or replace uncleared asset families. All permission fields remain unknown until evidence is recorded.
3. **Preservation boundary:** confirm whole-stage rigid placement with scale fixed at 1 after unit validation, preserving roads, collisions, ground models and checkpoints. Decide whether scenery may later be trimmed outside an approved protected corridor; no trimming is currently authorized.
4. **Integration direction:** choose A for dependency feasibility first, B for a permitted isolated assembly, or defer until P1 resolves bindings. Any mesh/material-slot changes require separate explicit approval.
5. **Technical baseline:** identify the BeamNG version to target and the hardware/use case (desktop or VR, traffic priority). Select an isolated local workspace/user-data test setup for a later phase; no game setup was changed in P0.

Before P2 layout or art work:

6. **Travel experience:** choose a direct short tunnel/highway connection or a longer scenic valley approach; set desired inter-stage travel time. Approve placement/orientation and connectivity only after endpoints are measured. Continuous driving remains the current goal.
7. **Visual identity:** choose references for forest/mountain, agricultural valley/town, expressway/viaduct, and/or lakeside social space; approve time/weather identity, settlement hierarchy and density. City placement and major-road design remain unchosen.

**P0 stop:** source inventory and schema proposals are complete. P1 coordinate contracts, geometry analysis, endpoint selection, level assembly, connector generation and all in-game verification remain unstarted.
