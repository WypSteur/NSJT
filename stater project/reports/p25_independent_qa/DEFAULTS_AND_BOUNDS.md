# P2.5 targeted independent research

2026-11-13. Read-only investigation; no staging or native start. Candidate source-versus-generated QA is pending the combined build.

## Retained source scope

The P22 pair preparation records Akagi 1,401 scene records, 1,354 TSStatic instances, 611 DAE members, 25,313 forest placements and 15 forest types. Combined source coverage is 2,448 scene records, 2,362 TSStatic instances, 1,355 DAE members, 69,337 forest placements and 35 types. These are source counts, not a prediction of distinct canonical resources or active global managers. Every coalesced global record still needs an explicit disposition.

Accepted Akina release03 resources and the canonical registry are separately fingerprinted in `baseline.local.json`. A shared-resource registration may append provenance aliases; it must not change an existing identity, path, semantic contract or dependency interpretation.

## Omitted TSStatic position

**Observed:** 571 original Akagi TSStatic entries omit position. Other omitted-position records belong to SimGroup, Forest, CloudLayer, LevelInfo, one non-3D muted rain emitter and ForestWindEmitter. A TSStatic witness does not establish defaults for these unrelated classes. Retain their omissions or document their global ownership separately.

The official [level-object format](https://documentation.beamng.com/modding/levels/level_formats/items/) identifies missing transform data as a possible cause of objects appearing at the origin and describes zero/identity/unit fallback values for invalid transforms. Its wording does **not** establish an unconditional, version-pinned 0.40.5 omitted-TSStatic contract. The [TSStatic reference](https://documentation.beamng.com/modding/levels/level_classes/tsstatic/) documents world-space placement but gives no precise missing-position guarantee.

The upstream [Torque3D SceneObject constructor](https://github.com/GarageGames/Torque3D/blob/development/Engine/source/scene/sceneObject.cpp#L95) initializes identity matrices and unit scale. That is supporting ancestry evidence, not proof of the installed BeamNG fork's loader behavior.

**Proposed bounded gate:** add a clearly labelled generated witness retaining an actual source TSStatic's omitted position and other transform fields. Prefer a source instance already configured with collision None. Capture its native position and the translated counterpart with supported read-only getters. Require witness origin and counterpart source-plus-translation before human acceptance. Stop on mismatch; do not repair transforms during the session. This can share the combined runtime gate and avoids separate source-only starts. Static readiness must retain the native assertion as unverified.

An alternative supported transform mechanism is a [Prefab](https://documentation.beamng.com/modding/levels/level_classes/prefab/), whose placement applies to loaded children. It would require a separate targeted implementation/validation decision, particularly for forest and terrain handling. No Prefab rewrite is recommended merely to bypass a missing-default assertion.

## Terrain, forest and bounds

**Observed installed code:** `core/terrain.lua` lines9–18 caches the first TerrainBlock, and its height/normal helpers use that block without spatial selection. `editor/terrainEditor.lua` lines1046–1133 enumerates and attaches multiple TerrainBlocks. Multiple-block editor support therefore exists; runtime collision/material attachment and global height-helper correctness remain separate questions. `core/forest.lua` lines9–18 similarly selects the first Forest manager, supporting one unified manager for both placement sets.

The original TerrainBlocks share XY position [-752.116699,3202.08301], squareSize14 and maxHeight0; Akina Z is0 and Akagi Z is-155. Terrain resources must not be silently discarded, procedurally replaced or assumed to provide mountain relief.

The retained catalog's full source bounds include Akina's approximately ±2,048km sky geometry and Akagi's large effects/distant meshes. These overlap despite a technical core-stage gap. Preserve the source assets and report precision/culling/environment ownership risks; do not shrink them to make bounds convenient.

**Conditional analysis only:** use Akina translation0 and Akagi translation[4760.9279,0,0], yaw0 and scale1. Existing P1/P22 AABBs assume zero position for omitted fields. They are conditional engineering calculations, not newly observed native bounds or final artistic placement. Source and transformed category bounds are retained in `baseline.local.json` for candidate comparison.

## Minimum unresolved requirements

1. Native omitted-TSStatic transform assertion, if the compiler materializes a translated position.
2. Explicit terrain material/ownership and multi-block helper policy, with native attachment/contact still separate acceptance.
3. Exhaustive source-to-generated disposition, especially global environment records and shared manager ownership.
4. Required canonical dependency closure without silent metadata or scenery deletion.

These requirements do not prevent unrelated asset, scene and forest static development. No full-stage runtime or compatibility result is claimed here.
