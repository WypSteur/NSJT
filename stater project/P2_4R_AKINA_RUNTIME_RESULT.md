# P2.4R — first self-contained complete Akina runtime result

2026-11-13. **Passed within the bounded native dry-freeroam test scope. Full source-behavior/exhaustive stage acceptance remains incomplete.** The corrected self-contained level loaded successfully on BeamNG0.40.5/D3D12, the human confirmed four basic road checks and reported RAS, and the game exited0. No further start, Akagi integration, connector or landscape work is authorized.

## Native load, package and closure

Exactly one mission loaded: `/levels/not_so_japan_toge/main.level.json`; no source stage or fallback West Coast mission. The selector correction therefore passes this native selection/load gate. There are no recurrence records of the previous preview404/spawn-validation rejection.

Only `not_so_japan_toge.zip` was active, SHA-256 `a8402b7912d5ec2693232860a190185865837bb1c38ff1f95a447fe6f8452130`,308,943,922bytes. Both original ZIPs were absent as runtime dependencies. The staged ZIP and unchanged manual logger match their pins. Native PID24456 exited0 at `2026-11-13T14:58:11.2648989Z` (15:58:11 Europe/Paris). Wrapper Failure null, CollectionErrors/TestFailures empty, exactly one completed read-only capture.

Evidence session: `reports/p24r_selector_runtime01/session_candidate01/`. Full208,245-byte log SHA-256 `55ad261d3fe95b846d8213f9e835d27af95a52478b770181613c9f256b8c17a0`. Capture JSON SHA-256 `ccea7d0efcd71cb102800ad6162db8a3faf2d41387b5daeb1ba32321732202f8`.

## Geometry, registration and physical evidence

| Check | Status and exact scope |
|---|---|
|Complete source assembly|Verified statically:744DAE,1,047scene records/1,008TSStatic,44,024forest placements/20types retained. Selector fix changed only7info.json image-reference values; registry and protected geometry/collision payloads unchanged.|
|Native active mesh coverage|Observed727distinct canonical COLLADA import records, exactly matching all distinct generated TSStatic shape plus forest-type shape references. No active canonical shape lacks a record.17additional source DAEs remain packaged but have no scene/forest instance in this control. Import records plus successful load/no reported import failure are evidence of this asset-loading test, not per-LOD visual/contact proof.|
|Mesh import/fallback diagnostics|No recorded NoMesh/COLLADA import failure or critical missing material/collision match in reviewed log. Hidden/distant/unused resources are not declared exhaustively visually verified.|
|Scoped world initialization|One project-owned controller log:39named scene-contract lookups all found;75source material aliases resolve to69distinct canonical Material names, all found. These are registration lookups, **not1,047native object enumerations or per-consumer draw-binding proof**.|
|Terrain material attachment|**Observed directly**: `getMaterial(0)` and `getMaterials()[1]` agree on native id18288, canonical TerrainMaterial and canonical Akina DDS. internalName/groundmodelName ASPHALT and all returned nonidentity scalar/map fields match the prior original-Akina native selection.|
|Terrain data/contact|Source .ter and selected DDS bytes unchanged; native squareSize14/maxHeight0 and canonical terrain path observed. Physical contact with the flat terrain, alignment everywhere and quantitative ground behavior remain Unknown.|
|Forest|One Forest manager,20registered native `forestItemData` identities/shape paths match canonical type mappings; vegetation is visible in the captured view. Native44,024-placement enumeration, all placements/wind/collisions and exhaustive forest material draw bindings remain Unknown.|
|Spawns|Both canonical SpawnSphere identities and positions match the generated scene; not proof both regions were visited/driven.|
|Basic road contact|**Human-observed Passed:** stationary support, gentle rolling, steering and braking with the specified stock car. No substitute road-support floor is packaged; original terrain/road collision settings remain preserved. Exact friction/tire forces/source physical equivalence and all road samples remain Unknown.|
|Barrier contact / full route|Not explicitly confirmed. RAS is the general human assessment, not evidence of a particular barrier test or both terminal regions.|
|Observed rendering|One retained screenshot shows the red vehicle, textured road, guardrails, building and vegetation. Human reports RAS. Exhaustive lighting, distant scenery, LOD and material/source parity remain unverified.|

Native selected terrain definition: `NSJT_TERRAIN_MATERIAL_474b228d5874adc9c7c44a67423f6606427bdb9801586303a254c87a7816f7bb`, provenance `/levels/not_so_japan_toge/art/terrain/main.materials.json`. The direct texture path is `/levels/not_so_japan_toge/art/canonical/texture/c823a725a1c7a90bd1904de84b0c1e04fc5c0c5f7bd9d914a6ceef2f277ceec0.dds`. This closes the earlier active-ASPHALT/native-registration blocker within this session. Do not infer terrain contact/friction from attachment.

The stock spawn log explicitly records `vehicles/vivace/ardente_S_410Q_DCT.pc`. Human answers: **« Les quatre contrôles fonctionnaient »**, then **« RAS »**. No restart or additional inspection was requested. Specific visited zones and barrier contact remain unconfirmed.

## Diagnostics and visual follow-ups

51error-severity entries are all D3D12MA allocations reported after shutdown, also a category observed in earlier original/wrong-level sessions. Preserve them without attributing a new map-specific leak or declaring them harmless.17warnings include swapchain extent,2setSpawnPoint signature warnings, missing optional project license-plate template, inactive achievements, cloud-cache procedural fallback,10transient-render-scope warnings and slow console-extension initialization. The original source CK controller is not executed; no deprecated source-controller calls were observed in this project-controller run.

The missing `vehicles/common/licenseplates/not_so_japan_toge/licensePlate-default.sktemplate.json` is a scoped cosmetic/source-UI limitation, not a fabricated replacement or a road dependency. The screenshot also displays a literal `u2014` in the title and colored spots near the rear of the vehicle. These are retained visual observations; their cause/source ownership is not established and no workaround is applied. The map widget is dark in that view; optional source bigmap behavior remains disabled/unaccepted. Human reported no noticed defect. Do not label these observations as an established conversion/geometry regression without evidence.

Cloud dynamic metadata effects, Airplanes audio binding/playback, source satellite authoring/bigmap, wet/weather/time/emission/editor/race/checkpoint behavior remain separately Unknown/disabled in the existing ledger. The source satellite canonical shape has an import record and no corresponding recorded import failure, supporting its retained optional-authoring disposition for this dry test; this does not accept its bigmap feature.

## Actual measurements and limits

Engine log reports **29.613s** level loading, including28.009s object phase. This is one logged first-load interval in this isolated profile, not a repeatable benchmark or comparison against the original stage.

641approximately1Hz whole-process samples: maximum sampled working set3,429,126,144bytes (**3.19GiB**), maximum sampled private bytes5,486,833,664 (**5.11GiB**). Private bytes are not GPU VRAM or necessarily resident physical RAM. These include menu/loading/gameplay/exit and can miss peaks between samples. No FPS, frame-time, VRAM or12-stage performance extrapolation is claimed.

## Integrity, independent QA and retained results

Independent native QA: **41/41 bounded checks Passed**.13original archives,28installed records,61toolchain references,12,810retained files,5frozen preparation records and66protected files match; only the authorized identical-byte global INI timestamp exception applies. Historical November9/13 drift, failed wrappers and wrong-level attempt remain retained without attribution/restoration. The canonical registry is unchanged. Both selector-runtime launch budgets are consumed/authorizations false.

Reproduce the read-only independent review:

```powershell
python reports/p24r_akina_runtime_qa/review.py
```

Static selector preparation remains19/19 targeted tests with independent exact-payload/repeat verification. It is separate from these actual native observations. No new geometry tests or asset rebuild were needed after this session.

Local evidence/catalog overlays:

- `reports/p24r_akina_runtime_qa/review.local.json` — independent source/runtime/protected comparisons.
- `reports/p24r_akina_runtime_review/summary.local.json`, `human_observations.local.json`, `world_controller_observation.local.json`.
- `reports/p24r_akina_runtime_review/geometry_runtime_catalog_overlay.local.json` — per-canonical-resource native import evidence; accepted registry untouched.
- `reports/p24r_akina_runtime_review/completed_profile_retention.local.json` and `completed_sessions_retention.local.json` —1,001completed profile-file and42session-evidence fingerprints. No further modifications to that completed profile are authorized.
- Screenshot `reports/p24r_selector_runtime01/session_candidate01/screenshots/2c1025cabfaa53d918441427e963349e553fad7d8541cd494c37af594ca71fd9.png`.

## Readiness and next recommendation

**Engineering assembly complete:** all original Akina resources have dispositions and preservation evidence. **Native dry-freeroam foundation demonstrated:** correct self-contained mission, active resource import coverage, selected canonical terrain material, forest/type/spawn registration, local visual evidence and four human basic road checks passed. **Full source-behavior/exhaustive stage acceptance:** incomplete, with remaining checks above.

The next useful scope is complete Akagi canonical-import preparation into this same project library/world architecture, reusing the accepted Akina baseline and original P2.2 assembly design. Preserve source geometry/forest/terrain/contracts and namespace materials/references; separate actual unsupported required resources from optional behavior. Define one environment/controller/Forest ownership policy and temporary technical translations/yaw at scale1, then static QA. A small Akagi-only full-stage control is justified only where needed to distinguish new import issues from coexistence issues; the actual target is complete Akina+Akagi together in **one** self-contained level.

Future native coexistence should include the unconfirmed Akina barrier/other-terminal checks and comparable Akagi contact/forest/environment checks, with explicit scope and renewed approval. Do not require an exhaustive optional-feature audit before useful independent static work, but do not claim it completed. No Akagi implementation, new test start, artistic layout, connector or generated terrain is undertaken here. All12stages remain the final single continuous world, without mission changes/teleportation/loading transitions.
