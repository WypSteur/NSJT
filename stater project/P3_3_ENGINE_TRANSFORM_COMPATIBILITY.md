# P3.3 engine transform compatibility

2026-11-20. **Rotated complete-world release: BLOCKED.** Offline rigid XYZ+yaw mathematics is authorized and is independent of this native gate. Static evidence supports terrain XYZ placement; it does not establish that native terrain rendering, sampling, collision, materials and culling all agree after yaw. No game launch, staging, installation/profile edits or source edits were performed.

## Evidence and current version

Observed executable: `D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe`, file version `0.40.6.0.312033`, SHA-256 `e3d05c05332676aa0b90c869b61002e9ab0aaee020a93611715ae7871a4c929a`.

Reproducible extraction: `tools/p33_engine_contracts.py`. Latest evidence: `reports/p33_engine01/transform_contracts03.local.json`; earlier extractor outputs remain historical. It hashes the two original archives, exact installed Lua files, omitted source fields and frozen P2.5 native observations. The extractor never fills absent source attributes or upgrades a Lua call site to proof of native C++ behavior.

| Contract | Status | Evidence and implication |
|---|---|---|
| Terrain world XYZ translation | Documented; installed call sites observed | Importer sets all three position components. Height-editing code subtracts terrain position Z from a world-height query. Selected new XYZ placements still require bounded native verification. |
| Terrain object scaling | Documented unsupported workflow | Keep scale1 at stage level, preserve original squareSize/maxHeight/heightfield. Do not add a TerrainBlock scale field. |
| Terrain yaw render alignment | Unknown | Inherited transform field/exposed rotation is insufficient. Current renderer native source is not supplied. |
| Terrain yaw height/normal sampling | Unknown | Direct native methods are used by installed Lua, but implementation is not present. |
| Terrain yaw collision/ground queries | Unknown | Accepted unrotated world contact does not prove this case. |
| Terrain yaw material alignment | Unknown | Correct canonical TerrainMaterial identities were accepted previously; yaw-relative texture/layer alignment has not been observed. |
| Terrain yaw world bounds/culling | Unknown | Installed tooling reads world boxes; this is not a native yaw-bounds result. |
| TSStatic missing position defaults | Historical native observation plus current-source inference | P2.5 0.40.5 witness explicitly omitted position and returned exact origin twice. It does not establish omitted rotations or every class's constructor. |
| TSStatic missing rotation defaults | Inferred, not current-native verified | Historical upstream identity constructor; no matching current native rotation capture. Preserve omission provenance until direct observation. |
| SFXEmitter missing transform defaults | Inferred, not current-native verified | See nonpositional source audio below; do not transfer TSStatic witness proof. |
| SFXSpace missing rotation defaults | Inferred, not current-native verified | Three Akagi rectangular audio volumes require a class-qualified observation before transformed active registration. |

The [official TerrainBlock reference](https://documentation.beamng.com/modding/levels/level_classes/terrainblock/) describes world placement, height spacing/range and separate terrain materials, and excludes normal object scaling. It does not promise arbitrary terrain yaw across rendering and physics. The [official object-file reference](https://documentation.beamng.com/modding/levels/level_formats/items/) includes an identity rotation example; an identity example does not prove nonzero yaw. Current web documentation is not a binary-versioned implementation guarantee.

## Installed 0.40.6 call sites

Hash-pinned excerpts and exact lines are in the evidence JSON. Relevant locations at inspection:

- `lua/ge/extensions/editor/terrainEditor.lua:1250`: importer assigns XYZ through `setPosition`.
- `terrainEditor.lua:3066`: native `terrainBlock:getHeight(worldXY)` is reduced by `terrainBlock:getPosition().z` for local editing.
- `terrainEditor.lua:912`: obtains the materials attached to that specific terrain via `getMaterials()`.
- `lua/ge/extensions/editor/roadArchitect/terraform.lua:310–345`: world bounds, native `worldToGridByPoint2I` and `gridToWorldByPoint2I`; private converter implementations are not supplied.
- `lua/ge/extensions/editor/objectTool.lua:830–835`: the normal surface-alignment workflow explicitly skips TerrainBlock. This is evidence of that tool's exclusion, not a proof terrain yaw is impossible.

**Observed current multi-terrain query limitation:** `lua/ge/extensions/core/terrain.lua:9–25` caches the first discovered TerrainBlock and forwards `getTerrainHeight(point)` to that one block. It does not spatially choose among both stages. The corresponding normal helpers use the same cached block. Therefore query each explicitly named terrain directly; record global-helper disagreement separately. It must not be interpreted automatically as failed terrain collision, nor used as a correct all-world terrain sampler.

No C++ source files or class-specific native constructor implementations were found inside the inspected installed `gameengine.zip`; the shipped Lua consumers cannot close these native contracts by themselves.

## Historical upstream evidence: useful hypothesis, not current proof

Read-only research retained six small MIT-licensed source files from the archived [BeamNG/Torque3D repository](https://github.com/BeamNG/Torque3D/tree/2142d452d493e80b56d9b8b8f8e4ad98da026d33), commit `2142d452d493e80b56d9b8b8f8e4ad98da026d33`, dated **2014-03-10**. Exact URLs, byte hashes and files are private ignored evidence under `reports/p33_engine01/upstream_*`; this is over twelve years older than the installed binary.

In that historical code, [terrain setTransform](https://github.com/BeamNG/Torque3D/blob/2142d452d493e80b56d9b8b8f8e4ad98da026d33/Engine/source/terrain/terrData.cpp) passes matrices to parent/world bounds, render state and physics; [terrain rendering](https://github.com/BeamNG/Torque3D/blob/2142d452d493e80b56d9b8b8f8e4ad98da026d33/Engine/source/terrain/terrRender.cpp) consumes render transforms. However a historical global height helper removes only XY translation before grid sampling. These paths illustrate why one transform getter cannot establish agreement between all subsystems. Neither historical behavior is asserted for 0.40.6.

The historical [SceneObject constructor](https://github.com/BeamNG/Torque3D/blob/2142d452d493e80b56d9b8b8f8e4ad98da026d33/Engine/source/scene/sceneObject.cpp) initializes identity transforms and scale1. Inspected historical TSStatic and SFXEmitter constructors do not replace the world transform; SFXSpace changes box/scale but not orientation. This supports a class-qualified identity-default hypothesis, not a current-engine acceptance result.

## Actual source omission ledger

These are attribute-presence counts from the retained originals, not new stage-scope inventories:

| Stage/class | Records | Position absent | rotationMatrix absent |
|---|---:|---:|---:|
| Akina TSStatic | 1,008 | 693 | 696 |
| Akagi TSStatic | 1,354 | 571 | 574 |
| Akina SFXEmitter | 3 | 1 | 2 |
| Akagi SFXEmitter | 3 | 1 | 2 |
| Akina SFXSpace | 3 | 0 | 0 |
| Akagi SFXSpace | 3 | 0 | 3 |

Each stage has `Rain_Sound` and `thndr_rain` with explicit `is3D:false` and omitted rotation; `thndr_rain` also omits position. These nonpositional sound settings reduce the practical directional-audio consequence, but do not authorize fabricating spatial constructor defaults or executing a second source controller. Keep the existing unified weather/audio behavior ledger and provenance. The [official audio-class reference](https://documentation.beamng.com/modding/levels/level_classes/sound/) distinguishes positioned emitters, directional cones and rotated SFXSpace volumes; it does not establish these specific missing-field defaults for 0.40.6.

Three Akagi SFXSpace boxes share authored position `[1971.37964,1048.81726,194.596344]` and scale `[4000,5000,1000]` but omit rotation. Their nonsquare XY footprint makes native orientation observable. PointLight also omits rotation in each stage, but its orientation does not define a directional cone; retain the authored omission. AI DecalRoad nodes carry explicit world coordinates and width; no invented object rotation is needed to rotate node positions mathematically.

Both TerrainBlocks explicitly provide position and near-identity matrices with original small decimal deviations. Preserve those values through composition; do not silently orthonormalize the source. Both have squareSize14/maxHeight0. Akina terrain position Z is0; Akagi terrain Z is−155. A whole-stage Z offset must add equally to terrain, shapes, forests, spawns, audio volumes and route nodes while preserving these internal differences.

## Smallest future native question

**Not authorized or implemented as a runtime package here.** Prepare a separate bounded fresh-profile diagnostic only after the root phase's static results are reviewed. It can combine all unresolved transform questions in one observed session following bootstrap, instead of repeating driving baselines:

1. Load retained canonical resources in a generated diagnostic scene; no original archive edits. Provide unrotated reference and one exact selected XYZ+yaw placement, identical heightfield/material bytes and sizing. Their footprints must be separated and labelled. Read actual transforms/bounds and directly selected material names.
2. Source terrains are flat and single-layer: an interior height alone cannot distinguish yaw. Select analytically known footprint points that lie inside the rotated square but outside its unrotated square, and vice versa. Compare each terrain's direct height/normal, a world downward static collision ray, expected Z and visible footprint edge. Preserve outside-domain return behavior; do not assume zero means valid height. A separate project-authored asymmetric patterned terrain would be needed if actual layer/height orientation cannot be discriminated on the originals; it cannot replace source-terrain acceptance.
3. Read native constructor-effective position and transform columns from actually loaded source-qualified TSStatic, SFXEmitter and Akagi SFXSpace instances whose relevant fields are absent. Installed consumers demonstrate `getPosition`, `getTransform():getColumn(i)` and direct terrain getters; observe values without setters/editor saving. Retain source omission in the report alongside measured effective values.
4. Distinguish visual terrain footprint, direct per-terrain sampling, world collision hit, texture/layer orientation, ground association and world bounds. Unknown or disagreement in a required subsystem keeps the rotated-world release blocked. A populated rotation field alone does not pass.

Exact future fixture/package, immutable hashes, D: profile, C:/D: capacity and approval scope must be separately prepared. No launch command is provided as executable authorization here. Do not remove a terrain, resample it, convert it to a mesh, pitch/roll it, or compensate by moving it independently of its stage.

## Verification

Executed in the user-approved isolated GIS Python:

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B tools/p33_engine_contracts.py --output reports/p33_engine01/transform_contracts03.local.json
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B -m unittest discover -s tests -p test_p33_engine_contracts.py -v
```

Three actual-source evidence tests pass: absent attributes remain absent and counts match, frozen omitted-position witness is scoped correctly, and all recorded installed call sites exist at their hashed sources. These tests verify evidence extraction; **they do not verify terrain yaw, native defaults, rendering or physical contact**. Source archives are hashed before/after test extraction and unchanged. Frozen native logs, accepted canonical resources and historical reports remain unmodified.
