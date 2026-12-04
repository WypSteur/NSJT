# P2.4R targeted terrain evidence review

2026-11-13. Read-only source/installed-code/history investigation; no game start, staging, editor initialization or protected-file change.

## Conclusion

**Observed:** the original Akina session actually encountered a native `TerrainMaterial::onAdd` internal-name collision for `ASPHALT`. This is not merely two unused JSON entries. **Unknown:** which Material object the TerrainBlock selected, whether either object retained fields from the other, and whether 0.40.5 behaves identically to the historical 0.40.4 session. Static evidence does not authorize selecting the available-texture definition as the winner.

A single targeted native original-source session is needed after an isolated bootstrap. Query the material object returned directly by the loaded TerrainBlock, rather than inferring from the global registry. No driving, editor, repair, source-controller edit or material mutation is needed.

## Exact source evidence

`terrain_evidence.json` retains exact definition text, source-member hashes, parsed terrain metadata and byte-backed installed snippets. Its reproducible collector is `python reports/p24r_terrain/collect_evidence.py`.

Original definitions are both in `levels/gameproject_akina_day_dry/art/terrain/main.materials.json`, not two separately ordered source files:

| JSON key | internalName | persistentId | diffuseMap | groundmodelName |
|---|---|---|---|---|
| `ASPHALT` | `ASPHALT` | `51011c0e-adbb-44f0-8f9e-6d4592296b43` | `/levels/gameproject_akina_day_dry/art/terrain/LookImTerrainLOL.dds` | `ASPHALT` |
| `ASPHALT-51011c0e-adbb-44f0-8f9e-6d4592296b43` | `ASPHALT` | same | `levels/st_kamuro_judge/art/terrain/LookImTerrainLOL.dds` | `ASPHALT` |

The Akina member exists. The st_kamuro_judge member is absent from Akina. This presence difference distinguishes definitions for observation, but proves neither effective selection nor obsolescence.

The version9 terrain contains exactly one material name `ASPHALT`, 65,536 layer cells all index0, and flat stored height values16384. Its196,625 source bytes hash to `cec7446f08428f7dd5fb1bb06ccbfe4d0630c104f7e757ab3b519cef80a11104`. The terrain companion names the same material. Scene source `main/missiongroup/level_objects/items.level.json:5` identifies `theTerrain`, source position[-752.116699,3202.08301,0], squareSize14, maxHeight0 and original near-identity rotation. Nothing here identifies which duplicate native object backs index0.

## Registration and historical evidence

Installed `lua/ge/server/server.lua:199–224` recursively discovers level material/data files, sorts file paths and calls `loadJsonMaterialsFile`. Its native implementation is not exposed in inspected Lua. Sorting paths establishes inter-file order only; it does not establish key traversal, duplicate object reuse or internal-name lookup semantics within this JSON dictionary. Do not substitute Python dictionary order or JSON text order for native proof.

Preserved `reports/p2/akina/session01/runtime/beamng.log:479` logs the collision at155.34717s. At155.34765s object loading starts; line481 logs one TerrainBlock loaded. No effective terrain diffuseMap/object ID/provenance is recorded. This history is from BeamNG0.40.4, whereas the requested new reference will use the currently pinned0.40.5 executable. No claim about0.40.5 selection follows from the earlier warning alone.

## Supported read-only observation

Installed `lua/ge/extensions/editor/rallyEditor/drivelineTab.lua:630–641` directly demonstrates:

- `terrain:getMaterialCount()`.
- Native **zero-based** `terrain:getMaterial(i)` and `terrain:getMaterialName(i)`.
- Returned material `getGroundmodelName()` and `getInternalName()`.

Installed `editor/terrainEditor.lua:912–941` independently uses `terrainBlock:getMaterials()` as a Lua `ipairs` list, obtains each material internal name, and compares direct `getMaterial(k-1)` object IDs. The Lua list index is one-based; the native material index is zero-based.

Installed `editor/terrainEditor.lua:679–702` reads `getFileName()`, `getDiffuseMap()`, normal/detail/macro maps, physical ground name and material scale/strength fields. These getters can be called without loading either editor module. `getId()` on actual TerrainMaterial objects is explicitly used by `editor/terrainMaterialsEditor.lua:100–111`. `getField(field,0)` is used there on terrain materials for native properties. Reading `persistentId` through it is proposed generic field inspection; if absent/unsupported it remains Unknown. **Never call `getOrCreatePersistentID()`**, which the editor uses but may mutate state.

`terrain_reference_draft.lua` is a reviewed-input draft for the root runtime tooling, **not staged/authorized or native-verified**. It exposes only a manual `capture()` function. It refuses any different mission, missing/nonunique TerrainBlock, wrong terrain resource, duplicate invocation or implausible material count. It logs the direct selected index0 material plus its raw fields, compares the getMaterials list, and records globally registered TerrainMaterial objects only as supporting context. It has no automatic hooks, timer, creation, save, field setter, findOrCreate or editor calls. Getter errors are explicit Unknowns.

Installed `lua/ge/main.lua:57` adds `lua/ge/extensions/` to module paths; lines354–357 document `extensions.load("my_extension")`. `lua/common/extensions.lua:700–705` implements module-path addition through package.path. These support a manually loaded GE extension from an approved isolated profile. Module discovery or the user console command must still be reviewed by the root preparer; no command or game action was executed here.

## Observation criteria and safe next step

Pass the reference observation only if the original terrain is loaded and direct `getMaterial(0)` produces its selected identity plus a distinguishing diffuseMap. Record exact raw strings, ID, internalName, fileName, persistentId (if exposed), groundmodelName and all available scalar/texture getter fields. A registered global definition alone is insufficient. Both definitions have the same fileName source and persistentId, so those fields alone cannot distinguish them; diffuseMap is the primary discriminating source field.

If direct pointer/getter data are missing, ambiguous or contradictory, classify the result Unknown and stop; do not select a definition by convenience or retry automatically. If the selected object has a native-normalized/fallback diffuseMap rather than either exact source path, record that actual state; it may demonstrate source fallback behavior rather than either untouched definition. A separately approved controlled comparison may then be necessary.

If the selected effective object is established, preserve `.ter` and spatial fields byte-for-byte and register one project-owned TerrainMaterial with that proven effective field set and lookup `ASPHALT`, while retaining both original definitions and the omitted one's proven disposition in source provenance. This is a proposed single-Akina control representation, not a verified all12-stage terrain namespace mechanism or native contact acceptance. Rewriting `.ter` material-name identity for later isolation would require its own justified version9-tail transformation tests and native acceptance; it is unnecessary merely to observe the source.

If the selected native definition actually references unavailable st_kamuro content, do not fabricate that texture or relabel it as equivalent to the Akina payload. The reference result would narrow the blocker, not automatically solve it. Keep the complete-stage release blocked until a source-equivalent or separately approved project-owned disposition is established.
