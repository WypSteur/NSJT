# P1 technical investigation — Akina and Akagi

**Observed — scope:** static local investigation only. Akina and Akagi are the confirmed pilots. Original road meshes, banking, collision meshes, ground-model associations, checkpoints and scenery were not changed. No ZIP extraction, asset export, connector, combined level, procedural scenery, game launch or game-installation change occurred. Artistic layout, travel times, settlements and visual identity remain undecided and were not needed for this work.

**Observed — repository:** a local Git repository was initialized before substantive analysis. `.gitignore` excludes source archives, raw geometry/textures/audio, third-party extraction directories, caches, generated reports/binaries and local installation-path configuration. No remote, push or commit was created. Source/tools/tests and this report remain available as uncommitted files for review; generated catalogs and diagnostic images remain local under ignored `reports/p1/`. The pilot rows in `data/rights.csv` record source hashes and private-experiment intent while keeping all permission fields unknown.

**Engineering conclusion — Proposed:** source mesh geometry can be treated as rigid stage units mathematically, using translation plus yaw and scale 1. A complete stage is more than its meshes: forests, world-coordinate AI nodes, global scene names, controllers, environment assets, terrain and materials require explicit handling. Option A is worth a controlled dependency experiment; it is not proven. The earliest useful P2 work is an original-stage baseline followed by a tiny dependency/material/collision probe, before connecting or arranging stages.

## Observed — deliverables and evidence

| Artifact | Content |
|---|---|
| `reports/p1/pilot_geometry_catalog.json` | All 1,355 DAE assets, exact indexed geometry counts/bounds, scene-instance transforms, source identity, surface classifications, four endpoint candidates, forest/terrain summaries |
| `reports/p1/pilot_stage_summary.json` | Readable stage/frame/bounds summaries without the large asset/instance tables |
| `reports/p1/endpoint_candidates.json` | Positions, tangents, normals, widths, grade/crossfall, support asset/triangle/barycentric references, boundary probes and uncertainty |
| `reports/p1/dependencies.json` | File/symbolic edges, material/texture identities, original scene collision settings, forest types, controller/checkpoint leads |
| `reports/p1/DEPENDENCIES.md` | Road/collision/dependency relationship report and Option A constraints |
| `reports/p1/MATERIAL_CONFLICTS.md` | Pilot conflicts, payload comparisons and no-mesh-edit mitigation candidates |
| `reports/p1/previews/*.png` | Independent source-coordinate road/collision/endpoint diagnostics; no world layout |
| `reports/p1/verification.json` | Test output, reproducibility, source-reference checks, CRC and SHA evidence |
| `reports/p1/archive_integrity_before.json`, `archive_integrity_after.json` | All 13 supplied ZIPs: hash, size and modification-time comparison |

Labels: **Observed** means inspected source/document evidence; **Verified by test** means a stated automated or mathematical check; **Proposed** means an engineering recommendation; **Unknown** means not established. No static result establishes BeamNG compatibility, correct tire contact, performance or artistic acceptance.

## Observed — full geometry coverage

| Measurement | Akina | Akagi |
|---|---:|---:|
| DAE members fully parsed | 744 | 611 |
| DAE geometry instances | 762 | 628 |
| Exact triangulated faces before JSON scene repetition | 1,319,761 | 1,045,132 |
| Line segments | 216 | 240 |
| Untriangulated warped satellite-view quads | 4,096 | 0 |
| Scene records | 1,047 | 1,401 |
| TSStatic records | 1,008 | 1,354 |
| Distinct shape members used by TSStatic | 707 | 586 |
| Forest placements evaluated | 44,024 | 25,313 |

The parser reads complete float arrays, accessor stride/offset/parameters, all interleaved input references, triangle/line indices, polygons, material targets and active visual-scene node hierarchies. It handles the observed primitive formats and preserves unsupported details explicitly. All scene shape references resolve to members by exact or case-only spelling. All 2,301 DAE material bindings have same-package candidates; this is static graph resolution, not a runtime-load claim.

Akina's `levels/gameproject_akina_day_dry/art/satview/satview.dae` has a warped quad grid. The exact referenced coordinates and polygon indices are retained in memory and used for bounds, but its engine triangle split is unknown. No arbitrary diagonal was chosen. Road/collision primitives have no such tessellation limitation. This is the sole known unsupported polygon-tessellation case, with no geometry parsing errors.

## Observed / Verified by test — coordinate reconstruction

Every pilot DAE declares COLLADA 1.4.1, metre units and Z-up. The analysis uses right-handed column-vector coordinates and:

`p_scene = T_scene × R_scene × S_scene × M_DAE_parent × M_DAE_local × p_mesh`.

COLLADA transform elements compose in document order, parent times local. XML matrix values are read row by row; this distinction matters despite the mathematical use of column vectors. This is supported by the normative matrix example in the [Khronos COLLADA 1.4.1 specification](https://www.khronos.org/files/collada_spec_1_4.pdf), matrix section, printed 5-77. BeamNGpy's quaternion matrix calculation and row-flattened `rotationMatrix` serialization independently support the JSON scene convention used here. [Official BeamNGpy quaternion code](https://github.com/BeamNG/BeamNGpy/blob/master/src/beamngpy/misc/quat.py), [scenario serialization](https://github.com/BeamNG/BeamNGpy/blob/master/src/beamngpy/scenario/scenario.py).

The 60 nominal road meshes in each pilot omit scene position/rotation/scale. Analysis applies `(0, identity, 1)` to those omissions. Their DAE road/collision chains are identity. Dedicated collision objects instead have explicit translations:

- Akina `collsision.dae`: `[975.833984, 1590.45239, 862.367004]`.
- Akagi `collision.dae`: `[1431.11401, 624.244995, 237.389999]`.

Intermediate godray effect nodes have nonidentity translations that cancel at the geometry instance; these are retained rather than flattened or discarded. No pilot SimGroup has transform fields. SimGroup is an organizational group, so COLLADA-style transform inheritance was not invented for the scene tree. [Official scene-object format](https://documentation.beamng.com/modding/levels/level_formats/items/).

**Verified by test:** synthetic nonidentity hierarchy, rotations, nonuniform scale, reflections, affine roundtrips and index/reference rejection pass. Independent QA reconstructed all four endpoint support triangles directly from XML and barycentric coordinates; residuals are at floating-point precision. The AI-to-geometry Z offsets at these samples are approximately 0, -0.000029, -0.0000048 and -0.009843 m. This corroborates a shared static frame; it is not calibrated survey accuracy or an installed-engine transform test.

**Unknown:** geographic north, a geographic coordinate reference system and runtime import/default-field behavior. There is no single stage-forward axis because the roads curve. Endpoint bearings are relative to source +X, not compass north. No world placement transform or stage-to-stage spacing was selected.

## Observed — scoped world-space bounds

All values below are in the reconstructed source scene, metres. Forest bounds are separate conservative transformed local-AABB bounds; terrain/environment scope is separate. These are not one universal level footprint.

| Geometry subset | Akina min → max | Akagi min → max |
|---|---|---|
| 60 nominal road-file family, all referenced triangles | `[34.906,28.784,665.039]` → `[2074.660,2325.154,1130.030]` | `[-2.655,-157.085,0]` → `[2066.250,1972.030,470.046]` |
| Primary road-material surface, including other assets using these slots | `[34.906,28.784,665.039]` → `[2074.660,2325.154,1130.030]` | `[-2.655,-157.085,0]` → `[2066.644,1972.030,470.046]` |
| Dedicated colmesh after scene translation | `[104.317,283.910,663.889]` → `[2010.834,2326.561,1131.270]` | `[331.836,-157.713,27.844]` → `[2058.455,1786.655,457.665]` |
| GameProject statics excluding named skybox/distantview assets, analysis filter only | `[-708.109,-1376.786,595.139]` → `[2967.805,2658.245,1323.104]` | `[-793.123,-1186.108,-100]` → `[2786.110,3192.739,651.935]` |
| Conservative forest geometry | `[22.155,99.877,660.505]` → `[1960.569,2344.214,1157.528]` | `[260.068,-174.128,11.367]` → `[2375.246,1917.812,497.800]` |

**Observed outliers:** Akina's `skybox_246aabee_0970893f.dae` has serialized scale `[50000,50000,50000]` and an approximately **4,096,000 m** extent. Akagi's satellite-view geometry is approximately **41,092 m** wide; distant-view meshes reach approximately **14 km**. Unfiltered bounds are preserved in the catalog. These outliers must not drive road placement or be silently removed. Their engine meaning, culling, precision and environment ownership need a later explicit investigation. The analysis-only exclusion above does not modify scenery.

All 69,337 forest records have their position/rotation/scalar-scale evaluated, with per-file hashes, determinant/orthogonality diagnostics and conservative shape-corner bounds. These can overestimate actual rotated foliage extents. Forest runtime transforms are unverified. Moving the Forest scene object alone does not move its serialized items, according to [official Forest documentation](https://documentation.beamng.com/modding/levels/level_classes/forest/).

Both terrain payloads are version 9, 256² samples: every stored height is 16,384, every layer index is 0, material count is 1. Companion metadata names `ASPHALT`; serialized `squareSize=14`, `maxHeight=0`. Under the documented conversion, local terrain height is zero and nominal horizontal footprint is 3,584 m. This is a constant base, not the mountain-road height profile; installed handling of zero maxHeight remains unknown. The material-name string trailer was not decoded by the array reader. [Official terrain format and conversion](https://documentation.beamng.com/modding/levels/level_formats/terrain/).

## Observed — road surfaces and candidate connection zones

Road classification uses actual instantiated material slots `MI_akina_dry_road_<number>` / `MI_akagi_dry_road_<number>`, not filenames alone. Nonvertical faces form the measurement surface; complete mesh primitives remain cataloged. Asphalt ground-type materials on other assets are separately reported. The selected analysis surface contains 8,015 Akina and 29,887 Akagi triangles after numerical duplicate removal; these are analysis subsets, not total road-asset face counts. Original geometry is untouched.

AI DecalRoads nominate terminal zones only. Each candidate must hit the semantic triangle surface. A local boundary-edge direction estimate supplies the longitudinal tangent; AI identifies its direction/sign. A connected geometric cross-section supplies width and edge heights. The central support triangle supplies the upward-oriented normal and grade. Every result records member, scene line, geometry/node/primitive, triangle index, barycentric weights and plane residual.

**Observed static samples** (rounded here; full precision is retained in `endpoint_candidates.json`):

| Candidate, following AI node order | Surface sample XYZ, m | Mesh span, m | Grade outward | Crossfall looking outward |
|---|---|---:|---:|---:|
| Akina start | `[39.659,33.410,1130.000]` | 5.599 | 0.000% | 0.000% |
| Akina end | `[2073.325,2126.140,668.017]` | 5.681 | -0.035% | +0.444% |
| Akagi start | `[1987.970,1969.861,469.891]` | 8.419 | +9.431% | -0.824% |
| Akagi end | `[1.176,1.541,0.082]` | 6.761 | -3.785% | -0.332% |

Positive crossfall means the left mesh edge is higher looking along the outward direction. Width is horizontal span of the selected connected mesh surface; it may include shoulders/concrete strips and is **not verified drivable width**. Grade is a local triangle-plane estimate, not an entire approach profile. Akagi's high-end sample is on a substantial slope and deserves early physical scrutiny.

| Candidate | Outward tangent unit vector | Upward surface normal |
|---|---|---|
| Akina start | `[-0.764778,-0.644294,0]` | `[0,0,1]` |
| Akina end | `[0.992891,-0.119024,-0.000354]` | `[-0.000169,-0.004383,0.999990]` |
| Akagi start | `[-0.182756,0.978665,0.093893]` | `[0.012086,-0.093258,0.995569]` |
| Akagi end | `[-0.660130,-0.750198,-0.037825]` | `[-0.022254,-0.030802,0.999278]` |

An outward-ray probe finds nearby transverse boundaries of the selected road surface:

| Zone | Geometric edge probe XYZ, m | Distance outward from sample |
|---|---|---:|
| Akina start | `[36.710,30.925,1130.000]` | 3.856 m |
| Akina end | `[2074.291,2126.024,668.017]` | 0.972 m |
| Akagi start | `[1987.718,1971.211,470.020]` | 1.374 m |
| Akagi end | `[-0.102,0.088,0.009]` | 1.935 m |

**Proposed:** inspect these four geometric edge zones first for future external connections. **Unknown:** they may have barriers, scenery, seams or another surface beyond them; they are not approved stage boundaries. The sample widths/normals are not asserted to describe every point of the terminal edge. No connector has been designed.

**Unknown measurement uncertainty:** no survey/model-error calibration exists. Analysis settings are explicit: surface normal-Z cutoff .3; duplicate coordinate rounding 1e-5 m; boundary weld 1e-4 m; cross-section gap/height merge .03/.05 m; local tangent radius 30 m. Radius sensitivity at 15 and 45 m is recorded and produces similar sample spans, but is not an uncertainty bound. These settings are not physical acceptance thresholds. Akina samples lie near triangle edges, so local triangle-plane results need contextual inspection.

The 478-node Akina AI polyline measures 8,226.876 m; the 429-node Akagi polyline measures 6,603.119 m. These are serialized polyline lengths, not independently measured drivable-road lengths or chosen travel times.

## Observed / Unknown — collision, ground models and loading constraints

The 120 nominal road-file TSStatic instances explicitly select `collisionType="Visible Mesh Final"`. The separate Akina `collsision.dae` (16,428 triangles, `colmesh-1`) and Akagi `collision.dae` (17,184 triangles, `Colmesh-1`) omit that field and bind `road_invisible`, which has no explicit groundType. Their bounds differ substantially from the road bounds. None of the four terminal sample XY positions intersects these dedicated colmesh triangle sets. This does not mean there is no collision: the road objects separately request visible-mesh collision. Preserve both mechanisms and their material relationships until observed in game.

Road bindings include `ASPHALT_OLD`, `ASPHALT`, `CONCRETE` and `CONCRETE2` across the relevant surface categories. No local groundmodel definition file was found. The controllers contain wet/dry material/groundType mutations. Effective ground model, contact precedence and friction therefore remain unknown; replacing one collision representation with another would violate preservation assumptions.

Every serialized TSStatic has `isRenderEnabled:false`: 1,008 Akina and 1,354 Akagi. This is a source-field observation, not a claim that the stages are invisible in game. Runtime semantics, authoring intent and load behavior must be observed before reproducing the scenes. [Official TSStatic fields and collision settings](https://documentation.beamng.com/modding/levels/level_classes/tsstatic/).

The dependency report identifies case-only references, documented PNG-to-cooked-DDS candidates, external/base-game cloud/terrain leads, author-machine satellite paths and four unresolved Akagi plant-texture references. The target installation was not inspected. Missing-in-package references are not automatically missing-at-runtime failures. No explicit checkpoint/BeamNGWaypoint or packaged race/scenario file was found; controller-generated waypoint-data leads remain unresolved. Checkpoints are preserved by not changing any source content, not by claiming their semantics have been reconstructed.

## Observed / Proposed — material isolation and rigid-stage feasibility

Pilot-only counts are **17 repeated material names** (13 raw definition differences; **3** after normalizing stage roots) and **16 repeated mapTo values** (14 raw differences; **4** residual groups). The three true name differences are `MI_Comn_car_A_00`, `MI_mirror`, `rastMat`; `unmapped_mat` adds the fourth residual slot group. Fourteen shared-name groups have equal normalized definitions and matching candidate texture payload signatures. This supports targeted investigation, not automatic deduplication.

Option A remains the preferred first hypothesis for immutable mesh/texture dependencies. Its blockers are material load scope, true slot conflicts, 35 shared explicit scene names, 10 shared named-object persistent IDs, level-folder forest discovery and controllers that derive paths from the active level and inspect global scene/material state. Referencing a shape is not a complete stage import.

No source mesh slot was renamed. Later candidates are a controlled material manifest and documented per-instance `TSStatic.skin` prefix remapping, with explicit tests for original collision/groundType retention. Forest instances and controller-selected names need separate verification. [Official skin remapping](https://documentation.beamng.com/modding/levels/level_classes/tsstatic/#skin). Option B becomes relevant if A cannot provide reliable dependency/material scope. Separate folders alone do not resolve mapTo conflicts; B is not a proven workaround.

**Proposed rigid-stage contract:** use translation plus yaw about +Z, scale 1; move all coupled road/collision/static/forest placements, AI nodes, spawns and any identified checkpoints/triggers consistently. Pitch/roll preserves shape mathematically but changes grade/banking relative to gravity, so it is not a gameplay-preserving default. Existing nonuniform scenery scales must remain intact. A SimGroup alone does not make all world-coordinate data rigid. Background/terrain/controller ownership remains a blocker to whole-stage placement readiness; no scenery adjustment is authorized.

## Verified by test — reproducibility and integrity

From `C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter`, using existing Python 3.13.0, NumPy and Matplotlib:

```powershell
python -m unittest discover -s tests -v
python tools/p1_investigate.py '..\Initial D The Arcade Map Ports' --output reports/p1
python tools/p1_dependencies.py '..\Initial D The Arcade Map Ports' --output reports/p1/dependencies.json
python tools/p1_verify.py --repeat
```

`tools/verify_p1.ps1` runs the complete sequence. The final suite is **30/30 passing**: the original 3 tests plus 27 meaningful geometry, endpoint, dependency, forest/terrain and catalog tests. The verification record includes exact repeat equality for both generated JSON analyses, source-member/triangle reconstruction, geometry/material references, catalog identities, forest counts, known unsupported polygons, full pilot member CRC checks, Git exclusions and all 13 archive SHA/size/time comparisons. No external tools were installed.

Independent geometry and dependency agents owned separate files; a third agent performed read-only QA. QA found a real nearby-deck cross-section bug: sorted spans from two decks could split a continuous road span. It was fixed with height-aware connected components and covered at 1 m and 4 m separation. QA also caught missing bounds for untriangulated polygons and exact collision-node casing; both were corrected. Final verification distinguished identity road chains from intermediate godray nodes and used NUL-delimited Git path checks to avoid Windows CRLF test artifacts.

All 13 source ZIPs remain byte-identical to P1 and P0 baselines, with matching sizes/modification times. Both pilot archives pass complete member decompression/CRC checks. These checks establish local integrity, not source authenticity, asset permission or engine compatibility. Rights remain unknown and restricted local. No in-game verification, FPS/VRAM measurement, physical acceptance or artistic acceptance is claimed.

## Proposed — concise P2 plan and stop

1. **Original-stage baseline, before integration.** After explicit authorization to run the game and use an isolated user-data test setup, record installed BeamNG version and desktop configuration. Load each original stage separately without altering its archive. Inspect logs, render-disabled behavior, material/ground-type resolution and wheel contact at the four measured terminal zones plus representative middle-stage samples. This separates original-port behavior from later integration regressions.
2. **Small Option A probe, only after the baseline is understood.** In a separately authorized test-level task, reference one original road-bearing asset and its original collision configuration at unchanged scale. Test each dependency alone, then both mounted; record actual material targets/textures/ground types. Include one true common material conflict and, if needed, a documented skin-remapping trial. No connectors are needed for this experiment.
3. **Whole-stage placement contract only after the probe passes.** Resolve forest transforms/discovery, names/IDs, controller/environment/terrain ownership and checkpoint unknowns before assembling stages. Escalate to a narrowly scoped Option B experiment only for a documented A failure. Do not trim scenery, rewrite slots or choose artistic layout to hide technical failures.

The next authorization would be technical: a baseline game run and isolated test setup. No artistic decision is necessary yet. **P1 stops here:** static coordinate/geometry investigation and endpoint candidates are delivered; runtime compatibility, physical contact, safe external boundaries and whole-stage loading remain explicit P2 blockers. No combined level or connector was built.
