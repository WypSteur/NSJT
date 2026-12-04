# P1 — road, collision and scene dependency relationships

**Observed:** the two approved pilot ZIPs were analyzed in memory with `tools/p1_dependencies.py`. `dependencies.json` records source hashes, exact member references, scene line numbers, DAE slots, candidate material IDs, candidate texture hashes, forest definitions, explicit collision fields and controller leads. No game or supplied Lua was executed. No source archive or installation was modified. Rights remain **Unknown** and restricted local.

## Observed graph coverage

| Relationship / item | Akina | Akagi |
|---|---:|---:|
| ZIP file members | 1,058 | 860 |
| TSStatic scene instances | 1,008 | 1,354 |
| Parsed complete DAE XML | 744 | 611 |
| Scene `collisionType="None"` | 657 | 1,004 |
| Scene `collisionType="Visible Mesh Final"` | 350 | 349 |
| TSStatic with collisionType omitted | 1 | 1 |
| Forest placement files | 20 | 15 |
| Forest serialized placements | 44,024 | 25,313 |
| Managed forest type definitions | 20 | 15 |
| Forest type links unresolved in same package | 0 | 0 |
| Explicit scene parent-name references unresolved | 0 | 0 |
| Parsed scene DecalRoad objects | 1 | 10 |
| Explicit checkpoint/BeamNGWaypoint class/name matches | 0 | 0 |
| Packaged groundModels JSON definitions | 0 | 0 |
| JSON/DAE parse errors after explicit comment handling | 0 | 0 |

Both license-plate `licensePlate-default.json` members contain `//US` comments. The read-only parser removes comments outside JSON strings before parsing such metadata; these members are explicitly recorded as commented. Scene and forest data remain line-based JSON. This does not certify engine JSON dialect support.

**Observed path-candidate counts** include all file-like strings in JSON/JSONL plus DAE image references; repeated occurrences count separately. Lua strings are lexical leads in a separate controller section, not included below. These are not counts of required files or errors.

| Resolution classification | Akina | Akagi |
|---|---:|---:|
| Exact same-package spelling | 60 | 60 |
| Same-package case-only spelling | 1,019 | 1,359 |
| Same-stem PNG → DDS candidate, case-insensitive comparison | 203 | 204 |
| Unresolved in supplied package | 7 | 11 |

**Unknown:** case tolerance, inactive-level material load scope and base-game/external resolution are not verified. Candidate lists preserve exact archive spelling. Same-stem DDS candidates follow a documented cooker convention but are not converted into claims of successful runtime texture loading.

## Observed road/collision chains

Akina example: `main/missiongroup/exported/items.level.json` → case-only `shapeName` candidate `levels/gameproject_akina_day_dry/art/gameproject/shapes/sm_akina_dry_road_00_0a4b6d79_01ad46b0.dae` → DAE `MI_akina_dry_road_00` → same-package `mapTo` in `art/gameproject/unrealengine.materials.json` → `groundType="ASPHALT_OLD"` and seven texture references → packaged same-stem cooked DDS candidates.

Akagi example: `main/missiongroup/exported/items.level.json` → case-only `shapeName` candidate `levels/gameproject_akagi/art/gameproject/content/ind/assets/course/akagi/sm_akagi_dry_road_00_6a158619_61066039.dae` → three DAE road bindings → `MI_akagi_dry_road_00` / `_01` / `_02` definitions → `ASPHALT_OLD` / `CONCRETE` / `ASPHALT_OLD`, respectively, and material texture dependencies.

**Observed:** 75 Akina and 66 Akagi TSStatic instances bind at least one material declaring an `ASPHALT*` ground type. All declare `Visible Mesh Final` and `isRenderEnabled:false`. This semantic candidate class includes asphalt patch/line/ground meshes as well as roads; it is not a complete drivable-road classifier. Complete geometric surface classification and measurements belong to the geometry catalog/report.

The separate collision chains are:

- Akina `main/missiongroup/items.level.json:8` → `art/gameproject/shapes/collsision.dae`, at serialized position `[975.833984,1590.45239,862.367004]` → nested `colmesh-1` → `road_invisible` slot/material. Spelling preserved.
- Akagi `main/missiongroup/items.level.json:7` → `art/gameproject/content/ind/assets/course/akagi/collision.dae`, at serialized position `[1431.11401,624.244995,237.389999]` → nested `Colmesh-1` (case preserved) → `road_invisible` slot/material.

Both are explicitly render-disabled, set `decalType:"None"`, and omit `collisionType`. No engine default is inferred. Both `road_invisible` definitions omit `groundType`. This is distinct from exported visible-mesh collision configured on road/surface objects. **Unknown:** which colliders the game actually builds, overlap/contact precedence, ground model chosen under wheels, barriers and physical continuity. Do not replace either chain with the other on static evidence.

## Observed unresolved references

The following occur in each pilot:

- `art/terrain/main.materials.json` references `levels/st_kamuro_judge/art/terrain/LookImTerrainLOL.dds`, absent from that ZIP.
- Three cloud textures reference `levels/Utah/art/skies/clouds_fluffy.dds`, `levels/Utah/art/skies/clouds_fluffy_horizon.dds`, and `/levels/automation_test_track/art/skies/SkyNormals_02.dds`; absent from those ZIPs. Their existence or asset-link resolution in the target game is **Unknown**.
- `terrain.terrain.json` references a missing `terrain.terrainheightmap.png`. The binary `.ter` is present; the external image may be an authoring reference, so this is not proof that terrain fails to load.
- The license-plate font metadata references absent `output_0.png`; the plate generator also has separately specified sprite images. Reachability/use of the font page remains **Unknown**.
- `art/satview/satview.dae` contains a source-author machine path under `/mnt/Data_SSD/gry/etko/`: Akina uses `akagi_sat.png`, Akagi `akagiBigmap.png`. Runtime `rastMat` uses separate packaged stage satellite images. The DAE authoring path is not proof of missing runtime imagery.

Akagi additionally has four material texture references with no same-stem DDS candidate: `MI_SSS_akagi_dry_plant_03` and `_07` each refer to `T_plant_03` / `T_plant_07` base-color and opacity PNG paths under the Akagi course texture directory. Their necessity and actual rendering require graph reachability and game observation; no automatic repair is justified.

## Observed forests, scene names and controller scope

Each forest type resolves from `.forest4.json` `type` → `art/forest/managedItemData.json` definition → `shapeFile` → DAE/material/texture graph. Explicit collision fields are retained; omissions do not imply collidable/noncollidable defaults. All forest JSONL records were parsed for dependency/type links; this report aggregates counts/types. Forest extents are excluded from the geometry bounds, and forest coordinate/transform validation remains **Unknown**.

There are **35 common explicit scene names** and **10 common persistent IDs among explicitly named objects** across pilots. Shared names include `MissionGroup`, `exported`, `AiRoads`, `theForest`, `theTerrain`, `theLevelInfo`, `tod`, `lights`, `spawn_default`, weather and thunder objects. Importing both scene trees verbatim would need a deliberate name/reference policy. A new folder name does not by itself resolve global symbolic references. The 10-ID count is limited to explicitly named scene objects, not a full cross-archive persistent-ID census.

Both `mainlevel.lua` files are CK Map Controller 2.3 sources. **Observed lexical behavior:** they derive `levelfolder` from the current-level identifier, scan materials, select stage-prefixed road material names, write generated tables under `/temp`, manipulate `groundType`/roughness for wet/dry modes, inspect global scene objects and reference common object names. They also contain dynamic `.waypoint_data.json` leads. No matching packaged waypoint data, BeamNGWaypoint/checkpoint object, or race/scenario file was found. **Unknown:** gameplay checkpoints may be absent, externally provided or encoded by another mechanism; the original game's checkpoint semantics cannot be reconstructed from an empty match count.

Controller inspection is lexical, not a complete call graph. Literal strings include inactive/commented code, patterns and partial concatenations. They are reported as leads, never as confirmed executed dependencies. Copying either controller into a new level would change current-level lookup scope; running both without adaptation cannot be assumed safe.

## Official documentation and Option A assessment

**Observed documentation, 2026-11-05:** zipped mods are a supported package format. That establishes a plausible dependency container, not automatic cross-level scene/material import. [BeamNG file formats](https://documentation.beamng.com/modding/file_formats/)

Material files are loaded according to active content paths; duplicate names within loaded scope should be avoided. Actual materials and texture resolution must be checked in the target version. [BeamNG material JSON](https://documentation.beamng.com/modding/file_formats/materials/)

Scene files use JSONL and recursive group folders. A `SimGroup` organizes objects; documented `Prefab` children receive the prefab transform. A whole stage cannot be made rigid merely by assuming its `SimGroup` is a spatial parent. [Level object files](https://documentation.beamng.com/modding/levels/level_formats/items/), [SimGroup](https://documentation.beamng.com/modding/levels/level_classes/simgroup/), [Prefab format](https://documentation.beamng.com/modding/levels/level_formats/prefab/)

The forest system loads level-folder placements and moving the Forest object does not move its items. A rigid stage placement would need an authorized derived transform applied consistently to every forest instance as well as scene objects/AI nodes/spawns; geometry bytes can remain unchanged. This is a data-preservation operation, not scenery redesign, but is not implemented in P1. [Forest class](https://documentation.beamng.com/modding/levels/level_classes/forest/)

Common and current-level groundmodels are loaded separately; the target game definitions and aliases matter. Neither pilot supplies local groundmodel files. [Ground models](https://documentation.beamng.com/modding/levels/level_formats/groundmodels/)

**Proposed:** Option A remains worth testing first for immutable meshes/textures. A source ZIP reference can avoid asset duplication, but it does not automatically reuse forest placement, controller scope, scene names, checkpoints or groundmodels. Option B is warranted if explicit material loading/remapping or folder-scoped forest discovery cannot be made reliable under Option A. Folder-only isolation cannot fix `mapTo` conflicts. See `MATERIAL_CONFLICTS.md` for the measured conflict set and no-mesh-edit mitigation candidates.

## Proposed earliest meaningful in-game experiment — P2 only, requires authorization

1. Establish the actual game version and an isolated user-data test setup, then load each original stage separately to record missing-content logs, material slot results and physical contact at measured road samples. This baseline separates pre-existing port behavior from integration regressions.
2. Reference one unmodified road-bearing shape plus its exact original collision configuration from an explicitly authorized small dependency probe. Test one source dependency at a time, then both mounted. Log actual material targets, resolved textures and selected ground type. Do not build connectors or trim scenery to make this test pass.
3. If the dependency proof succeeds, design a derived whole-stage placement manifest preserving every road/collision relationship, serialized forest instance, spawn and AI node, with explicit global-name/controller policy. Validate rigid transforms before any assembly. If it fails, record the exact failed dependency and evaluate a limited Option B experiment.

**Unknown P2 prerequisites:** target BeamNG version, base-game asset availability, controller policy and measured physical behavior. Artistic layout/travel-time choices are unnecessary for this dependency investigation.

## Verified by test and reproducibility

From the repository root:

```powershell
python -m unittest discover -s tests -p test_p1_dependencies.py -v
python tools/p1_dependencies.py '..\Initial D The Arcade Map Ports' --output reports/p1/dependencies.json
```

The owned suite passes **6/6** tests. The analysis exits **0** with no JSON/DAE parse errors. Results are deterministic and contain no timestamps or engine observations. Source SHA-256 values are embedded per pilot; the coordinator's before/after source manifests establish broader archive integrity. No compatibility, contact, FPS, loading performance or visual acceptance is claimed.
