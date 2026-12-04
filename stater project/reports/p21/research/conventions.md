# P2.1 installed level and material conventions

Read-only investigation, 2026-11-06. Status: **Observed** installed 0.40.4 source and supplied ZIP metadata; **Proposed** probe implementation. No BeamNG start, installation/profile write, or compatibility test was performed by this investigation.

## Exact installed evidence

Installation root: `D:\SteamLibrary\steamapps\common\BeamNG.drive`. All paths below are relative to this root; `archive.zip!entry` identifies an entry read without extraction.

| Evidence | Observed behavior |
| --- | --- |
| `lua/ge/server/server.lua:199–214` | The level loader recursively finds and sorts material/script files under **the current level directory**. It executes materials.cs and calls `loadJsonMaterialsFile(filename)` on materials.json before scene objects. Merely mounting a ZIP with a different `/levels/...` root does not establish that its materials register. |
| `lua/ge/server/server.lua:240–244` | If the current level has a `main/` folder, calls `LoadingManager:loadLevelJsonObjects(levelDir .. 'main/', ldgCtx)`. |
| `lua/ge/server/server.lua:262–264` | Requires an object named `MissionGroup`. This reserved engine group name should be retained; subordinate probe objects can have unique prefixed names and deterministic UUIDs. |
| `lua/ge/main.lua:1384–1415` | Existing global `loadDirRec(dir)` loads legacy CS materials, JSON materials, and datablocks. This is an observed implementation, not a proposed undocumented registration API. Broadly loading each source directory would also register unwanted shared materials. |
| `lua/ge/server/server.lua:115` and `lua/ge/main.lua:809–815` | `clientPreStartMission` occurs before level resources and dispatches `onClientPreStartMission`. |
| `lua/ge/extensions/freeroam/freeroam.lua:187–195` | Resolves the selected level's `mainLevel.lua`, loads it at the root, and invokes its optional `onClientPreStartMission(levelPath)`. |
| `lua/ge/main.lua:826–833` | `clientStartMission` dispatches `onClientStartMission` after level items have loaded. A generated probe `mainLevel.lua` can export this hook for read-only instrumentation. Callback execution in the new probe remains a runtime check. |
| `lua/ge/server/server.lua:169` | `endMission()` appears after the pre-start hook and before current-level material loading. Consequently, this review does **not** assume foreign materials registered in a pre-start hook survive all cleanup. |

## Minimal scene structure and template caveats

`content/levels/template.zip!levels/template/main/items.level.json` contains one NDJSON `SimGroup` record named `MissionGroup`. Its child file is `main/MissionGroup/items.level.json`. The template contains `PlayerDropPoints`, camera bookmarks, AI waypoint groups, and an environment hierarchy. Its spawn entry is `main/MissionGroup/PlayerDropPoints/items.level.json`, a `SpawnSphere` with `dataBlock: SpawnSphereMarker`, position, radius 1, enabled and weighting fields.

The template contains **both** `main/MissionGroup/sky_and_sun/items.level.json` and `main/MissionGroup/level_objects/sky_and_sun/items.level.json`, with repeated sunsky/tod/theLevelInfo names and persistent IDs. Do not blindly merge both branches. A small generated scene can select only one `LevelInfo` and one `ScatterSky` source record, retain useful observed lighting properties, and give the selected records deterministic probe IDs. A source `LevelInfo` must remain discoverable as `theLevelInfo` where engine conventions expect it. All other selected names can use the probe prefix.

Template clouds reference an Utah cloud texture. Water, terrain, vegetation and cloud objects are unnecessary to this road-only probe. Omit all `TerrainBlock`, `GroundPlane`, `WaterPlane` and template collision-bearing scenery so no support surface conceals missing source-road collision. Selected lighting metadata is derived installed content and should remain in the ignored private build, not be represented as original project art.

Installed `lua/ge/spawn.lua:883–907` looks for spawn groups in `CameraSpawnPoints`, `PlayerSpawnPoints`, `PlayerDropPoints`, returning a spawn in the first valid group; `DefaultPlayerSpawnSphere` is a fallback. A `PlayerDropPoints` group with exactly one initial control spawn avoids ambiguous fallback selection. `lua/ge/extensions/core/levels.lua:138–174` processes `info.json` spawnPoints and defaultSpawnPointName. Named additional starts are valid metadata but do not demonstrate physical continuity between road chains.

**Proposed generated structure:** level `info.json`; `main/items.level.json` defining MissionGroup; `main/MissionGroup/items.level.json` defining a prefixed road group, prefixed environment group, and `PlayerDropPoints`; corresponding child files; selected `probe.materials.json`; generated instrumentation-only `mainLevel.lua`. Exact structure must be validated against the generator, not copied from this prose.

## Material bridge and ground models

**Proposed:** Select only actual materials referenced by the selected road chain. Emit their original definitions unchanged into a new current-level `*.materials.json` in the ignored build; retain original names, `mapTo`, texture VFS paths and every unknown field. Meshes and textures remain references to immutable source ZIPs. This is derived local metadata, not proof that an unmodified dependency ZIP self-registers. It is smaller and more explicit than loading the whole foreign art tree. Do not copy generated source material JSON into Git.

Observed supplied records: `levels/gameproject_akina_day_dry/art/gameproject/unrealengine.materials.json` has road00 groundType `ASPHALT_OLD`; Akagi's corresponding `unrealengine.materials.json` has road00/02 `ASPHALT_OLD`, road01 `CONCRETE`. Both ZIP directory lists contain no groundmodel-named file. Installed `gameengine.zip!art/groundmodels.json:36` defines ASPHALT_OLD; line21 includes concrete as an ASPHALT alias. `lua/ge/extensions/core/environment.lua:1644–1658` uppercases model/alias names before registering; `:1713–1737` reloads common groundmodels and then current-level `groundModels/*.json`. Static evidence supports relying on common models while preserving material groundType. Actual tyre contact and friction remain runtime questions.

## Rendering flag and collision

`lua/ge/extensions/util/screenshotCreator/lightingSetup.lua:162–165` reads `object:isRenderEnabled()` independently of `object:isHidden()` and calls `setRenderEnabled` when changing visibility. Its `:574` rejects objects that are hidden **or** not render-enabled for that tool's active-object filter. This demonstrates separate flags but does not expose all native TSStatic rendering paths. It does **not** justify silently changing a supplied road object's `isRenderEnabled: false` or assuming the mesh cannot render through another engine path.

Preserve supplied collisionType `Visible Mesh Final`, decalType and render flag in the first control. If the source road is invisible, stop and retain evidence. A future rendering diagnostic would be explicitly generated test scene data, with separate approval and a distinct evidence identity; a coincident render copy must not be added automatically.

## Read-only instrumentation supported by installed call sites

| Call | Installed evidence | Meaning / limit |
| --- | --- | --- |
| `scenetree.findObject(name)` | `editor/materialEditor.lua:1002` | Find named probe object/material; absence is explicit failure/unknown. |
| `obj:isRenderEnabled()` | `util/screenshotCreator/lightingSetup.lua:162–165` | Runtime flag; not independently proof of visible pixels. |
| `obj:getMaterialNames()` | `editor/materialEditor.lua:1000–1013` | Material list used by Material Editor for selected TSStatic; collect returned names, not merely expected mesh slots. |
| `obj:getField('collisionType',0)` | `editor/resourceChecker/resourceUtil.lua:1683` | Actual runtime collision setting; not proof of generated contact geometry. |
| `mat:getFileName()` | `editor/resourceChecker/resourceUtil.lua:1508–1512` | Source definition file of a checked Material object. Safe read-only call; wrap in pcall for probe resilience. |
| `mat:isAutoGenerated()` | `editor/materialEditor.lua:1085–1097` | Distinguishes auto-generated material objects. |
| `mat:getFields()` and `mat:getField(k,layer)` | `editor/resourceChecker/resourceUtil.lua:206–228` | Enumerates filename fields for active layers. Generic fields can include mapTo and groundType; absent/unsupported values stay unknown. |
| `mat:getField('baseColorMap',0)` | `util/export.lua:1028–1029` | Explicit supported texture-field read. |
| `FS:fileExists(path)` | `editor/resourceChecker/resourceUtil.lua:1518–1525` | VFS path availability, including compiled texture alternatives when checked; not a GPU texture-decoding certificate. |

Use guarded pcall reads and one-shot logging, preferably after onClientStartMission with a delayed onUpdate retry bounded to the same session. Installed extensions routinely export `M.onUpdate`; this is not permission for persistent polling or scene edits. No `getRealPath` call was found; do not invent physical archive resolution APIs. Comparing runtime material names, fileName, mapTo, texture fields/existence and auto-generated flags strengthens evidence, but human screenshots remain necessary. Do not certify exact draw-call binding from static slot agreement alone.

## Current official references

Retrieved 2026-11-06; installed files above anchor the exact installed build. These pages describe current conventions, and may change independently.

- [Level object NDJSON](https://documentation.beamng.com/modding/levels/level_formats/items/): one JSON object per line, recursive SimGroup folder discovery and transform arrays; no enclosing array.
- [Level metadata](https://docs.beamng.com/modding/levels/level_formats/info/): `main/` preferred entry, info.json metadata, defaultSpawnPointName and named SpawnSphere references.
- [TSStatic](https://documentation.beamng.com/modding/levels/level_classes/tsstatic/): native collision choices include Visible Mesh Final; TSStatic supports material targets and instance skin remapping. Skin remapping is not needed for the first road control. The document alone does not resolve this map's unusual false rendering flag.
- [Materials format](https://documentation.beamng.com/modding/file_formats/materials/): material-object dictionaries, mapTo linking, portable VFS texture paths and preservation of unlisted fields.

No runtime success is asserted by this report. Full-stage forest behavior, source controllers, conflicting shared materials and performance remain separate gates.

## Spawn orientation follow-up

**Observed installed:** `lua/ge/extensions/core/levels.lua:403–408` uses the selected SpawnSphere position and computes the vehicle rotation as `quat(spawnPoint:getRotation()) * quat(0,0,1,0)`. This is the current default-vehicle path, not merely the older `spawnPlayerOld` path at `lua/ge/spawn.lua:1000–1001`. `lua/ge/spawn.lua:30` defines `localVehForward = vec3(0,-1,0)`; its `:31` defines local up as +Z. Therefore an identity SpawnSphere includes a half-turn vehicle correction, rather than meaning identity vehicle refnode orientation. For a pure yaw, the marker's +Y direction is the intended vehicle-forward direction after this correction. BeamNG's Lua quaternion/vector multiplication has its own sign convention (`lua/common/mathlib.lua:971–981`); do not substitute an unrelated library's quaternion convention without testing.

The [official coordinate-system page](https://documentation.beamng.com/modding/vehicle/coordinate_systems/) identifies raw vehicle refnode forward as −Y, and the [SpawnSphere reference](https://documentation.beamng.com/modding/levels/level_classes/spawn/) confirms that its rotationMatrix orients spawned vehicles. Neither inspected official page explicitly settles row-versus-column flattening of the serialized nine-value matrix. Proposed PCA-based spawn yaw must retain this uncertainty until the engine reports the spawned direction, unless supported with an additional exact serialization source.

**Observed source pattern:** Akina original `main/missiongroup/playerdroppoints/items.level.json` has spawn_default rotationMatrix `[-0.985907435,0.167293012,0,-0.167293012,-0.985907435,0,0,0,1]`; Akagi's corresponding record is `[0.819151819,-0.573576748,0,0.573576748,0.819151819,0,0,0,1]`. These are original serialized yaw examples, not proof that either heading aligns with a newly selected patch elsewhere on the road asset.

**Proposed check:** log the spawned vehicle's `getDirectionVector()` and `getDirectionVectorUp()` (both used by installed `lua/ge/spawn.lua:804`), compare the horizontal direction with the selected patch's measured longitudinal axis, and preserve the result. A large cross-road angle is a failed preparation assumption, not evidence of road physics failure. Do not automatically rotate or respawn the vehicle to conceal it.
