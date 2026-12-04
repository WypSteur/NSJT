# P2.2A geographic data architecture

## Observed — bounded foundation and separation

The working demonstration uses four small GSI DEM5A PNG tiles and one bounded OSM response near Haruna Lake. It produces a local raster-routing diagnostic. It does not consume the arcade-stage meshes, register them geographically, place them in a fictional world, build a BeamNG map or create a connector. The original Akina/Akagi coordinate catalogs remain the P1 source of truth.

Raw geographic snapshots live under ignored `data/geodata/`; derived images/results live under ignored `reports/p2/geodata/`. Versioned source/config/test files describe how to reproduce them. The acquired-source manifest records exact request/response identity and hashes; a compact technical snapshot belongs under `data/geodata_manifests/`, with no raw OSM geometry or elevation payload. `GEODATA_SOURCES.md` records provider terms and coverage; source-specific terms remain distinct from unknown Initial D asset rights.

## Proposed — minimal processing stack

| Responsibility | Preferred established tool | Current state / reason |
|---|---|---|
| Coordinate definitions, operations and geodesic checks | **pyproj / PROJ** | Not installed; no installation performed. Select operation by source CRS, area and epoch, preserve axis order, record pipeline/grids/accuracy. A horizontal operation does not by itself convert heights. |
| Windowed raster reading, reprojection, masks and resampling | **Rasterio / GDAL** | Not installed. Use small windows/tiles and explicit NoData; do not write a custom general raster reprojector. |
| Vector validity, buffering, clipping and spatial indexing | **Shapely / GEOS**, with GeoPandas/pyogrio for table I/O | Not installed. Validate topology before clipping, index candidates before expensive intersections; retain original tags and source IDs. |
| Raster arrays and numerical terrain measures | **NumPy** | Installed and used. Masks remain separate from values; never let missing height become zero-cost terrain. |
| Small graph search / exploratory topology | **NetworkX** | Installed and used for deterministic Dijkstra. For much larger grids, evaluate an established sparse-graph solver after measuring memory/time rather than building a new solver. |
| Image decoding and static diagnostics | **Pillow / Matplotlib** | Installed and used. The preview is a diagnostic, not evidence of road physics or an artistic design. |
| Reproducibility | Python stdlib JSON/hashlib/unittest plus pinned environment manifest | Implemented for the bounded sample; exact observed package versions recorded in the result. Production dependency pins require an approved installation and compatibility test. |

These recommendations follow primary project documentation: [pyproj Transformer and axis-order notes](https://pyproj4.github.io/pyproj/stable/api/transformer.html), [Rasterio reprojection](https://rasterio.readthedocs.io/en/stable/topics/reproject.html), [Shapely geometry operations](https://shapely.readthedocs.io/en/stable/manual.html), [GeoPandas CRS handling](https://geopandas.org/en/stable/docs/user_guide/projections.html). No library/API was assumed installed because its documentation exists.

**Observed implementation exception:** without pyproj/Rasterio/Shapely, this small study uses the documented GSI RGB/XYZ decoding, an explicit approximate local metric frame and minimal OSM ring assembly/masking. Established NetworkX supplies the solver. This is deliberately limited to a roughly 2 km rectangle; it is not a new general GIS stack or an appropriate production coordinate-registration method. Approve an isolated geospatial environment before extending the spatial operations.

## Proposed — coordinate domains and transform contracts

Every geometry, raster, point, vector and constraint must carry a `frame_id`. Bare XYZ arrays are forbidden at system boundaries. Radians/degrees and horizontal/vertical units are explicit. Unknown values are null, never an identity transform or zero height by default.

| Domain / record | Meaning and invariant |
|---|---|
| `GeographicSourceFrame` | Exact provider CRS label/WKT or authority identifier, axis order, units, epoch, vertical reference and lineage. Preserve GSI tile label JGD2011 separately from current download-product JGD2024 labels; do not silently relabel original data. OSM remains its stated geographic lon/lat source. |
| `AnalysisMetricFrame` | A selected projected/geodesic analysis domain in metres, independent of game coordinates. Production Gunma work should evaluate current Japan Plane Rectangular Zone IX through PROJ with explicit east/north ordering. The current demo instead identifies its own `approximate-local-metric` frame, origin and formula; it has no invented EPSG ID. |
| `StageLocalFrame` | Immutable original source-scene frame, source ZIP SHA-256 and P1 evidence. Akina/Akagi have metre/Z-up source declarations and static frame corroboration. Their geographic north/origin is Unknown. Original banking, collision and material associations remain immutable. |
| `FictionalWorldFrame` | Proposed gameplay coordinate domain, metres and +Z up; origin/extent/layout unapproved. It has no geographic CRS claim. Source-stage placements are explicit translation+yaw, scale 1, after approval. |
| `ArtisticConstraintFrame` | References a frame, not a new guessed geolocation: e.g. approved world-view corridor, protected landmark or desired town zone. Constraints can remain inactive/unapproved and null until the user chooses them. |

Separate transformation records:

| Transform kind | Required fields / restrictions |
|---|---|
| `geographic_to_analysis` | Source/target frames, operation/pipeline, grid-file hashes, axis mapping, units, area/epoch, inverse/error test, method/version. Height conversion separate. |
| `diagnostic_approximation` | Origin lon/lat, formula, Earth-radius convention, applicable bbox, known scale variation and uncalibrated errors. Never promote it to survey registration. |
| `stage_to_world` | Source hash/frame, destination frame, translation, yaw, scale=1, approval/evidence. Apply consistently to all coupled scene/forest/AI/checkpoint data; do not scale stage meshes. |
| `geography_to_fiction` | Explicit versioned design mapping for newly authored landscape/roads: compression, rotation, piecewise warps or feature correspondences. It may be nonrigid for new environment data, but never implicitly applied to original stages. Preserve parent source geometry and parameters. |
| `vertical_adjustment` | Source/target height reference, correction/grid/source uncertainty, method and permitted assets. No guessed constant correction between datum releases. Never silently change a stage's grade or banking. |
| `stage_geographic_registration` | Optional, currently **null/Unknown**. Requires control points and uncertainty evidence; map names do not establish it. It is not required for a fictional world. |

No direct geographic-to-stage mapping exists in this phase. Haruna's real lake is not placed at either stage's origin. A stage can be translated in a fictional world without asserting where its original mesh lies on Earth. Real-world distance compression is a design transform on the new world, not an exception to stage preservation.

## Proposed — core data model

Root catalog fields: `schema_version`, `model_version`, `seed`, `input_manifest_hashes`, `frame_registry`, `datasets`, `transforms`, `terrain_layers`, `road_network`, `stage_anchors`, `constraints`, `scenarios`, `results`. Each interpretive record carries `Observed / Verified by test / Proposed / Unknown`, evidence references and uncertainty. Display labels are not identities.

| Entity | Essential typed fields |
|---|---|
| `DatasetSnapshot` | Stable ID; provider/product; exact source/license URLs; terms/evidence dates; acquisition UTC; publisher revision/survey epoch when known; SHA-256/bytes; original frame; bbox; resolution versus reported accuracy; NoData semantics; attribution/processing statement; separate local/modification/redistribution conditions; parent hashes. |
| `TerrainLayer` | Snapshot ID; frame; affine/pixel-center convention; extent/grid dimensions; horizontal sample spacing; height units/vertical reference; validity/source-ID/uncertainty masks; resampling and aggregation method; source and target hashes. Integer class layers never use interpolated class IDs. |
| `Feature` | Provider element ID/version/timestamp; geometry/frame; raw tags; normalized attributes with per-field source/status; completeness/reachability; license lineage. Missing width/surface/access/layer stays null. |
| `RoadNode` | Stable topological ID; position/frame; layer/infrastructure level; junction evidence. Coincident XY is insufficient for merging. |
| `RoadEdge` | Stable ID; from/to; polyline/frame; source way/segment IDs; class, access, direction, lanes, width, surface and speed with Unknown allowed; bridge/tunnel/layer evidence; source date; endpoint/junction uncertainty. Keep physical/design elevation separate from DEM ground elevation. |
| `StageAnchor` | Source archive/member/frame IDs; protected road/collision/forest/checkpoint dependencies; P1 bounds/endpoints; optional approved world placement; geographic registration null; preservation policy and unknowns. |
| `Constraint` | Stable ID; frame and geometry/raster; hard/soft/advisory; provenance; value/units; scope; confidence; validity date; approval status; exceptions/gates; source/derived hash. |
| `InfrastructureCandidate` | Mode surface/bridge/tunnel/viaduct; start/end/framing; source evidence; span/cover/clearance/design grade unknown until derived; cost range/assumptions; feasibility status. OSM tags are evidence, not structural design. |
| `RoutingScenario` | Versioned weights and hard limits with units; seed/tie order; endpoint frame/evidence; permitted modes; uncertainty policy; solver/version; parent constraint hashes. Artistic values remain unset until needed. |
| `CorridorResult` | Scenario/source/config hashes; status feasible/infeasible/diagnostic-only; path frame/geometry; decomposed cost terms; horizontal length and method; slope/grade/curvature/clearance checks with unavailable values null; rejected constraints; runtime status always unverified here. |

## Proposed — topology, terrain and artistic constraints stay separate

Road centerlines support topology but do not automatically form it. MLIT N13 explicitly lacks node-link topology. OSM shares nodes where mapping establishes a junction; split connected ways at justified nodes and retain bridge/tunnel/layer distinctions. Do not snap a viaduct onto the road below. Turn restrictions/access and missing connectivity require explicit validation. Preserve original feature IDs through clipping and segmentation.

Terrain constraints describe height validity, slope/cross-slope, water, settlement density, legal/natural boundaries and uncertainty. Unknown coverage is a mask or uncertainty cost, never automatically empty land. Rivers need width/clearance evidence before becoming a precise exclusion. A lake polygon is a water constraint, not bathymetry or a bridge design. Land-use forest and legal forest designation are distinct from observed vegetation/species.

Stage preservation constraints live in the fictional world frame only after stage placement is known. A protected road/collision footprint and guard corridor can have narrowly approved endpoint gates. Their width is an engineering/artistic decision still unapproved; do not manufacture a real-world preservation corridor around Haruna merely because the pilot is called Akina. The demo tests mask behavior synthetically but consumes no stage data.

Artistic constraints are user-owned: compression, stage graph/orientation, inter-stage travel, towns, landmarks, weather and views. Technical studies may use arbitrary endpoints labeled diagnostic; those are not proposed final roads. Geographic constraints can inspire a shortened/fictional environment without implying geographic fidelity. When layout decisions become necessary, present alternatives with preserved physical anchors and explicit tradeoffs.

## Proposed — modular deterministic pipeline

1. **Acquire bounded snapshots.** Size/time limits, cached requests, one manifest per response, no automated regional scraping. Keep metadata and source-specific rights before use.
2. **Validate and normalize.** Check hashes/coverage/NoData/topology and exact source CRS. Resolve transforms through approved libraries. Fail on unknown required datums rather than invent precision.
3. **Prepare analysis layers.** Windowed rasters and vector clips in the metric frame; separate continuous height, categorical land use, source confidence and immutable-stage masks. Record every resampling decision.
4. **Build graph and costs.** Retain topological levels; reject hard constraints before soft costs. Use versioned objective scenarios and deterministic ordering; report no-path rather than relax constraints silently.
5. **Compare corridors.** Show common-objective metrics and term contributions. Costs under different weight scenarios are not directly comparable. Check unsmoothed and any refined geometry against all constraints.
6. **Refine a chosen technical candidate.** Later heading/elevation/infrastructure state and continuous curvature/grade/cross-section checks. No production alignment or terrain mesh is generated in this phase.
7. **Integrate only after separate gates.** Runtime baseline/coexistence evidence, coordinate contract, rights handling and actual artistic approval precede BeamNG-world generation.

Use chunked/windowed arrays and spatial indexes before expanding study extents. For future raster storage, COG plus masks/metadata is appropriate; for vector tables, GeoPackage or GeoParquet preserves schemas/CRS with a separate provenance catalog. These are proposals, not emitted formats in the current sample. A service/database cluster is unnecessary for a two-kilometre diagnostic.

## Verified by test — current demonstration and remaining gaps

`tools/p2_geodata.py` provides bounded fetch, cached run and offline verify. Its current JSON captures the approximate frame, input/config hashes, package versions, masks, three objective scenarios and a hard-grade no-path probe. Source integrity, NoData, tile orientation, constraint rejection, diagonal corner blocking, grade/slope costs, feature masks and determinism are tested. Detailed actual results and limits are in `CORRIDOR_GENERATION_DESIGN.md`; no geodata result substitutes for BeamNG road/contact testing.

Still **Unknown**: a production metric/vertical transform; per-tile survey/correction lineage; complete road properties and topology; hydrographic clearance; bridge/tunnel geometry and cost; cut/fill/stability quantities; continuous curvature/design-grade feasibility; geographic registration of stages; final world layout. These are specific next investigations, not reasons to fabricate missing attributes or stop the bounded demonstration.

**Recommended next independent geodata experiment — Proposed:** approve a pinned local GIS environment, use a native/source-described DEM subset and a tiny N13/OSM road sample, validate Zone IX axes/inverse transforms and vertical metadata, then compare terrain-following route grades against an explicit road-design/infrastructure model. Runtime foundation proceeds independently; no artistic approval is needed for that technical comparison.
