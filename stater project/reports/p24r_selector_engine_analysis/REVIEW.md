# Independent installed-engine selector diagnosis

2026-11-13. Read-only investigation of the failed complete-Akina Candidate. No source/tool/build/profile changes, staging, game launch or retry.

**Verified causal metadata defect:** the four absolute `info.previews` paths are re-prefixed by the installed level catalog. The configurator validates these resulting nonexistent files and explicitly resets the selected map to West Coast. This is a selection failure before Akina scene loading, not observed failure of its geometry, forest, terrain or controller.

## Exact installed branch

Paths below are relative to `D:\SteamLibrary\steamapps\common\BeamNG.drive`.

1. `lua/ge/extensions/core/levels.lua:122–128`: when `info.previews` is a nonempty table, every image is unconditionally changed to `l.dir .. '/' .. img`. Absolute project VFS paths are not exempt. `:140–149` similarly prefixes each spawn preview and uses `_preview.png` only as an image fallback. `:170–173` prefixes `minimap[*].file`.
2. `core/levels.lua:138–155`: a spawn entry whose `objectname` equals `defaultSpawnPointName` receives the default flag. Both generated object names match actual generated SpawnSphere records, and the default matches the first entry. There is no requirement here to add `info.id`, a spawn `id`, or `info.type`.
3. `lua/ge/extensions/ui/gameplaySelector/tileGenerators/levelTiles.lua:8–25,30–39,43–83`: spawn tile identity comes from the object name; the tile generator itself assigns `type='freeroamSpawnpoint'` and constructs its tile key. `:185–211,274` constructs the detailed tile. Source object-name remapping is coherent in the failed candidate.
4. `lua/ge/extensions/freeroam/freeroamConfigurator.lua:413–453`: `fetchSpawnPointTile` resolves that spawn identity and obtains details. At `:449–452`, it replaces the detailed tile's `validationFiles` with `buildLevelValidationFiles(level)`.
5. `freeroamConfigurator.lua:354–365`: this validation list contains **every enriched level preview**, followed by the entry point (`level.fullfilename`). It is not merely a list of collision/scene resources.
6. `freeroamConfigurator.lua:1743–1759`: `validateFiles` calls `FS:fileExists` for file-shaped paths and fails on a missing entry. Each of the four doubled preview paths is absent from the package; the intended canonical image payload itself is present.
7. `freeroamConfigurator.lua:1763–1775`: a non-null tile with failed validation emits `Spawnpoint validation failed, fetching tile`, fetches the defaults and resets `currentConfiguration.levelName` and `spawnPointName`. The defaults at `:195` are `west_coast_usa` and `spawns_industrial`.

This exactly explains the observed warning and fallback. The four-argument Lua signature warning explicitly says execution proceeds. The actual `setSpawnPoint` definition at `:1715` accepts level/spawn/key/routeName; the observed subsequent fetch and validation branch establish that this warning did not prevent reaching the failing validation. No signature/engine modification is indicated by the evidence.

## Runtime corroboration

Frozen log: `reports/p24r_candidate_runtime02/session_candidate01/runtime/beamng.log`.

- Line237 mounts `/mods/not_so_japan_toge.zip`.
- Lines279–280 show a missing doubled preview request: `levels/not_so_japan_toge//levels/not_so_japan_toge/art/canonical/image/...jpg`.
- Lines283–284 fetch the correct canonical level and mapped upper spawn, then emit the exact validation-failed warning.
- Lines294–300 and later repeat that sequence; the lower mapped spawn is also fetched and rejected at lines987–990.
- Actual level-loading records are West Coast; the canonical Akina mission is not observed loading. User actions stayed within the selector/fallback problem, so no full-stage native acceptance can be inferred.

The exact line-numbered selected timeline is retained in `raw_log_timeline.local.json`. Installed-file hashes and frozen package/log hashes are in `review.local.json`.

## Minimal source-preserving metadata correction

Retain both mapped spawn identities, default selection, scene compiler outputs and canonical image payloads. Express only the seven level-catalog image fields **relative to the authored level directory**:

- Four `previews[*]`: `art/canonical/image/<existing-id>.jpg`.
- Two `spawnPoints[*].preview`: `art/canonical/image/<existing-id>.jpg`.
- One `minimap[*].file`: `art/canonical/image/<existing-id>.png`.

`proposed_info.local.json` shows the exact metadata-only result. All seven targets exist in the failed package at the correctly enriched paths. The four originally enriched level preview paths are all absent, giving a deterministic static reproduction of the failed validation predicate.

**Preview distinction:** the doubled level previews are a direct selection blocker because they enter `validationFiles`. The missing `_preview.png` is a separate fallback-image request caused by invalid spawn preview paths; under the traced branch, that fallback alone is not the level validation list. Correct relative spawn previews resolve to existing images, so adding new `_preview.png` artwork is unnecessary for this bounded correction. The minimap also needs its relative reference corrected, but it is not in `buildLevelValidationFiles`.

Original Akina uses relative names for all these fields (`gameproject_akina_preview.jpg`, `spawn_default.jpg`, `minimape.png`, etc.). Accepted P2.3 road metadata omits explicit level previews and relies on the catalog's existence-checked image fallback; therefore its successful selection did not verify arbitrary absolute `info.previews` references.

**Unknown until a separately approved future session:** successful selection/load of corrected metadata, full canonical scene import, complete forest/terrain rendering and physical contact. No game or installation repair, scene-object rename, material rewrite or source asset change is supported by this selector failure.
