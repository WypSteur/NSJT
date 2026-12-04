# P2.4 — Akina canonical import implementation

2026-11-13. **Implemented and statically verified; complete-stage runtime release is blocked.** No BeamNG start, runtime staging, installation edit, connector or new landscape was performed. The deliverable is a complete-source engineering compilation, not a falsely certified complete Akina runtime package.

The final architecture remains one self-contained authored `not_so_japan_toge` level for all twelve stages, with one world frame/controller and eventual uninterrupted physical roads. Immutable originals are inputs, not production runtime mounts. This Akina control uses translation `[0,0,0]`, yaw0 and scale1. No artistic placement decision is implied.

## Implemented outputs

The reviewed engineering compilation is `build/p24_akina/release02`. `release01` is retained as the initial integrated engineering build; `release03` is a repeat of release02. These directories are ignored by Git and restricted to private local experimentation. Unknown rights are unchanged.

| Source scope | Generated disposition / verification |
|---|---|
|1,058 file members, plus70 ZIP directory entries|All1,128 entries have one explicit source disposition, original digest, output relationships and reason. The older1,058 count excludes directories; it was not a lost-resource discrepancy.|
|744 DAE members|All converted using source-located attribute/image-URI spans. All numerical/geometry/topology/UV/normal/color/matrix/LOD text and every other byte are protected.|
|1,047 scene records /1,008 TSStatic|All emitted in a recursive, case-consistent hierarchy; deterministic names/UUIDs and reference adapters. No record silently dropped.|
|350 Visible Mesh Final /657 None /1 omitted collisionType|Source declarations and omissions retained, including the dedicated `collsision.dae` chain. No support floor or replacement collision surface.|
|694 spatial records without source position|Position omission retained. Native default semantics remain Unknown; no origin inserted.|
|44,024 forest placements /20 types|All instances retain order, positions, rotations, scale, ctxid and other attributes. All type/shape relationships and wind/physical properties retained. One `theForest`.|
|81 material-definition source entries|79 ordinary Material/CubemapData source definitions converted; two TerrainMaterial entries retained with explicit blocked disposition. Equivalent source aliases can share a canonical definition;79 is not the number of unique runtime definitions.|
|204 DDS /44 image /10 audio source payloads|Payloads unchanged; proven-equivalent resource sharing does not merge scene/forest placements. Native registration of previously untested consumers remains Unknown.|
|Terrain|Exact source `.ter` bytes and original TerrainBlock fields retained. TerrainMaterial registration deliberately deferred, not guessed.|
|Both original spawns /AI route /parking sites|Spawn metadata and object references remapped; all AI nodes/widths and parking transforms retained at identity placement. Parking names receive an Akina prefix.|
|Source controller and optional data|One project-owned scoped read-only freeroam controller replaces execution of the foreign level controller. All25 source functions/six callbacks,9 wet records and3 emission records have a behavior disposition.|

The generated engineering tree contains1,102 files (762,837,283 serialized bytes in release01; these bytes are storage size, not measured RAM/VRAM). There is **no runtime ZIP** and no completed-profile reuse. `NOT_RUNTIME_READY.txt`, manifest flags and the native preflight enforce that boundary.

## Code and manifests

- `tools/p24_assets.py`: typed canonical media/material/cubemap/mesh dependency conversion; extends the accepted registry without reassigning its48 resources/52 source mappings.
- `tools/p24_dae.py`: separate versioned extension; accepted P22 converters remain unchanged. Supports actual multi-material meshes, triangles, unmaterialed lines, shared input offsets, unused valid material bindings and4096-quad satellite polylist. No triangulation/re-export.
- `tools/p24_scene.py`: complete scene compiler, source-field omission preservation, collision/reference/name/UUID ledgers and reserved ownership.
- `tools/p24_forest_terrain.py`: all forest instances/types and exact terrain; fail-closed typed terrain handling.
- `tools/p24_controller.py`: one scoped world context, read-only diagnostics and explicit disabled-operation contracts.
- `tools/p24_base_game.py`, `tools/p24_ground_models.py`: byte-backed installed declarations and physical-association evidence, with engine/FMOD boundaries left Unknown.
- `tools/p24_build.py`, `configs/p24_akina.json`: one deterministic integration entry point and release gate.
- `tools/p24_verify.py`: source-versus-generated verification of meshes, scene, forest, materials, media, terrain and registry continuity.
- `tools/p24_runtime.py`, `tools/p24_native_preflight.ps1`: read-only runtime gate; blocked artifacts cannot be staged/launched by these tools.

`build/p24_akina/release02/manifests/` contains `source_disposition.json`, `assets.json`, `scene.json`, `forest_terrain.json`, `typed_resources.json`, `controller.json`, `ground_models.json` and `base_game.json`. The append-only registry is `registry.json`; complete generated scene/assets are under `engineering_tree/levels/not_so_japan_toge/`. Unsupported/editor/CK/license-plate metadata is retained byte-for-byte under `source_metadata/`, outside runtime discovery. This retention is not an assertion that optional source behavior works.

## Remaining blockers by actual usability impact

There are seven blocker records describing five distinct contracts; duplicate scene/base-game records for the same reference are intentional provenance, not seven separate missing assets.

| Impact | Observed issue | Required resolution |
|---|---|---|
|Complete-stage release /terrain appearance and contact|Two source TerrainMaterial definitions share internalName `ASPHALT` and persistentId. One points to absent `levels/st_kamuro_judge/art/terrain/LookImTerrainLOL.dds`; the current Akina516-byte texture exists. The `.ter` contains only the lookup `ASPHALT`.|Establish the source's actual selected terrain material and supported canonical disposition; do not choose by dictionary/load order or silently delete the duplicate. Until then no active terrain definition is emitted.|
|Environment fidelity /closure|CloudLayer `testclouds1.cubemap0 = cubemap_ckmorning` has no verified source/installed definition.|Establish whether it is an effective native field/dependency or source metadata; retain the value meanwhile. No replacement cubemap invented.|
|Local ambience /closure|Exact `event:>Ambient>3D Shared>Airplanes` declaration cannot be proved from inspected opaque FMOD banks.|Native source-event evidence or supported exact event lookup. Preserve the source emitter; do not substitute an unrelated event.|
|Source cloud provenance; effect Unknown|`cloneOrigin = clouds` has no source object target.|Keep original value; determine native significance before calling it inert or fixing it to a different cloud.|
|Disabled optional bigmap feature|Satellite DAE embeds missing authoring URI `/mnt/Data_SSD/gry/etko/akagi_sat.png`.|Retain explicit unavailable edge; source `rastMat` cooked Akina satellite texture DOES exist. Source satellite object remains hidden, render-disabled and collision None. No invented raster or geometry removal. Source bigmap equivalence remains blocked.|

Dynamic weather/wetness, day/night/emission, source bigmap swapping, editor persistence and advertised race/checkpoint functionality remain separately disabled or Unknown. Their complete source contract is retained. They are not reported as proven failures of ordinary dry freeroam, nor silently counted as implemented behavior.

## Verification and limits

Commands run from this repository:

```powershell
python tools/p24_build.py build --output build/p24_akina/release02
python tools/p24_build.py build --output build/p24_akina/release03
python tools/p24_build.py verify --output build/p24_akina/release02
python tools/p24_verify.py --output build/p24_akina/release01
python -m unittest discover -s tests -v
python reports/p24_independent_qa/review_build.py
python tools/p24_ground_models.py
```

The independent checker imports no production compiler. Its release02 result is `reports/p24_independent_qa/result_release02.json` / `REVIEW_RELEASE02.md`:27/27 comparisons passed across all744 DAE,1047 scene records,44024 forest instances,20 types, media/terrain, material preservation and prior registry continuity. Root deep verification independently passes the same full source counts for release01. Exact final suite/repeat/integrity results are recorded in `P2_4_VERIFICATION.md`.

All13 source archives remain SHA-256/size/mtime identical. Prior runtime/build evidence is retained. The historical protected-file snapshot predates the pause:23 existing entries changed and31 entries were added (35→66 files), with all observed current mtimes before the November13 resume discovery. That historical comparison is **not Passed** and no actor/cause is inferred. No repair/restoration was attempted. A new66-file current snapshot and subsequent comparison are identical over the later static-work interval; this does not erase the historical drift. See verification evidence.

No complete-stage engine import, forest rendering, terrain contact, controller equivalence, frame time, load time or RAM/VRAM has been measured here. The accepted P2.3 small-road result remains bounded evidence only. Do not stage this engineering tree as complete Akina.
