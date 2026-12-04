# P2.5R — retained empty-group packaging

2026-11-14. **Verified by static tests:** the revised generated scene supplies the missing empty child file without changing any existing runtime payload. **Unknown:** absence of the native loader error until a separately authorized run of the revised package. No game launch, runtime staging, source edit or speculative circle correction is performed by this build.

## Evidence and minimal representation

The frozen P2.5 session log, `reports/p25_runtime02/session_candidate01/runtime/beamng.log:313`, records at44.42968s:

```text
bng::json::deserializeLineObjectsRecursive
Unable to deserialize file .../p25_akagi_c311f6c0187efd790aa4/items.level.json: Path not found
```

The retained Akagi source `cloud` SimGroup is still present in its parent file. Its three original CloudLayer children have explicit dispositions to the three existing Akina-owned world CloudLayers. The retained group therefore has no active children. The P2.5 compiler emits child files only while iterating active records; no record is available to create this group's empty child file. This is a folder-packaging omission, not evidence that a source cloud or scenery resource was silently dropped.

The original group is `levels/gameproject_akagi/main/missiongroup/level_objects/items.level.json:1`. Its child records are the three lines of `.../level_objects/cloud/items.level.json`: `clouds1` → `p24_akina_f76b172a7e1a1bc1105f`, `testclouds1` → `p24_akina_9dc09306d087d5e30ed6`, and `CloudLayer_1` → `p24_akina_49049f7e4390acd0d87b`. The exact original metadata and these active-owner dispositions remain unchanged in `manifests/akagi_scene.json`.

**Observed installed 0.40.5 convention:** `content/levels/template.zip` contains genuine zero-byte child files for `MissionGroup/AIDecalWaypointsGroup` and `MissionGroup/AIWaypointsGroup`. Their parent SimGroup records remain registered. The template SHA-256 is `9a19159c4998b0317bf3c69f812986a4cdf772ca8fa5c3634ea68ca628b47140`. Installed `lua/ge/server/server.lua:241` selects the directory-based scene loader when `main/` exists; `lua/ge/extensions/editor/api/core.lua:120` saves MissionGroup through `Sim.serializeObjectToDirectories`. The recursive native C++ implementation is not supplied as readable source. The exact observed error plus the installed template representation support the bounded repair; they do not substitute for native confirmation.

Read-only comparison also found empty child files in installed `gridmap_v2.zip` and `west_coast_usa.zip`, alongside some groups whose child files are absent. Those other levels were not run. Thus this report does not claim every stock group always has a child file, or that every missing file prevents mission loading. The project adopts complete group-folder closure to prevent the specific observed loader diagnostic while preserving all groups.

The chosen correction is to add exactly this **zero-byte** member:

```text
levels/not_so_japan_toge/main/MissionGroup/p25_akagi_a7c8120e32031b651d44/p25_akagi_cd97805fc6d980e003b0/p25_akagi_c311f6c0187efd790aa4/items.level.json
```

An empty file represents zero child records. It is not an empty JSON object, an extra SimGroup, or a copy of the original CloudLayers. Keeping the source-qualified group preserves its name, UUID, hierarchy and provenance without another reference migration. Removing the group would change accepted scene metadata unnecessarily. No visual/collision/forest/terrain/material resource is altered.

## Deterministic derivative and regression scope

`tools/p25r_scene.py` reads only the pinned P2.5 release03 package/manifest/registry and its verified engineering tree. It rejects a changed input or any missing-group set other than the one known defect. It writes only a fresh `build/p25r_combined/release*` directory, copies the frozen source-completeness ledgers and metadata, adds the empty member and regenerates the package with the accepted sorted fixed-date ZIP convention. All2025 prior runtime payloads remain exact; the revised package contains2026 members. The copied registry retains SHA-256 `56da9665c522a09bb765d00e2291a016e913a7f85574f7d028acecc1787270f7`.

The all-group validator scans every scene record, checks unique names/IDs, parent class/existence, exact parent-folder location and child-file ownership. It finds20 SimGroups and2437 active records, including the one existing nonrendering diagnostic witness. Every group now has its required child file. Original source coverage remains2448records/2362TSStatic/1355DAE/69337forest placements/35types; the twelve documented world-owner substitutions and diagnostic witness are unchanged.

The reusable validator checks every generated SimGroup, not merely the known cloud name. The repair itself is deliberately restricted to the frozen observed defect; a different or additional missing group fails closed and requires an explicit compiler change. Future stage compilers should run this folder-closure validator before packaging rather than rely on active-child iteration to create all folders.

Complete byte preservation of every existing payload covers all canonical mesh/texture/terrain/material data, both terrain identities, all35forest partitions and type definitions, source transformations, AI/spawns and the one project-owned controller. Source archives are never written or staged. The retained source and dependency ledgers are byte-identical, so existing explicit optional-feature limitations remain in force. No circle cause or visual improvement is inferred from this packaging change.

## Verification and native gate

```powershell
Set-Location -LiteralPath 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter'
python tools/p25r_scene.py --output build/p25r_combined/release01
python tools/p25r_scene.py --output build/p25r_combined/release02
python -m unittest discover -s tests -p test_p25r_scene.py -v
```

The build commands reject existing destinations. For later reproduction use new `release*` names; preserve release01/release02 and their package identities. Installed-convention evidence is in `reports/p25r_packaging/installed_conventions.local.json`; each derivative contains `packaging_revision.local.json` and `package.local.json`. Actual test/build/hash results are recorded alongside this report after completion.

**Executed results:** both release01 and release02 completed successfully; their actual ZIP files are byte-identical, SHA-256 `af2d3ce8992a2ffcb6f0a77af75b6f8c5fb238be5dc310ba27d8106c334e1e9d`, **571,784,587bytes** each. Manifest SHA-256 is `3831fbbf156188a2fc7704846dace20130aea43a79d997113532b96e516654d4`. The package grows382bytes from the ZIP entry headers/name/compressed-empty payload; total uncompressed content grows0bytes. Nine tests passed, no skips, in6.305s unittest time; wrapper elapsed6.571s. Evidence: `reports/p25r_packaging/tests_final.txt` and `verification.local.json`.

An earlier test invocation ran while release02 was still writing its ZIP and therefore correctly failed the actual archive-hash equality assertion. That premature comparison is retained in `reports/p25r_packaging/premature_test_run.local.json`. The test was not weakened; the unchanged suite passed after the repeat build exited normally. All accepted source/package/registry bytes remain pinned.

The next native observation must verify the specific missing-child error is absent while retaining one authored mission, one Forest manager, two TerrainBlocks, the three unified CloudLayers and all accepted resource contracts. Until then report **static packaging correction prepared; native confirmation Unknown**, not a completed engine fix. The same bounded session may capture the unresolved map-view circles before unrelated driving. It needs a new explicit runtime authorization, fresh profile and package pin.
