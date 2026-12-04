# P2.2 full-stage assembly preparation

**Observed / Proposed — 2026-11-07. No game launch or runtime staging.** Two complete deterministic metadata candidates now exist under ignored `build/p22/preparation02/{control,pair}`. They retain every source scene object and forest placement, but are **deliberately not runnable packages**: controllers, global ownership, shared materials and reserved names still require supported integration decisions and targeted evidence. Neither a successful road-pair test nor these static checks establishes full-stage compatibility.

**Subsequent P2.1B evidence:** the separately approved material order_ab fixture has now demonstrated a hybrid shared definition (Akagi common maps plus retained Akina opacity), not isolation. See `P2_1B_CHARACTERIZATION_RESULT.md`. No full-stage staging/launch has occurred and no full-stage blocker is silently waived by that characterization. The next proposed material gate is supported per-instance skin isolation, requiring a new concrete scope and approval.

## Architecture and output contract

The final world is **one loaded BeamNG level containing all 12 original stages and generated connecting environments in one world coordinate system**. Physically connected roads must allow uninterrupted driving. Multi-map transitions, loading screens, portals and teleportation are excluded. Development control levels do not change this requirement. In-level culling/LOD or background resource management must preserve that one-mission architecture; no unverified streaming API is proposed here.

`tools/p22_stage_assembly.py` reads immutable ZIPs in memory, accepts versioned `configs/p22_stage_assembly.json`, seed 2201, the P1 geometry/dependency catalogs and an empty output directory. It refuses source-hash/catalog-identity mismatches, unsupported scene classes, stage scaling, nonfinite coordinates, nonzero yaw and output overwrites. Build ledgers hash every generated file, and source ZIP hashes are checked before and after generation. Files contain third-party metadata and remain private/ignored.

| Candidate | Scene records | TSStatic instances | Forest placements | Forest types | Status |
|---|---:|---:|---:|---:|---|
| Complete Akina control | 1,047 | 1,008 | 44,024 | 20 | Prepared, not stageable |
| Complete Akina + Akagi pair | 2,448 | 2,362 | 69,337 | 35 | Prepared, not stageable |

No source object, checkpoint record, collision object, terrain or environment record was silently dropped. Each candidate contains `prepared_scene.jsonl`, `prepared_forest.jsonl`, `prepared_forest_types.json` and per-stage manifests for all source members, dependency graph, original material definitions, ground types, controllers, forest source-file ranges, terrain and name/ID remapping. Original and name-remapped `info.json` metadata are retained separately as manifests. Nonstandard scene filenames, no loader `main/` hierarchy, no executable `mainLevel.lua`, no active `info.json` and no ZIP prevent confusing these candidates with a verified generated level.

## Observed source scope and dependency closure

| Resource | Akina | Akagi | Combined |
|---|---:|---:|---:|
| Scene records | 1,047 | 1,401 | 2,448 |
| TSStatic | 1,008 | 1,354 | 2,362 |
| SimGroup | 10 | 11 | 21 |
| DecalRoad / AI records | 1 | 10 | 11 |
| SpawnSphere | 2 | 2 | 4 |
| TerrainBlock / Forest | 1 / 1 | 1 / 1 | 2 / 2 |
| ScatterSky / LevelInfo / TimeOfDay | 1 / 1 / 1 | 1 / 1 / 1 | 2 / 2 / 2 |
| CloudLayer | 3 | 3 | 6 |
| Precipitation / ForestWindEmitter | 1 / 1 | 1 / 1 | 2 / 2 |
| SFXEmitter / SFXSpace | 3 / 3 | 3 / 3 | 6 / 6 |
| SpotLight / PointLight | 9 / 1 | 7 / 1 | 16 / 2 |
| DAE members | 744 | 611 | 1,355 |
| Material dictionary definitions, all classes | 81 | 77 | 158 before conflict handling |
| ZIP members | 1,058 | 860 | 1,918 |
| Compressed source archive bytes | 300,953,102 | 253,634,036 | 554,587,138 |
| Uncompressed member bytes | 809,110,363 | 594,497,098 | 1,403,607,461 |

These are serialized/file counts, **not resident RAM, VRAM, draw calls or FPS estimates**. P1 geometry counts are 1,319,761 / 1,045,132 instantiated DAE triangles before scene repetition; those totals include asset detail/collision geometry and are not runtime-visible triangle counts. Full source-member inventory hashes every member, including resources not proven reachable at runtime. No geometry, texture or terrain binary is copied into the prepared candidate. Source ZIPs remain immutable dependencies.

The complete P1 dependency graph is preserved in each candidate, including every TSStatic shape edge, DAE material-slot link, material texture candidate, forest type, symbolic material edge and lexical Lua lead. Same-package unresolved path occurrences are 7 Akina / 11 Akagi; these are leads, not confirmed runtime errors. They include external terrain/cloud textures, terrain authoring heightmap, license-font page, satellite authoring path, and four Akagi plant texture references. Several may be inactive or base-game-resolved. No fabricated repair is applied.

## Coordinate transforms, names and reference preservation

**Proposed technical placement, not artistic approval:** Akina translation `[0,0,0]`, Akagi `[4760.9279,0,0]` metres; yaw 0°, stage scale exactly 1. Original per-instance scales and rotation arrays remain unchanged, including nonuniform scales and nearly identity terrain matrices. This gives 1,000 m between source core-static X bounds after excluding skybox/distant-view assets. It does not separate all backgrounds, sound volumes or visibility ranges.

Every spatial object's own serialized world position receives the translation, including TSStatic, collision TSStatics, terrain, spawns, AI DecalRoads, local lights/audio and weather objects. Every DecalRoad node receives it **once**; node widths and other components remain unchanged. Every forest `pos` receives the same translation. No SimGroup transform is used. Organizational group names and `__parent` links are remapped independently.

The general mathematical placement contract is `p_world = Rz(yaw) p_stage + t`, with source object orientation composed consistently once serialization is established. **Nonzero-yaw serialization is currently rejected.** P1 used a row-major analysis convention; road-probe spawn evidence does not validate general pitched/rolled object or forest matrix composition. Translation-only technical placement satisfies the user constraint and avoids inventing this engine detail. A later targeted yaw fixture must compare known non-axis-aligned TSStatic/forest/spawn positions and orientations before enabling yaw builds.

Omitted source spatial positions are explicitly recorded: 694 Akina / 572 Akagi. Preparation materializes their assumed origin plus translation; native default semantics remain a gate before activation. This is recorded, not presented as runtime verification. Scale, collisionType (including omission), decalType, render/hidden flags, meshCulling, source shape paths and every unrecognized non-reference field are retained. All original road geometry/banking/collision/material slots are untouched.

Every scene record receives a deterministic name `p22_<stage>_<hash(member:line)>` and UUID5 derived from seed/stage/member/line. This handles anonymous records and each stage's **internally duplicated SpawnSphere persistent ID** without merging the two spawns. Cross-stage name/ID collisions are eliminated in preparation. Identity is never based on old persistent ID alone.

`__parent` and uniquely resolved `cloneOrigin` fields are remapped; source spawn names in defaultSpawnPointName/spawnPoints are remapped to the generated SpawnSphere names. The original `cloneOrigin:"clouds"` has no same-stage target in both pilots and is retained as an unresolved provenance reference. Other cloud clone references resolve. No arbitrary string substitution modifies VFS paths, material slots or Lua. Original minimap coordinates/previews are retained only as provenance: combined minimap semantics are unresolved and are an explicit packaging blocker.

The eventual loadable hierarchy must provide exactly one reserved `MissionGroup`, the chosen `theLevelInfo` owner and the required player-spawn discovery structure, with documented aliases/adapters. Current preparation namespaces **all** original records and therefore intentionally cannot be dropped into the engine. Reserved-root reconciliation is still work, not an implicit loader assumption. Official JSONL documentation describes recursive group-folder loading; organizational groups are not a substitute for explicit world-coordinate updates. [BeamNG object files](https://documentation.beamng.com/modding/levels/level_formats/items/)

## Forest placement and materials

All 69,337 forest records are preserved in source-file/line order, with exact original rotation/scale/ctxid and shape relationships. Type/name/internalName are deterministically namespaced and each placement `type` is updated to match. Definitions retain original `shapeFile`, wind and physical fields. Per-source placement-file offset/count/hash manifests allow attribution back to every original record. Source forest types resolve within the original ZIPs.

**Proposed:** eventually register a merged current-level managedItemData dictionary and transformed placement files under the new level's `art/forest/` and `forest/`. One combined Forest manager is the preferred investigation direction; replacing two source managers with one is an explicit technical ownership change that needs a native count/appearance/contact/wind test. Both original manager records remain in preparation until that policy is implemented. Installed 0.40.5 `lua/ge/extensions/core/forest.lua:9–16` selects the first Forest class instance and caches its ID, so duplicate managers cannot be assumed independently scoped. The official format links type/internalName and world-position placements in current-level folders. [BeamNG forest data](https://documentation.beamng.com/modding/levels/level_formats/forest/)

Full-stage material strategy preserves mesh slots and source ground types. Emit selected actual source definitions into an explicit current-level metadata bridge only after checking their entire reachable consumer graph; VFS meshes/textures remain in immutable dependencies. Stage-specific names can remain unchanged. Folder namespaces alone do not isolate globally conflicting mapTo/name pairs. Shared definitions must be equivalent in actual referenced payloads or receive an applicable, runtime-proven per-instance mechanism. `MI_Comn_car_A_00` and its Akina opacity difference are the first P2.1B gate. No material-order workaround or silent mesh-slot rewrite is accepted.

Each candidate retains **all original material definitions** independently, not a merged last-wins dictionary. Ground association reports preserve 19 Akina / 23 Akagi explicitly ground-typed definitions (all families, not just road materials), including exact capitalization. Neither ZIP supplies groundModels JSON. Installed common ASPHALT_OLD/CONCRETE resolution and the scoped road-pair evidence support investigation, not complete wet/dry/forest/barrier physical equivalence. Ground-type omission on some collision/marking materials stays omission.

## Terrain and environment ownership

**Observed:** both `.ter` files have SHA-256 `cec7446f08428f7dd5fb1bb06ccbfe4d0630c104f7e757ab3b519cef80a11104`, v9, grid 256, 65,536 identical stored height values 16384, all layer indices 0, one declared material. Both terrain metadata files name ASPHALT. Source TerrainBlocks use squareSize 14, maxHeight 0, nominal 3,584 m footprint; positions Akina `[-752.116699,3202.08301,0]`, Akagi `[-752.116699,3202.08301,-155]` before placement. They do not encode the mountainous road relief. Native maxHeight=0 handling, terrain-material resolution and interaction with other colliders remain Unknown.

Terrain binaries remain dependencies, not regenerated landscapes. The official class distinguishes terrain sizing from normal object scale and stresses preserving position/squareSize/maxHeight and alignment with roads/forest. It does **not** establish that arbitrarily many independently transformed terrains or source global lookups work in this target build. [BeamNG TerrainBlock](https://documentation.beamng.com/modding/levels/level_classes/terrainblock/)

**Proposed technical ownership:** one Akina-owned LevelInfo/sky/TimeOfDay/cloud/weather/global-audio policy for the pair, while preserving stage-local road/scenery/local lights/audio and terrain resources. This is a technical test substitution for two incompatible global environments, not a claim to preserve both source lighting/weather behaviors simultaneously. Original environment records stay in manifests. Candidate policies to investigate are: retain both source TerrainBlocks under unique names if native behavior supports them, or an explicitly documented single-owner terrain arrangement if the other source plane is proven nonessential to driving/scenery. Neither may be silently dropped. Any further owner decision must be backed by actual terrain/controller evidence; no new artistic weather choice is needed now.

Both scenes contain very large SFXSpace volumes (Akina includes scale `[10000,10000,1000]`), 10,000 m LevelInfo visibility and distant/sky meshes. Akina all-static AABB extends about **±2,048 km** due to the original skybox; Akagi all-static bounds span approximately 41.1 × 34.2 km. Their retained bounds overlap at the proposed 1 km core gap. Precision, culling, fill cost, duplicate distant landscapes and overlapping ambience require native inspection; moving stages farther apart to separate a 4,096 km skybox would not be a plausible solution. Do not shrink/delete source geometry without a separately documented test substitution.

## Controller and gameplay limitations

All supplied Lua members are inventoried by hash and line-numbered lexical leads without execution or copying into an active level. Both mainlevel controllers are CK Map Controller 2.3. They derive `/levels/<current identifier>/`, scan materials/scene objects globally, use `scenetree.tod`/theLevelInfo/thunder names, manipulate material groundType/roughness for wet/dry modes and write derived tables. Their original current-level paths would change in the new level. Namespacing scene objects alone cannot fix those assumptions.

Exact source evidence: Akina mainlevel.lua lines 188–194 / Akagi 179–185 establish current-level context; `theLevelInfo` lookup line 167 in both; Akina 308/1002 and Akagi 277/850 use global tod; wet material writers Akina 555–609 / Akagi 403–457; waypoint save/editor leads Akina 667–730 / Akagi 515–578. Some lexical leads are inactive/commented code. No full call-graph or source-controller behavioral equivalence is claimed. Installed server.lua:194 and core/environment.lua:365,1217–1225 also use global theLevelInfo conventions; local fingerprints are in `reports/p22/installed_evidence.local.json`.

**Proposed:** one explicitly scoped coordinator, stage-context path lookup and generated name/reference adapters; restrict scene/material enumeration to each stage and centralize environment/weather ownership. Preserve original controller behavior contracts before porting any logic. No controller adapter is implemented in this preparation, and no deprecated/native API is invented. Source original baselines demonstrate loading/driving, not every editor/weather/controller path.

No packaged BeamNGWaypoint/checkpoint objects or waypoint-data/scenario records were found by P1's complete inventory, while controllers contain waypoint editor/save leads and info.json advertises races. Checkpoint semantics remain **Unknown**, not “removed” or “unnecessary.” Every source scene record and member remains represented so later evidence can resolve that question without data loss.

## Performance investigation and runtime gates

No FPS, RAM, VRAM or load-time measurement is invented. Likely investigation targets are combined forest population, repeated source TSStatic meshes, visible-mesh and separate colmesh collision construction, all material/texture residency, enormous background bounds, terrain/global discovery and load-time cooker/cache activity. Preserve existing asset LOD/culling metadata first. Inspect actual LOD selection, forest cells, distance culling and per-stage object visibility before proposing source-independent optimization; no source LOD/collision edit is implemented.

Earliest meaningful next runtime gate is **P2.1B's reachable material-isolation fixture**, not a blind full-stage pair launch. Only after its evidence and ownership blockers are addressed should a separately authorized native sequence be prepared:

1. Fresh isolated profile menu bootstrap; confirm effective current userpath/default D3D12/exit0, no other mods and source/protected integrity.
2. Complete Akina generated-level control with its original forest/terrain/controller policy explicitly specified. Verify object/forest counts, both spawns/terminals, representative road/barriers/material ground types, large backgrounds and logs. Stop on failure, preserve evidence.
3. Same new level containing complete Akina+Akagi, same policy plus material isolation and explicit transformed forest/AI/spawn references. Confirm one mission lifecycle and both complete stages, not just the old road patches; repeat key checks and measure desktop resource/load behavior if tooling supports it.

These are **future gates, not launch authorization**. Exact native launcher/flags must reuse the proven Bin64 context and pinned executable only after root preparation verifies current installation and fresh-profile integrity. No generated package from `build/p22/preparation02` is eligible for staging, and the native scripts must reject `runtime_ready:false`. Subsequent connector acceptance must demonstrate physical uninterrupted travel within that same mission; development fixture camera placement is not world travel.

## Reproducibility and verified static results

Final coordinator suite: **108 tests passed** in 53.415 s, including all eight stage-preparation tests. Independent QA passed 18 direct original-to-prepared comparisons; its final comparison also verifies all 38 preparation02 ledger entries. See `reports/p21b_p22_qa/final_review.md` and `P2_1B_RUNTIME_PREPARATION.md`. No runtime staging or launch occurred. Both complete candidates remain explicitly unstageable rather than silently omitting unresolved functionality.

From repository root:

```powershell
python tools/p22_stage_assembly.py --source-dir '../Initial D The Arcade Map Ports' --p1-dir reports/p1 --config configs/p22_stage_assembly.json --output build/p22/reproduction01
python -m unittest discover -s tests -p test_p22_stage_assembly.py -v
```

Use a new empty output directory for each reproduction. The final preparation02 ledger covers 38 files plus the ledger itself. **Verified by test: all 8 dedicated tests passed in 18.144 s** using the commands above; the earlier run exposed a test assumption that Akagi had minimap metadata, and the corrected test verifies its actual absence is preserved. Tests use the actual supplied pilot archives (skip with an explicit reason if unavailable), compare every source scene record's protected fields, all 69,337 forest placements/type/shape links, all AI nodes/widths, duplicate-ID remapping, parent references, spawn metadata, rejected yaw/scale and two independent byte-identical complete builds. Test success proves those static operations only. Runtime/visual/physical compatibility remains unverified for these complete candidates.
