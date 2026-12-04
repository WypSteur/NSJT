# After P2.3 — Complete Akina canonical importer/control

2026-11-08. **Proposed next scope, not implemented or authorized for native testing.** Reuse the existing full-stage preparation instead of repeating a broad audit. The smallest practical next complete-stage milestone is one self-contained Akina control in the authored world, at source placement (translation0, yaw0, scale1), before adding complete Akagi. No connector, new landscape, artistic layout or second regional mission is proposed.

## Reuse the existing evidence

`P2_2_STAGE_ASSEMBLY_DESIGN.md` and `build/p22/preparation02/control` already account for1,047Akina scene records,1,008TSStatic instances,44,024forest placements/20types/20placement files,744DAE members,81material definitions and1,058source members. These are source inventory counts, not canonical deduplicated counts or performance estimates. Retain source/member/line identities, transformations, scene/ID/reference remapping, forest and controller manifests. The old control is metadata-only and still source-dependent; it is not a runnable canonical package.

Existing road canonicalization and registry provenance are in `build/p23_roads/release01/pair`; keep those identities stable. P2.3 validates only four small consumers and qualitative contact samples. It does not validate every complete-stage resource class.

## Proposed implementation sequence

| Step | Concrete output / exit condition |
|---|---|
|1. Complete disposition ledger|Every original scene record, resource/member and behavior has an explicit source→canonical/pinned-base-game/provenance-only/blocked disposition. No required unsupported resource is silently omitted. Reuse the old inventories as completeness assertions.|
|2. Canonical resource closure|Extend the accepted source-preserving converter only for actually encountered unsupported dialects, with source/numeric/byte-complement tests. Typed material/texture, terrain, forest and other consumers resolve into the same level. Preserve all nonidentity physics/material fields. Reject unresolved required references.|
|3. Complete scene and collision control|Preserve source object geometry/fields/relative transforms and both spawns. Include350VisibleMeshFinal instances,657None and the dedicated `collsision.dae`/`colmesh-1`/`road_invisible` object with omitted collisionType. Do not replace its collision semantics with visible-road geometry or a floor.|
|4. Forest and terrain ownership|Emit the full44,024placements and20definitions with preserved transforms/ctxid/wind/physical fields and canonical mesh/material dependencies under one Forest manager. Retain the original flat terrain resource, dimensions/scale/material relations; no new relief or substitute support.|
|5. One world controller/environment|One project-owned controller with explicit Akina stage context, scoped canonical material sets and object-reference adapters. One LevelInfo/sky/time/weather/audio owner. Retain/document original dry/wet/ground/audio/AI/gameplay contracts; unresolved required behavior blocks complete acceptance. Do not run a foreign level system or concatenate original controllers.|
|6. Independent static gate|Source-to-output review proves every scene/forest/AI/spawn mapping, complete dependency closure, registry continuity, geometry/collision/material preservation, deterministic private packaging and explicit technical ownership. Only then prepare a fresh native scope.|

Do not blindly materialize the old preparation's694omitted spatial positions as origin; preserve source omissions or establish native default semantics. SimGroups do not implicitly transform child world coordinates. Source checkpoint/waypoint semantics remain Unknown despite no packaged checkpoint objects being found; preserve all AI DecalRoad nodes/widths, both spawn metadata records and controller/race leads.

## Known blockers to resolve inside that scoped preparation

- The current bounded converter is not a complete-stage importer. Existing evidence includes lines/polylist and the satellite mesh's4,096ambiguous polygons; unsupported XML must receive targeted handlers/tests or an explicit blocker, never normalization/drop/re-export to make a build pass.
- The existing Akina dependency graph has seven unresolved same-package path occurrences. Resolve actual required runtime dependencies; retain inactive authoring data only with explicit provenance/disposition justification. Do not assume missing authoring paths are automatically optional.
- Terrain is a flat256²v9resource, maxHeight0, squareSize14, with all stored heights/layers constant. Its native semantics and full-stage alignment still require evidence; it cannot be replaced or deleted on the strength of the small-road result.
- Forest materials, TerrainMaterial, controller-managed/global materials and other direct consumers are not established by TSStatic carG/road tests. Each requires its own typed registration and dependency contract.
- Original CK Map Controller2.3 derives current-level paths, scans global materials/objects and uses reserved environment names. The old metadata remapping does not implement a canonical centralized controller or prove equivalent behavior.
- Akina's huge skybox bounds (approximately±2,048km),10kmvisibility and large ambience volumes require inspection for culling/precision/resource costs. No source geometry/LOD may be shrunk/deleted as an undocumented optimization. FPS/RAM/VRAM remain unmeasured.

The full source-cited engineering note is `reports/p23_next_akina/NEXT_MILESTONE.md`; its paths/counts are from existing manifests, not a new audit. Unknown/private-local rights and immutable originals remain in force.

## Later separately approved native control

After a complete candidate passes independent static review, prepare fresh isolated bootstrap plus one complete Akina session, with the same proven native context and a new package/profile/hash. Verify full resource/forest discovery, both spawns/terminals, representative road/barrier/forest contact, actual terrain/environment/controller behavior, AI/gameplay references and all source/protected integrity. Record load/resource measurements only where actually collected. Any unsupported required subsystem prevents a complete-stage pass.

Complete Akagi coexistence in **that same authored level** follows as its own gate, then eventual physically continuous connectors/all twelve stages. No native full-stage start, conversion implementation, additional map, portal, mission switch or procedural environment is authorized by this recommendation. P2.3 stops after its Pair result.
