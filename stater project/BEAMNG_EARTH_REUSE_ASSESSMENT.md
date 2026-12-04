# BeamNG.Earth — bounded reuse assessment

Reviewed 2026-12-02 at **[b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f](https://github.com/TecnaGamer/BeamNG.Earth/commit/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f)**, committed 2026-11-29 06:02:06 UTC. Conclusions apply to this revision, not future upstream changes.

**Recommendation:** selectively reuse the constrained road-profile solver for P5, followed by generated-road smoothing and shared junction geometry. For P4.0R2, adopt the shared-sampling and regression-test principles, but no inspected component is a proven replacement for the unresolved immutable source-sheet reconstruction. Preserve the current World Builder, canonical registry and accepted assets.

This was a read-only source assessment: selected text and regression-test inspection, Git-blob/SHA-256 checks and Python syntax parsing. **No upstream functional tests, native build, installer, server or game were executed.** Upstream benchmark/test claims are not our measurements. No code was vendored or integrated. Frozen P4.0R2 files, accepted packages, stages, physical road, placements and profiles remain untouched.

## Classification and effort

**D** directly reusable isolated helper; **A** reusable through adapter; **R** algorithm/reference only; **I** incompatible as supplied; **U** insufficient project-specific verification. D/A are static assessments, not native acceptance.

Effort is a relative engineering estimate: **S** narrow extraction plus regression tests; **M** explicit data/schema adapter, kernel/dependency isolation and new invariance tests; **H** several coupled modules plus geometric/native validation. These are not promised durations or measured savings.

## P4: terrain, cuts/fills and ownership

| Priority / component | Classification / effort | Actual source contract and reuse decision |
|---|---|---|
| Now: shared elevation authority | R / S | [`grading.Plan`, `PlanPack`, `grade_points`, `GradedDem`][grading] take XY queries, one base Z per query and road-plan heights/width/bank/rank/cut/abutment data; produce **one graded Z per query**. Reuse the contract that terrain, visual roads and exclusions consume the same frozen profile, plus batch/order invariance tests. `server/sampler.py` is a stack profiler, not this elevation authority. |
| Generated ordinary terrain fitting | A / M; whole module H | `grading.py:7092–7207,8047–8076` packs road plans into native grading; road priorities and bridge/tunnel exclusions avoid some inappropriate blends. Dependencies include NumPy, `fast`, `dnp/dmath`, road/rail/regional plan stores; important calls require native APIs 181/216/283. Apply only to generated, branch-qualified single-valued land with our frozen road as immutable input. Default road lift and synthetic bumps must not change accepted geometry. |
| Exact grid sampling | D for small helpers; A for full pipeline / S–M | [`heightmap.py:95–136,376–405`][heightmap] and [`farfield.surface_at/grid_triangles:274–291,1157–1189`][farfield] provide world-locked lattices and parity-correct piecewise triangle sampling. Useful for regular generated grids and seam tests. Our irregular/multivalued terrain must retain actual facets and branch identities. Native grid interpolation can extrapolate outside the nearest cell: our adapter must reject unqualified out-of-domain queries. |
| Distant-terrain RTIN | A algorithm, I runtime subsystem / M–H | `farfield.py:1220–1296` and [`lib.rs:5750–5856`][native] accept a regular `(2^k+1)²` height array and error limit, returning adaptive triangles/reconstructed surface. Reserve for measured far-terrain optimization after ownership closure. Upstream can increase tolerance to meet a 60,000-vertex budget; that policy must not silently replace our 0.10/0.50/2 m gates. Skirts hide visual cracks; they do not close physical source-sheet junctions. |
| Collision terrain patches | R; I as supplied / S idea, H subsystem | [`terrainpatch.py:1–107`][terrainpatch] creates 128 m collision-only remote-car islands on an 8 m grid from an ENU frame/elevation callback; native grid mesh, CDAE and staging are required. These are not source-preserving terrain Booleans or a permissible hidden support floor for our roads. |
| Texture conversion/transitions | D isolated conversion; A material setup / S–M | [`terraintex.convert/ensure:47–97`][terraintex] converts DDS/BC5 normals to PNG, reconstructing positive normal Z; NumPy/Pillow. Its `ensure` path reads the player's stock texture archive and writes temporary files. Useful for authorized new textures, not rewriting accepted canonical DDS. Lua TerrainMaterial masks/looks belong to its mutable TerrainBlock scheme; our mesh materials/ground associations need a separate adapter. |
| Lua terrain/farfield | I as supplied; R algorithms / H, unnecessary now | [`terrain.lua`][lua-terrain], [`terrainpatch.lua`][lua-patch] and [`farfield.lua`][lua-far] create/reimport/swap blocks and tiles using server requests, anchors and rebasing. Inspect batching, readiness and hysteresis only. Do not copy the mutable runtime ownership, introduce a required server or migrate to floating origin. |
| CDAE serialization | A + U for generated assets; I for protected conversion / M–H | [`cdae.encode/write:453–489,640–751`][cdae] serializes static vertices/triangles/material indices/UVs/normals (no animation sequences) and restricted LOD/collision combinations into reverse-engineered TSShape31/msgpack, optionally zstd. Requires native geometry/compression kernels, float32 conversion/reordering and mesh vertex limits. `write(close=True)` can add skirts/caps through `shells`; fixed exporter/version word `0x007C001F` and version-check fallback to DAE require native qualification. Retain the proven source-preserving DAE pipeline; consider only new generated assets when load/storage measurements justify it. |

**Current blocker applicability.** P4.0R2 crossing02 has immutable heights 666.693900 m and 675.841742 m at the same XY. A scalar grading result cannot represent both connected surfaces. Upstream rank-separated road profiles, lower/upper bridge logic and RTIN do not establish original facet ownership, close the 197 local sheet junctions or resolve remaining source/Forest collider regions. Flattening, averaging, moving the stage, changing road grades or adding collision islands would violate our requirements. Nothing inspected justifies restarting or weakening the P4.0R2 work.

**Immediate low-risk use:** reuse the *test specifications*: batch-independent grading (`test_grading.py:314–330`), common triangle authority and exact shared-edge samples (`test_farfield.py:378–419,562–595`), explicit failed construction and collision readiness. This assessment implements none of these changes; no new milestone is needed. A generated-only grading adapter becomes useful after the relevant ownership domain is defined.

## P5: prioritized road-network reuse

| Priority / module | Classification / effort | Concrete value and boundary |
|---|---|---|
| 1. [`carriageways.py:198–240`][carriageways] + [`carriageway_solver.rs:128–379`][solver] | A / M isolated; H full network stack | Sparse convex quadratic optimization of fixed-XY chains: height targets, first/second differences, hard grade/vertical-curvature/bounds, junction equality and crossing clearance. Fast banded Cholesky when unconstrained solution satisfies constraints; otherwise Clarabel/QDLDL. Highest-value alternative to writing our own network elevation optimizer. It is not an XY route planner or a terrain-sheet constructor. |
| 2. [`roadsmooth.py:94–164`][roadsmooth] + Rust smoother | A / M | Tangent arcs/G2 smoothing, retained endpoint/interior pin coordinates and old/new station-knot mapping. Apply to new connector/network geometry only. Input end headings must already match our stage ports. There is no cross-chain tangent-continuity guarantee; native code can fall back to G1 after up to three window attempts (initial, half, quarter), so returned geometry is not proof of G2 success. |
| 3. [`junctions.py:70–175`][junctions], [`roadcorners.py:99–155,509–563`][corners] | A / M–H | Sorted branches/specs to curb/pavement returns, cuts, ramps/stop lines; rural curbless asphalt fans share planned heights and vegetation exclusions. `left_hand` is supported. Requires typed junction topology, shared grading and native geometry; ordinary junction rules explicitly exclude grade-separated crossings/roundabout interiors/merge gores. |
| 4. [`roads.py:7165–7281,7452+`][roads], [`approach.rs`][approach] | R now; A bounded bridge/earthworks extraction / H | Derive clearance from deck/girder geometry; keep road/deck/approach profiles consistent; log impossible spans. Actual bridge approach grading is here/`grading.approach_add`, **not** `server/roadapproaches.py`. Approach ramps are generated raised surfaces with grade, side-run and other-road exclusions. |
| 5. [`gradesep.py:245–375`][gradesep] + Rust kernels | R; conditional A / M–H | Infers missing bridge/underpass ranges from topology, tagged layers, sampled DEM and neighboring roads. Useful evidence enrichment. Inferred layer order must never override explicit immutable stage/port relationships; absent or contradictory topology stays unresolved. |
| Lane evidence: [`roadlanes.py:14–49,90–172,209–256`][lanes] | D small pure validation helpers; A enrichment / S–M | Validates whole-lane counts/directional/shared-lane evidence and avoids treating a shared road name as lane evidence. Broader generated-lane enrichment requires native kernels and upstream feature records. |
| Widths: [`roadwidth.py:146–216,323+`][width] | A/R / M–H | Measures building-wall/right-of-way cross sections with coverage/IQR agreement. Useful for future generated streets; it does not measure our original mesh edges. Preserve measured stage-port widths. Defer urban application to P8. |
| Structures: [`bridgetypes.py`][bridges] | R first / H | Metadata/span/water/terrain to structural families and piers/trusses/arches. OSM and optional NBI/Wikidata dependencies are not validated Japanese infrastructure coverage. Full structure collision/clearance requires our own scene checks. |
| Road output: [`roadmesh.py:1150–1171,1667+,2517+`][roadmesh] | A appearance/decks; U physical backend / H | `build()` is explicitly **render-only** and expects graded terrain to support tires. Separate deck/tunnel outputs provide different collision resources. Do not substitute its visible ribbon for our independently physical road or infer vehicle support from its mesh output. |
| Approach context: [`roadapproaches.Context:11–61`][roadapproaches] | A/R / S–M | Signed station to position/tangent along unambiguous linked roads; bounded 32 hops, ambiguous continuations return `None`. Useful for signs/roadside context, not a cut/fill or bridge-approach generator. |
| Whole road/tile application | I as replacement / very H | `roads.build_tile:11398–11440` assumes upstream MapData/Overture, country/spec/context and tile/tracker contracts. Extract selected algorithms rather than import the server and streaming graph. |

### Solver adapter requirements

The actual interface is `solve(chains, couplings, rounds, deadline, diagnostics)`: chains contain `t`, `w`, optional `lo/hi`, and `grade/K/lam/step/length`; couplings identify two chain/sample indices and `eq`/`ge`.

1. Encode frozen port elevations using **`lo == hi`**. `ANCHOR_W=5` is a soft target. Native `eq` means zero difference and ignores its supplied value; use appropriate hard bounds/inequalities for other relationships. Do not put mutable source-stage geometry into the solve.
2. Resample generated chains at consistent actual arc-length spacing: native limits are discrete `|Δz| ≤ grade·step` and `|Δ²z| ≤ step²/(100K)`. Upstream sampling can use per-part linspace intervals ≤4 m while the kernel assumes a 4 m step; copy neither assumption blindly. Independently validate continuous/interpolated grade and vertical curvature.
3. Reject nonconvergence/infeasibility/budget exhaustion. The function can return finite candidate arrays even on failure. Require converged diagnostics **and independent residual acceptance**; preserve the failed result without packaging it. Upstream's `feasible` tolerances include 2 cm for heights/couplings, not exact immutable-port equivalence.
4. Freeze input topology, stage transforms, units, selected road profiles, native/toolchain versions and math backend. Sparse factorization fill depends on topology; do not assume linear memory or import upstream timings as a forecast. A cooperative wall-clock deadline is not a deterministic build policy; reject timed-out output. Upstream concurrent-repeat tests do not establish cross-version/platform bit identity for our compiler.
5. Keep XY routing, protected-stage avoidance, port tangents/width/banking, swept vehicle clearance, triangle collision and seam checks separate. Recompute lengths/elevation reference after gameplay compression; do not scale original stages or impose literal DEM altitude. Reuse the solver for future generated network profiles, leaving the frozen accepted 7.5 km road unchanged.

Upstream's [bridge policy][bridge-doc] targets 6 m clear space plus 0.15 m margin and actual deck/girder depth. The documented 8.35 m top separation is a full-depth example; current depth can vary by span. Its ±20 m crossing corridor is not a full skewed-road/vehicle/structure sweep. These are upstream design defaults, **not approved NSJT grade/headroom acceptance values**.

## Deferred roadmap inventory

| Component / real evidence | Classification / effort | Adaptation and license boundary |
|---|---|---|
| [`vegetation.py:136–155,399–552,819–1098,1455+`][vegetation] | A / M, later P4/P7 | Canopy maxima/thinning and deterministic hash-ranked trees; orchard/vine/bale/crop rows; outputs group/XYZ/yaw/scale/height/rank. Needs canopy/land-use masks, native kernels and elevation callback. Use our branch-qualified soil sampler and canonical aliases, not stock-group identifiers; original 69,337 placements remain immutable. Meta/WRI canopy data carry CC BY 4.0 attribution separately. |
| [`parking.py:46,150+`][parking], Lua parking | A / M, P7/P8 | Curb/lot layouts with left-hand traffic, blockers and common marking geometry produce position/heading records. Compile static parking/sites offline; do not copy moving 500 m windows, rebase or traffic hooks. Vanilla parked-car API/configuration still needs a future version-specific check. |
| [`gasstations.py:1775+`][fuel], Lua gas-station integration | A / M, P7 | Prop/forecourt records become TSStatic, gameplay area and POI; Lua calls stock `freeroam_gasStations.formatGasStationPoi` for gasoline/diesel/charging. This is a credible functional integration path, not acceptance on our version. Use verified installed stock dependencies only. `osmfuel.py` is acquisition/remote-query glue; no required runtime fetch/server. |
| [`buildings.py:873,910–911`][buildings], `house_regions.py` | R / H, P8 | Deterministic footprint/ground to inferred building geometry, with substantial helper/material dependencies. `east_asia` is a broad China/Korea/Japan/Taiwan bounding-box style, **not validated Japanese architecture**; house-region recipes inspected are France-specific. Require project-owned Japanese presets and artistic approval. |
| [`furniture.py`][furniture], [`roadsigns.py`][signs] | A/R / M, P7/P8 | Road-ID/arc-length furniture placement and native sign placement/mesh rules. The inspected ordinary sign-system table has CZ/DE/NL/PL/UA, **no JP**; Japan cannot be claimed supported. Fonts, atlases and regional assets need separate notice/rule review. |
| [`navgraph.py`][navgraph], Lua navigation/traffic | A graph; R runtime policy / M, P5 onward | Stable segment/connector IDs, lane/width/oneway/speed/drivability and graph-to-engine interface. Merge with preserved stage AI and our physical road graph; do not replace it with a DEM-only moving-window graph or reset away original routes. Traffic density heuristics are not measured traffic acceptance. |
| Serialization/LOD | A/U / M–H, P10 when measured | CDAE, RTIN, batching and fewer distant instances may help generated resources. No rewrite of original LODs, source geometry or accepted canonical payloads; retain version-pinned native smoke/contact gates for any new backend. |

## Dependencies, rights and evidence limits

[`fast.py:1–48`][fast] explicitly removes Python kernel twins and requires native functionality; current application minimum is 305. The [solver document][solver-doc] still mentions API 153, and the [Cargo description][cargo] still says Python fallback. Those are historical/stale descriptions, not an available execution path. Individual selected calls require different minimum APIs; the subset must be built and tested deliberately.

Python baseline: 3.10+, NumPy and Pillow ≥ 11. Remote map-data paths additionally use DuckDB ≥ 1.5, <2, fsspec, certifi/truststore. No new library was installed here. The full `earthfast` crate includes PyO3/NumPy, Clarabel, WGPU, image/compression, LAZ, signing and texture dependencies; isolating the numerical subset is preferable to importing that entire build graph for one solver. Reuse upstream Rust code rather than rewriting the QP; preserve its tests and dependency pins.

The [MIT license][license] is copyright 2026 TecnaGamer; retain its full copyright/permission/warranty notice in copied or substantially adapted source. This assessment does not vendor code. Clarabel is Apache-2.0 with its own [license notice][clarabel-license]; other selected Rust dependencies and inherited upstream code can require additional notices. Maintain an SBOM/notices for the actual extracted subset. MIT does **not** clear our SEGA/port assets or upstream datasets.

[`CREDITS.md`][credits] separates OSM/Overture ODbL, Meta/WRI canopy CC BY 4.0, EOX 2023 imagery CC BY-NC-SA 4.0 (different from older imagery), fonts and photograph licenses. BeamNG stock payloads remain proprietary runtime references, not MIT assets to redistribute. Do not automatically import data, imagery, fonts, models or textures along with algorithms; preserve source URLs/credits and asset-specific provenance.

**Tests inspected, not run:** carriageway dense/analytic/SciPy references, inconsistent bounds/cycles, exhaustion, concurrency and failed-cache persistence; smoother pins/G2/seams (fallback branch inspected separately); junction corridor/bank/width; actual deck/girder envelope and impossible clearance; grade-separation tags/hillside/skew; terrain batch/grid/RTIN and CDAE golden-fixture tests. These are substantive reusable regressions, but mocked Lua tests and historical upstream passing counts do not verify our installed BeamNG 0.40.6/D3D12 behavior.

The [upstream architecture][architecture] includes companion-server streaming/floating origin; installers/engine-patch/rebase integration is **I** under our constraints. Offline algorithms do not require adopting that runtime. No binary patching, security changes, mandatory server or automatic origin migration is recommended.

## Integration recommendation

- **P4.0R2 now:** keep current source-branch reconstruction and gates. Borrow shared-surface/batch-invariance/seam/failed-output test specifications; do not replace actual irregular geometry with a scalar solution. No production upstream code adoption is justified for the current blocker.
- **P5 first selective extraction:** constrained native elevation kernel + thin offline adapter, hard immutable-port bounds, complete diagnostics and independent residual tests. Then G2 smoothing with fallback detection, shared junction/vegetation masks and derived bridge envelopes. Use current schemas/canonical output rather than a second World Builder. This is work inside P5, not a new milestone or authorization to generate geometry now.
- **Later:** generated-only vegetation, parking, fuel and navigation adapters within their existing phases; Japanese architecture/sign systems require new project-specific evidence/art direction. CDAE/RTIN only when measured costs justify native qualification.

Evidence cache: `D:/NotSoJapanToge_Geodata/assessments/beamng_earth_20261202`. Revision/tree metadata and selective P4/P5/future retrieval manifests record immutable paths and hashes; no repository history, release binaries or geographic datasets were downloaded. Independent reviewers worked on terrain, roads and future/licensing without editing P4.0R2 implementation. No current gate or native authorization was changed. Final verification (`verification.json` in that cache): 97 unique upstream paths checked against Git blobs, 64 Python syntax checks, 38 pinned report links and 53 frozen P4.0R2/code/evidence/package hashes matched; no functional tests were run.

[grading]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/server/grading.py#L7092
[heightmap]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/server/heightmap.py#L95
[farfield]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/server/farfield.py#L1220
[native]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/native/earthfast/src/lib.rs#L5750
[terrainpatch]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/server/terrainpatch.py
[terraintex]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/server/terraintex.py#L47
[lua-terrain]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/mod/beamng_earth/lua/ge/extensions/beamngEarth/terrain.lua
[lua-patch]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/mod/beamng_earth/lua/ge/extensions/beamngEarth/terrainpatch.lua
[lua-far]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/mod/beamng_earth/lua/ge/extensions/beamngEarth/farfield.lua
[cdae]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/server/cdae.py#L453
[carriageways]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/server/carriageways.py#L198
[solver]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/native/earthfast/src/carriageway_solver.rs#L128
[roadsmooth]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/server/roadsmooth.py#L94
[junctions]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/server/junctions.py#L70
[corners]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/server/roadcorners.py#L99
[roads]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/server/roads.py#L7165
[approach]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/native/earthfast/src/approach.rs
[gradesep]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/server/gradesep.py#L245
[lanes]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/server/roadlanes.py#L14
[width]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/server/roadwidth.py#L146
[bridges]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/server/bridgetypes.py
[roadmesh]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/server/roadmesh.py#L1150
[roadapproaches]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/server/roadapproaches.py#L11
[bridge-doc]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/docs/BRIDGE_CLEARANCE.md
[vegetation]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/server/vegetation.py#L136
[parking]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/server/parking.py#L46
[fuel]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/server/gasstations.py#L1775
[buildings]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/server/buildings.py#L873
[furniture]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/server/furniture.py
[signs]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/server/roadsigns.py
[navgraph]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/server/navgraph.py
[fast]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/server/fast.py#L1
[solver-doc]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/docs/CARRIAGEWAY_SOLVER.md
[cargo]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/native/earthfast/Cargo.toml
[license]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/LICENSE
[clarabel-license]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/docs/licenses/Clarabel-LICENSE.txt
[credits]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/CREDITS.md
[architecture]: https://github.com/TecnaGamer/BeamNG.Earth/blob/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f/docs/ARCHITECTURE.md
