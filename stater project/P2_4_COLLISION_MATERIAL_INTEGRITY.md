# P2.4 collision and material integrity

2026-11-13. Source-versus-generated static evidence only.

All1,008 TSStatic records retain collision declarations:350 `Visible Mesh Final`,657 `None`, one omitted field. The dedicated `collsision.dae`/`colmesh-1`/`road_invisible` relationship is retained at its original object transform and render/decal settings. Its omitted collisionType is not replaced with an assumed default. No road mesh is substituted for the dedicated collision chain, and no support floor is added.

All744 DAE files preserve numerical arrays, primitive index text, matrices, normals/UVs/colors, LOD/impostor nodes and primitive forms. This includes10 unmaterialed lines primitives and the satellite4096-quad polylist. The byte-span verifier rejects unsupported constructs and unauthorized changes. Polylist is not triangulated or approximated. Native importer/collision behavior of newly encountered dialects remains Unknown.

All79 source ordinary Material/CubemapData definitions retain their source properties except necessary material identities, mapTo and typed texture/cubemap references. Five lowercase source `material` class spellings are retained, not discarded or normalized. Proven complete semantic equivalents may share a canonical definition. Four source `unmapped_mat` aliases are ambiguous; their distinct definitions receive independent canonical identities. No DAE consumes that ambiguous alias, so no winner is selected by load order.

Source physical associations are unchanged, including `ASPHALT_OLD`, `ASPHALT`, `CONCRETE2`, `WOOD`, `GRASS`, `ROCK_CLIFF`, `leaves_strong` and `leaves_thin`; omitted fields stay omitted.19 of81 source definitions explicitly contain a groundType/groundmodelName, and62 omit it. Each explicit value has an installed ground-model name/alias candidate in byte-hashed `gameengine.zip/art/groundmodels.json`. Casefold declaration matching is static evidence, not proof of the effective native ground model or tire friction. No coefficients or braking measurements were inferred.

All204 DDS source payloads remain byte-identical. Logical cooked texture references use the accepted PNG/DDS convention; no diagnostic red/blue overrides are present. The DAE embedded image edges are separately traced, including the one missing satellite authoring URI. The material's actual Akina satellite cooked texture exists and resolves. TerrainMaterial is kept separate and blocked pending its duplicate lookup/missing stale texture resolution.

The existing P2.2S/P2.3 tests establish bounded TSStatic independent material binding and small-road contact only. Forest, terrain, controller-managed/global materials, all complete-stage physical regions and full source-equivalent rendering still need native verification. No contact/friction equivalence is claimed from these static checks.
