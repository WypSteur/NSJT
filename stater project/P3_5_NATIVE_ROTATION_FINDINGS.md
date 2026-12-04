# P3.5 — Bounded terrain-specific native rotation investigation

2026-11-26. **Observed:** no credible supported TerrainBlock yaw path established by this bounded search. **Unknown:** whether an undistributed native implementation has another mechanism. This is not a claim that rotation is universally impossible.

The retained P34 evidence already establishes that nonzero submitted scene matrices were not retained by the tested0.40.6 native load path. It does not establish renderer/collision footprint behavior. The present search intentionally avoids another generic-transform audit or repeated native experiment.

`D:\NotSoJapanToge_Geodata\p35\role02\native_rotation_search.json` records exact hashes and matching context for five installed terrain consumers:

- `lua/ge/extensions/editor/terrainEditor.lua`
- `lua/ge/extensions/editor/api/terrain.lua`
- `lua/ge/extensions/core/terrain.lua`
- `lua/ge/extensions/editor/terrainAndRoadImporter.lua`
- `lua/ge/extensions/util/terrainGenerator.lua`

The direct terrain-specific transform consumer remains `terrainEditor.lua:1248–1250`: `terrBlock:registerObject(terrBlockName)` precedes conditional `terrBlock:setPosition(...)`. It supports a post-registration **translation** import operation. Its `applyTransform` name does not establish a rotation operation: the actual operands are three position coordinates. No terrain-specific call here establishes yaw, bounds rebuilding, rotated height sampling, render projection or collision rebuilding. Other generic SceneObject setters are deliberately not promoted to TerrainBlock guarantees. The native C++ implementation is not available in the inspected distribution.

The installed `core/terrain.lua` caches the first TerrainBlock from findClassObjects. Its convenience height helpers are therefore not evidence of per-stage multi-terrain selection or a rotation implementation. A mesh alternative does not inherit those APIs.

**Decision:** proceed with the separately generated exact planar representation candidate and explicit source-disposition gate. Do not spend another milestone on an undocumented setter with no terrain-specific consumer. No new setter runtime test is recommended on present evidence. If a future supported path appears, its falsifiable test must separately check post-registration basis, useful camera read-back, finite-footprint render/sampling, known positive/negative collision controls and target attribution, followed by contact. P34 must not be retried unchanged.

No installation, profile, source or registry bytes were modified, and no game was staged or launched.
