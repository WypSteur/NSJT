# P2.4 forest, terrain and environment ownership

2026-11-13. Static implementation; native verification Unknown.

The compiler verifies every original instance against `build/p22/preparation02/control` and the immutable source, rather than trusting advertised totals. Its20 native placement partitions contain all44,024 instances. The type name is the only changed instance token; all remaining source line text/attributes, ctxid, position, rotation and scale survive. Canonical resource sharing never deduplicates placements. The20 ForestItemData definitions preserve all nonidentity attributes, including wind/physical fields, with canonical shape paths. A single reserved `theForest` is owned by the authored world. Future stages can add types/partitions to this same manager; TSStatic material evidence does not establish ForestItemData renderer behavior.

Per-instance source-member/line→generated-member/line/stable-index mappings and preserved-attribute digests are in `manifests/forest_terrain.json`; typed registry identities are in `typed_resources.json`. Forest appearance, discovery, wind and collisions still need native evidence. No vegetation was simplified or removed for performance.

The original terrain is v9,256×256, one material name `ASPHALT`, constant stored heights16384 and layer0. Its binary is emitted byte-identically. Original TerrainBlock position `[-752.116699,3202.08301,0]`, squareSize14, maxHeight0 and near-identity rotation are retained exactly. It does not represent the mountain road relief. No substitute mountains, floor or terrain mesh is generated.

The companion metadata points to the canonical `.ter`. The missing authoring heightmap pointer is retained in provenance and excluded from active descriptive metadata: the native height input is `.ter`, while the heightmap image is optional/exported. This is supported by the [official terrain format](https://documentation.beamng.com/modding/levels/level_formats/terrain/). Native maxHeight0 contact/alignment remains untested.

The source has two TerrainMaterial dictionary entries with the same `ASPHALT` internalName and persistentId. Their diffuse paths differ; one stale foreign-level texture is unavailable. The source `.ter` chooses only by that internal name. Installed `lua/ge/extensions/editor/terrainEditor.lua:702,714–771,912–915` explains editor UUID keys, unique-name handling and read-only terrain material inspection, but does not establish which source definition the ordinary native loader selects. Both definitions and their dependencies therefore remain in a blocked typed ledger. Deferred engineering mode emits all forest and terrain geometry without registering either definition. Default nondeferred compilation rejects the unresolved path/duplicate lookup.

This is an explicit incomplete engineering state, not a usable terrain replacement. Future all-stage terrain isolation may require a separately verified identity-only binary material-name rewrite, or a documented shared TerrainMaterial contract. Neither is silently implemented here.

One source-derived LevelInfo, ScatterSky, TimeOfDay, precipitation system and wind emitter supply the initial authored-world environment; local lights/audio/cloud/scenery records are retained. Unique remapped scene identities and controller adapters distinguish stage-local objects from reserved global owners. Akagi must not add a second set of global managers. Weather/time choices remain technical defaults from Akina, not final artistic choices.

Huge distant-view/sky geometry,10km visibility and large ambience volumes are retained. Precision, culling, forest draw cost, LOD transitions and loading/memory costs require runtime measurements; there are no invented FPS/VRAM estimates and no arbitrary mesh shrinking.
