# P2 geographic corridor diagnostics and proposed routing design

**Observed — scope:** this is a small geographic-data experiment independent of BeamNG runtime validation. It consumes four GSI elevation tiles and one bounded OpenStreetMap extract. It never reads or places the port stages, creates BeamNG objects, designs a connector, changes scenery, launches the game or modifies source archives. Analytical endpoints are arbitrary grid cells, not artistic choices or P1 stage endpoints.

## Observed — bounded data study

Study: Haruna Lake and its immediate shore in Gunma, used as the Akina-associated geographic inspiration area. The selected rectangle is **138.856201171875–138.878173828125° east, 36.46547188679815–36.48314061639213° north**, approximately 1.97 km square. This is not a claim that the supplied stage is geographically registered there.

Four GSI **DEM5A PNG** XYZ tiles: zoom 15, x 29023–29024, y 12813–12814. Downloaded data total **259,465 bytes**. The accompanying bounded Overpass request returned **338 elements / 376,430 bytes**, with OSM base timestamp **2026-11-05T21:42:32Z**. Total downloaded source payload is **635,895 bytes**; no regional archive was requested. Raw sources, URLs, HTTP status/headers, last-modified/ETag where supplied, SHA-256, byte sizes and per-tile coverage are retained locally in `data/geodata/haruna_sample/manifest.json`; the exact Overpass query is adjacent.

| GSI tile z/x/y | Valid pixels | NoData pixels | Observed elevation range, m |
|---|---:|---:|---:|
| 15/29023/12813 | 42,841 | 22,695 | 1084.94–1262.43 |
| 15/29024/12813 | 42,946 | 22,590 | 1080.56–1388.86 |
| 15/29023/12814 | 46,736 | 18,800 | 1002.13–1240.28 |
| 15/29024/12814 | 45,545 | 19,991 | 1084.99–1280.02 |

**Observed — source meaning:** DEM5A denotes a nominal 5 m source model, not a guarantee of tile spacing or survey accuracy. GSI describes tile values as smoothed/regridded elevations. PNG encoding is 0.01 m; this is numerical quantization, not centimetre terrain accuracy. The official signed RGB decoder and NoData value are implemented. PNG was chosen because GSI says text tile updates stopped in October 2024. [GSI tile list](https://maps.gsi.go.jp/development/ichiran.html), [official RGB specification](https://maps.gsi.go.jp/development/demtile.html).

**Observed / Unknown — coordinates and heights:** the XYZ tile specification labels its Japanese horizontal datum JGD2011 and uses Mercator coordinates. Current fundamental-data downloads use the revised JGD2024 label; GSI explains that horizontal coordinates are inherited and heights revised. GSI announced the elevation-tile update on 31 March 2026. All four HTTP Last-Modified headers say 30 March 2026, consistent with that deployment, but PNGs do not encode a survey date, accuracy, vertical CRS, or certified per-tile update lineage. Preserve these facts separately. Do not interpret elevations as ellipsoidal heights or assert a fully validated vertical transformation. [Tile specification](https://maps.gsi.go.jp/development/siyou.html), [GSI update announcement](https://maps.gsi.go.jp/help/), [datum explanation](https://web2.gsi.go.jp/sokuchikijun/datum-main.html).

**Observed — rights:** the GSI terms now identify PDL1.0, require source acknowledgement and a statement of processing, and retain Survey Act/third-party exceptions. OSM is ODbL1.0 and needs contributor attribution plus applicable database/derivative obligations. The preview identifies both sources and processing. No release/distribution clearance is inferred from access. Sources remain ignored and local. [GSI current terms](https://www.gsi.go.jp/kikakuchousei/kikakuchousei40182.html), [OSM copyright and license](https://www.openstreetmap.org/copyright).

## Verified by test — implemented diagnostic model

`tools/p2_geodata.py` and versioned `configs/geodata_study.json` provide three explicit commands: `fetch` downloads only bounded inputs; `run` analyzes cached inputs and writes a JSON result plus 2D PNG; `verify` uses no network, checks every source hash, recomputes twice, compares exact saved JSON and compares exact preview PNG bytes.

The installed stack used is Python **3.13.0**, NumPy **2.5.1**, NetworkX **3.7**, Pillow **13.0.0** and Matplotlib **3.11.2**, all recorded in the generated result. pyproj, Rasterio, Shapely and SciPy were absent at inspection; nothing was installed. Production processing should use an approved established GIS stack as described in `GEODATA_ARCHITECTURE.md`. This study implements only the documented XYZ inverse and a disclosed approximate local metric frame; it does not attempt custom CRS or GIS infrastructure.

Ingestion and constraints:

1. Decode four 256² RGB tiles; join them by observed XYZ ordering without filling NoData. A complete 4×4 source-pixel block becomes one arithmetic-mean cell. Any NoData in a block invalidates it.
2. Use a cos(latitude-origin) correction of spherical Mercator for a small diagnostic east/north frame, origin **[138.8671875°, 36.47430625159514°]**. Input GSI/OSM horizontal datums are not transformed. Grid centers use the explicit +0.5 convention. Approximate original tile spacing is **3.842 m**, coarse spacing **15.366 m**, grid **128×128**. The latitude-scale variation over this rectangle is **0.0114%**; this is only the cos-scale variation, **not a total positional/metric error bound**. Spherical approximation, source alignment and datum differences remain uncalibrated.
3. Derive cell terrain slope by NumPy grid gradients. Cells whose slope needs missing neighbors remain unavailable. Route steps use actual source-block height differences for terrain-following edge grade.
4. Assemble OSM water polygon outer rings from exact member endpoints; report incomplete rings. This extract contains complete outer geometry for **Lake Haruna relation/3563406** and **zero incomplete components**. Inner holes remain conservatively forbidden. Water interior and a one-cell edge buffer are hard exclusions. Building and tagged urban-landuse polygons plus a **20 m** boundary buffer are a soft cost. These are analytical defaults, not approved design limits or complete land-use coverage.
5. Record all returned highway classifications and source identifiers. The extract contains **108 highway ways**, including 8 primary, 2 secondary, 3 tertiary, 1 residential, 27 service and 24 unclassified, with paths/footways/tracks/raceway recorded separately. Road attraction is within **35 m** of existing tagged motor-road candidates; footways/paths/steps/cycleways/bridleways and proposed/construction ways are excluded from attraction. This proximity is an alignment hint, not access, width, surface or connectivity proof. Source tags remain cached; missing properties stay unknown.

The coarse grid has **10,980 valid-height cells**, **5,404 NoData cells**, **5,540 conservatively water-forbidden cells**, and **1,045 built-area soft-cost cells**; masks overlap and their counts must not be added as disjoint classes. Some NoData coincides with the lake; the code does not classify every missing-height cell as water.

**Observed limitations:** among 108 highway ways, only 5 have `surface`, 0 `width`, 12 `lanes`, 8 `maxspeed`, 2 `bridge`, 2 `layer`, 0 `tunnel`, 1 `oneway` and 0 `access` tags. These counts describe this extract, not real-world absence. There are 212 building ways and six grass-landuse ways; no urban-landuse coverage can be inferred. Eleven waterway line features (ten streams, one river) are retained in the source but **are not hydraulically buffered or treated as obstacles** in this lake-focused demonstrator. Their crossings, flood risks, riverbanks and infrastructure are unknown. Existing bridge tags are retained; bridge/tunnel feasibility is not computed.

The bounded `out body geom` snapshot supplies object identifiers, geometry, tags and extract `osm_base`, but **not per-element version/timestamp metadata**. Its exact bytes are hash-identified. Future production imports should request and preserve per-element metadata; this diagnostic does not invent it.

The current solver is established **NetworkX Dijkstra** on eight-neighbor grid nodes. No diagonal corner-cut is allowed across forbidden/NoData cells. For an edge of approximate horizontal length `d`, absolute terrain-following grade `g`, endpoint terrain slopes `s0,s1`, road-nearness booleans `r0,r1` and built-mask booleans `b0,b1`, the nonnegative cost is:

```text
d * [1 + ws*(s0²+s1²)/2 + wg*g²
       + wr*(1-(r0+r1)/2) + wb*(b0+b1)/2]
```

Hard exclusions dominate cost. A separate optional `max_grade_ratio` rejects edges outright. Node insertion is row/column order; neighbor order is fixed in source/config output. Seed 0 is recorded but no randomness is used. Algorithm/model version and observed library versions are recorded. Three alternatives use the **same endpoints**, start row/column **[100,8]**, goal **[20,119]**. They vary objective weights rather than asserting three independent topological corridor classes. Each optimum belongs to its own objective; their total costs are not directly comparable across different weights. [Official NetworkX Dijkstra API](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.shortest_paths.weighted.dijkstra_path.html).

## Observed / Verified by test — actual corridor comparison

| Diagnostic | Weights slope / grade / road departure / built | Horizontal length, approx m | Max sampled terrain-following grade | Mean terrain slope | Near-road samples |
|---|---|---:|---:|---:|---:|
| Shortest permitted land | 0 / 0 / 0 / 0 | 2832.6 | 97.0% | 21.0% | 75.3% |
| Terrain sensitive | 8 / 40 / 0 / 3 | 3112.9 | 33.6% | 19.4% | 77.7% |
| Existing-road guided | 5 / 25 / 3 / 3 | 3064.2 | 53.6% | 21.5% | 94.7% |

All three are distinct and avoid the implemented hard masks. Heights at the arbitrary start/end cells are **1114.50 / 1142.91 m** in the source elevation system. The terrain-sensitive route reduces the maximum sampled grade relative to shortest land, at a roughly 280 m length increase. Existing-road attraction increases proximity, with a grade tradeoff. None is an acceptable drivable alignment: high terrain-following grades, lattice corners, incomplete feature constraints and unmodeled cross-sections remain visible limitations.

An additional feasibility probe sets a hard **12% terrain-following grade cap** using the terrain-sensitive weights and identical endpoints. It returns **`no_path: disconnected permitted cells`**. Twelve percent is solely a deliberately explicit analytical test threshold, not an approved driving target. A soft-cost path therefore does not establish feasibility. `no_path` applies only to this finite grid, masks and terrain-following model: it neither proves that a real road is impossible nor authorizes bridges, tunnels or earthworks.

Available local evidence:

- `reports/p2/geodata/corridor_diagnostic.png`: elevation, observed road centerlines, forbidden water, terrain slope, three candidate paths and endpoint markers. Gray lines include all observed highway classes, while attraction excludes paths as above.
- `reports/p2/geodata/study_results.json`: full precision approximate XYZ and row/column paths, per-objective costs, feature identifiers, unknowns, frame, defaults, versions and source/config hashes.
- `reports/p2/geodata/verification.json`: exact JSON repetition, saved-preview byte equality and source integrity.

## Proposed — deterministic production method, not implemented

Use the model layers in `GEODATA_ARCHITECTURE.md`, with real coordinates separate from original stage-local and fictional-world placement frames. Geographic data first proposes terrain/road motifs; fictional compression remains an explicit versioned transformation. A geographic road line must never be assigned directly to an immutable port endpoint without an approved registration and world-placement transform.

Coarse search should carry **position, heading, elevation/design grade and infrastructure mode**. Surface, tunnel, bridge and viaduct edges require different admissibility/clearance models and attributed penalties. Existing crossings must retain `layer`, `bridge` and `tunnel` semantics; proximity cannot turn a grade-separated crossing into a junction. Fine search then uses established spatial libraries, validated road cross-sections, curvature/radius and grade-rate constraints, and geometric clearance checks. Quantize costs/tie-breaking where cross-platform exactness matters and version all solver/library defaults.

Cost terms should remain inspectable, dimensioned and independently testable:

- Terrain: longitudinal design grade, cross-slope, cut/fill volumes, retaining structures, slope stability/geology where data exists; DEM error and uncertainty masks must accompany them.
- Existing alignment: road classification, known access/width/surface and junctions as tagged evidence, with explicit unknowns; gently favor suitable alignments, never promote unverified attributes.
- Settlement/nature: dense built areas, buildings, river/lake boundaries, vegetation, protected/hazard areas where sourced. Unknown coverage must not become free land. Earthworks and infrastructure penalties should be scenario ranges until engineering quantities are derived.
- Driving: curvature/radius, grade changes, uninterrupted sightline approximations, sequence variety and scenic exposure. These are proposed objectives requiring later road-design tests and user approval, not scores computed here.
- Stage preservation: an immutable stage footprint plus explicit guard corridor in **world coordinates**, with controlled endpoint access gates. No preservation polygons are fabricated in geographic coordinates for these ports; their real-world alignment is unknown. The diagnostic has no stage preservation mask because no stage is placed or consumed.
- Artistic: approved compression, landmarks, settlement motifs, road-role/loop constraints, environmental transitions and desired experience. Keep unapproved values null and produce alternatives only when those decisions become necessary.

Generate 2–3 alternatives by explicit objective scenarios and/or deterministic diversity constraints; show separate term contributions, overlap and rejected/infeasible cases. Validate continuous segments/cross-sections after coarse raster search, rather than treating a raster path or a smoothed screenshot as a road. Never smooth across hard constraints without rechecking. Bridge/tunnel feasibility is a separate engineering decision; current water exclusions cannot be bypassed by relabeling a segment.

## Verified by test — commands and limits

From the repository root:

```powershell
# Only when intentionally refreshing bounded source snapshots; changes hashes/date.
python tools/p2_geodata.py fetch
# Cached deterministic analysis; no network.
python tools/p2_geodata.py run
python tools/p2_geodata.py verify
python -m unittest discover -s tests -p test_p2_geodata.py -v
```

The **19/19** geodata tests pass: signed PNG/nodata decoding, malformed tile rejection, complete-block handling, tile axes and raster/vector pixel-center alignment, relation assembly, water masks, path exclusion, blocked endpoints, disconnected hard constraints, no diagonal leakage, optional hard-grade infeasibility, independent slope/grade costs, road-attraction behavior, real solver terrain tradeoffs, determinism/valid path references, negative weight rejection, cached-source tampering, duplicate manifest rows and config/manifest extent linkage. The verifier confirms **five source hashes** plus the saved query hash, two exact JSON computations against the saved result, **three distinct paths**, and an exact recomputed PNG against the saved PNG. There is no claim of cross-library/cross-platform bitwise identity; observed versions are part of the record.

Independent read-only QA identified and corrected a real provenance gap (a requested tile could previously lack its own manifest row) and the preview pixel-edge versus pixel-center extent convention. Both have regression coverage. Every consumed tile must now have a unique manifest record and matching hash; raster edges sit half a grid cell outside the sample centers so vectors and images share the same frame.

**Unknown / next technical experiment:** obtain approval for a pinned established geospatial environment, then compare this bounded result against a native projected DEM in an appropriate current Japanese plane-rectangular CRS with explicit vertical metadata. Validate a tiny real road sample and a water crossing with source topology/layer information before adding heading/curvature and infrastructure states. P2 runtime baseline remains independent and requires its own game authorization. No artistic route or connection choice is required to complete this diagnostic.
