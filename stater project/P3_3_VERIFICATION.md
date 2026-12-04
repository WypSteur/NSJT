# P3.3 — Verification and release gate

2026-11-25 closure of the 2026-11-22 static artifacts. **Offline implementation complete within the documented component scope; complete rotated-world runtime release remains BLOCKED.** No package was staged, game launched, original stage modified or completed profile reused.

## Actual outputs

| Artifact | Location and scope |
|---|---|
| Bounded XY/relief search | `D:\NotSoJapanToge_Geodata\p33\engineering02`: 24 alignments, each with 12 relief evaluations; all failures retained |
| Corrected full road geometry | `D:\NotSoJapanToge_Geodata\p33\engineering03`: three actual closed road meshes, source sections, placements, conditioning reports and XY/elevation preview |
| Canonical road resources | `D:\NotSoJapanToge_Geodata\p33\resources01`: three alternative roads plus one project-authored asphalt definition; four append-only registrations |
| Canonical landscape layer | `D:\NotSoJapanToge_Geodata\p33\resources_landscape01`: the unchanged landscape03 geometry with two additional canonical registrations (mesh +project-authored DIRT material), referencing the road-resource layer without copying its assets |
| Complete source clearance | `reports/p33_clearance04/haruna_akagi_3_7500_3301`: actual envelope, deck and stage checks with narrow explicit source-junction qualifications |
| Terrain development | `D:\NotSoJapanToge_Geodata\p33\landscape03`: 37,520 vertices / 60,016 triangles, actual variable-width shared road edges, 78,792 DEM queries with per-vertex provenance; initial rejected landscape01 and intermediate02 retained |
| Independent QA | `reports/p33_independent_qa02`: original integrity, continuous extrema cross-checks, actual source seam transforms, mesh robustness, material closure, reproducibility and source-contact validation |

These are component trees with no new playable mission or active original-ZIP dependency. Road scene records are alternatives, explicitly not simultaneously active. The original 1,355 DAE assets, 2,448 source records and 69,337 forest placements remain in the immutable accepted library; this phase does not claim to have compiled or natively verified a new fully transformed world.

## Readiness matrix

| Gate | Current result | Limit |
|---|---|---|
| Source archives, accepted P3.1S ZIP and registry | Verified by independent hashes: 15 checks | Historical records and all previous runtime evidence retained |
| Actual moving-waypoint optimizer | Verified by static tests; 24 bounded proposals | Local finite search, no global-optimality claim |
| Coupled generated C2 relief/full-strip grade | 20/24 planning passes | Original source second derivative Unknown |
| Three genuinely different itineraries | Independently verified | No final artistic choice |
| Exact source cross-sections | Verified from source ZIP → independent rigid transform → actual DAE | Numeric precision, not geographic survey precision |
| Closed physical road geometry | Verified manifold and positive detail naming | Native importer/collision for these new roads Unknown |
| Conditional float32 robustness | Corrected meshes have zero collapsed triangles | Actual engine vertex storage precision Unknown |
| Full source envelope/forest/stage clearance | Route3 7.5 km passes bounded static checks | Conditional on recorded/inferred source defaults and mathematical terrain transforms; narrow named source lips retained |
| Canonical generated material closure | Road and landscape typed dependencies Verified; old registry entries unchanged | Actual new draw binding and tire-ground selection Unknown |
| Generated terrain | Landscape03 passes actual source triangle checks and lane-exclusion tests | Original-stage boundary blending away from the road edge, drainage and native acceptance remain Unknown |
| TerrainBlock yaw across rendering/sampling/collision/material/bounds | Unknown — mandatory release blocker | Exposed rotation field and old zero-yaw driving are insufficient |
| Class-specific omitted transform defaults | Partly observed/inferred, not fully verified on current native classes | Do not fabricate identity defaults globally |
| New whole-world native contact, performance and visual acceptance | Unknown | No launch/staging permitted by this phase |

## Corrections made without weakening gates

Independent QA found that inserting a generic lateral fraction0.5 alongside the measured source fraction0.49999996169961913 created submicrometre strips. Under a conditional float32 local-position stress, thousands of old generated triangles collapsed. New `source_lattice` retains the exact union of original source fractions and introduces no almost coincident generic midpoint. No source vertex was rounded or merged. The refined three meshes have zero collapsed triangles; minimum doubled triangle area is about0.03679 m² for the selected road. Frozen engineering02 remains unchanged.

A separately discovered inherited contact-localization defect extrapolated clipped points beyond an actual source triangle. The new P3.3-only clipper bounds interpolation to the convex input and has an actual-source regression. P3.0 code and historical results were not edited. Raw contact reports remain raw; explicit named, measured qualifications are separate files. A 10 mm source marking lip is not called zero overlap or numerical tire equivalence.

The initial combined test run contained one verifier error: a generated COLLADA triangle symbol includes a `-material` suffix, while its referenced Material object's name carries the canonical identity. The verifier now follows the actual symbol → instance target → library Material name → definition/mapTo chain. It also checks triangle symbols against declared bindings. The failed test output remains `reports/p33_verification02/tests.txt`; later output is versioned separately.

## Generated terrain result

The first side-terrain mesh genuinely intersected two protected noncolliding Akina mountain shapes in four triangle pairs. Those failures were retained rather than waived. The refined generated-only footprint narrows the right outer band from30 m to12 m near the measured conflicting intervals, with quintic tapers back to30 m. No source triangle, original terrain, forest instance or road vertex was changed. All physical road-frame rows are used; the inner terrain row shares the exact generated road top-edge vertices. Every terrain triangle is tested outside the full actual lane polygon, so it cannot hide missing road collision.

The final raw terrain/source check has three objects / eleven triangle pairs. A strict separate qualification shows they touch **only** the exact nominated source road/roadside boundary polylines, with zero measured distance. There are no other source scenery, forest, terrain or unsupported intersections in this bounded check. Unlike the vehicle-envelope source-marking policy, the terrain qualification permits no20 mm lip exception. Evidence: `reports/p33_clearance04/terrain_landscape03.local.json` and `terrain_landscape03_qualified.local.json`.

The landscape is generated design: road-relative heights plus35% of corresponding lateral real-DEM relief, with explicit adaptation limits. Its per-vertex differences from the warped real reference range approximately−291.95 to+409.11 m. Both warped-itinerary queries and literal game-world-XY geographic queries are retained; they are never conflated. Source-reference MLIT zoning includes built-up and water cells, which remain warnings rather than invented rural parcels or engineered water crossings. No new trees are placed. Source terrain blending outside the measured road attachment, hydrology, land-use realism, scenery quality and native physical contact are not accepted by these geometry checks.

The frozen landscape03 positive-LOD DAE remains the original provisional engineering component. A separate `resources_landscape01` layer completes static canonical mesh/material registration and provides a proposed TSStatic scene patch. Geometry arrays and triangle index text remain exact; only generated material identities/references change. Its DIRT Material is project-authored, and its scene uses Visible Mesh Final outside the lane. It appends two resources on top of the road layer's four additions, leaving all1,973 existing road-layer registry records exact. It is not a combined world or playable ZIP, and native binding/contact remain Unknown.

The resource builder now verifies the accepted source review against the exact geometry hash, raw plan, serialized profile, qualified clearance evidence and placement hash before writing. The serialized origin must match the verified mesh origin. A stale review cannot authorize changed terrain. Actual negative regression tests cover stale geometry, profile and placements without modifying the accepted files. Independent final closure QA is in `reports/p33_closure_qa01`; it supplements the frozen Nov22 review rather than rewriting it.

## Reproduction

The retained Nov22 run has **96 tests Passed, zero skips** (64 P3.2 +32 P3.3), followed by97 tests after adding landscape-resource closure. Exact historical outputs remain `reports/p33_verification02/tests_final.txt` and `tests_final_closure.txt`. The Nov25 final closure run adds two stale-review regression tests: **99 tests Passed, zero skips, 19.428 seconds**, recorded in `reports/p33_verification03/tests.txt`. The Nov25 read-only integrity recheck also passes15/15 pinned original/accepted files; see `baseline_integrity.local.json` in the same directory. Independent checks include actual continuous-piece extrema, the three corrected meshes, source-derived endpoints, exact clipped source-triangle incidence, append-only canonical closure and deterministic road/resource/terrain repeats. This is static verification, not native compatibility.

Independent landscape03 QA confirms all60,016 triangles stay outside the lane, all3,752 left/right edge gaps are zero, all top triangles face upward and the maximum sampled lateral terrain slope0.56378 stays below the declared0.65 limit. Every one of37,520 vertex DEM-difference entries resolves to its logged source query. A fresh seven-file same-profile rebuild is byte-identical. `reports/p33_independent_qa02/terrain03.json` records the result; landscape01's historical code/provenance-repeat mismatch remains preserved rather than silently corrected.

From the repository in native PowerShell, using only the previously approved isolated GIS environment:

```powershell
$py = 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe'
$env:MPLCONFIGDIR = 'D:\NotSoJapanToge_Tools\p32_mpl_cache'
& $py -B -m unittest discover -s tests -p 'test_p3[23]*.py' -v
& $py -B tools/p33_verify.py --directory 'D:\NotSoJapanToge_Geodata\p33\engineering03'
```

To reproduce into **new, nonexistent** private directories, without rebuilding the accepted library:

```powershell
& $py -B tools/p33_pipeline.py --config configs/p33_rural.json --output 'D:\NotSoJapanToge_Geodata\p33\search_repeat_NEW'
& $py -B tools/p33_refine.py --parent 'D:\NotSoJapanToge_Geodata\p33\engineering02' --output 'D:\NotSoJapanToge_Geodata\p33\refined_repeat_NEW'
& $py -B tools/p33_resources.py --directory 'D:\NotSoJapanToge_Geodata\p33\engineering03' --output 'D:\NotSoJapanToge_Geodata\p33\resources_repeat_NEW'
& $py -B tools/p33_landscape.py --candidate 'D:\NotSoJapanToge_Geodata\p33\engineering03\haruna_akagi_3_7500_3301' --output 'D:\NotSoJapanToge_Geodata\p33\landscape_repeat_NEW'
& $py -B tools/p33_resources.py --directory 'D:\NotSoJapanToge_Geodata\p33\resources01' --landscape 'D:\NotSoJapanToge_Geodata\p33\landscape03' --output 'D:\NotSoJapanToge_Geodata\p33\landscape_resources_repeat_NEW'
```

The full new search uses the corrected current frame generator; it is not claimed byte-identical to historical engineering02. The incremental refinement explicitly derives from frozen already-crowned engineering02 frames and requires no XY/Z rerun. The landscape CLI uses its current v2 profile; exact historical repeats must use the profile recorded inside that artifact's terrain_plan.json. Independent same-input component repeats check exact bytes. Layered dependency keys separate the accepted library, GIS, stage placement, XY, vertical design, deck and terrain. Width-only changes leave upstream keys unchanged. No asset library is repeatedly materialized.

Versioned interfaces are `schemas/p33_rural_search.v1.schema.json`, `schemas/p33_candidate.v1.schema.json` and the retained rigid-placement schema2. Runtime readiness is false throughout these offline records. These JSON schemas describe exchange structure; semantic derivative, geometry, source and native gates remain separate. No additional validation framework was installed.

## Next decision and native boundary

The next native uncertainty is the TerrainBlock and class-default contract, not another original-stage driving baseline. A separately reviewed minimal fixture should compare a reference terrain and the exact proposed rigid XYZ/yaw, query each TerrainBlock directly (the global helper caches the first terrain), test footprint-edge collision/rendering/material/bounds and read omitted effective class transforms. Flat source terrain height at one interior point cannot discriminate yaw. See `P3_3_ENGINE_TRANSFORM_COMPATIBILITY.md` for supported installed read-only methods and limitations.

There is **no new approved launch scope, pinned whole-world package or executable test command** in this phase. Any future proposal must supply a fresh D: profile, exact new fixture hash, rechecked0.40.6 executable/hash, C:/D: capacity checks, protected-state reference, supported read-only observations and conditional bootstrap/session review. Stop on failure. Do not stage the component trees, rerun consumed profiles or use the accepted P3.1S crossing as proof for these new placements.

No artistic decision is required to resolve these native contracts. Final corridor length, layout and visual treatment remain user-owned after technical feasibility.
