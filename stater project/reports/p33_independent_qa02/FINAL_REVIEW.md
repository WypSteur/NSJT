# P3.3 independent QA — final component review

2026-11-22. **Passed within the bounded offline component scope. Complete rotated-world native release remains Blocked.** This review used actual generated meshes, retained source ZIPs, recorded polynomials and original registry data. No BeamNG process was started, no package staged and no original or accepted resource modified.

## Evidence

| Review | Actual result | Evidence |
|---|---|---|
| Original and accepted baseline integrity | All thirteen original archives match SHA-256 and size references; accepted P3.1S package and registry hashes match, 15 checks | `baseline_integrity.json` |
| Existing P3.2 regression | 64 tests passed independently before P3.3 additions | `../p33_independent_qa01/p32_regression.txt` |
| Final P3.3 automated regression | 32 tests passed independently in 15.082 seconds | `p33_tests_final.txt` |
| Generated vertical polynomials | All 24 exported candidates checked at 200,001 positions each; reported extrema cover dense checks and generated internal C0/C1/C2 residuals are below 1e-9 | `vertical.json` |
| Exact original source boundaries | Original catalog coordinates independently rotated/translated and compared with actual engineering03 DAE vertices; maximum residual 4.55e-13 m | `deck_engineering03.json` |
| Actual road topology | Three closed indexed manifolds, edge valence2/Euler2; positive a300 detail; XML references and indices resolve; DAE numeric data match NPZ exactly | `deck_engineering03.json` |
| Geometry reproducibility | All three road DAE/NPZ/scenes reproduce byte-for-byte from frozen engineering02 parent frames, without rerunning optimizers or copying the accepted library | `deck_engineering03.json` |
| Numerical conditioning | Engineering02 submicrometre strips were identified; engineering03 source-only lattice has zero collapsed triangles in the conditional float32 stress | `geometry_conditioning_finding.json`, `deck_engineering03.json` |
| Source contact localization | Every localized point in all four final frame contacts lies on nominated original source triangles after independent rigid composition; plane residual at most 6.7e-14 m | `clearance_source_points.json` |
| Canonical generated resources | Four appended resources; all old registry records exact; numeric mesh arrays/topology exact engineering03; Material/mapTo/dependency closure; seven output files byte-identical in a fresh temporary repeat | `resources.json` |
| Final generated terrain | All 60,016 actual triangles have zero road-lane intersection area; all 3,752 left/right road-edge pairs match in full 3D; all 37,520 vertex DEM deviations resolve exactly to recorded queries | `terrain03.json` |
| Terrain repeat | Exact artifact profile used; all seven generated build files repeat byte-for-byte; no accepted library copied | `terrain03.json` |

The actual final terrain discrete lateral grade maximum is 0.56378 against the declared 0.65 screening value. Every terrain triangle faces upward. These measurements describe the generated artifact, not surveyed terrain, geotechnical stability or native contact.

## Clearance interpretation

The final selected road is `haruna_akagi_3_7500_3301`. Separate source-clearance engineering evidence is frozen under `reports/p33_clearance04`. The raw frame report retains four intersections. Qualification is restricted to named first/last-span source details: exact roadside endpoints, measured roughly 10 mm marking lips and a submillimetre original ground edge. Unlisted objects, interior contacts and excessive protrusions remain blocking. The independent source-point check confirms that the localized contacts are actual source geometry rather than extrapolated clipping artifacts.

The actual generated road deck touches its two nominated source road boundaries and the nominated roadside boundary only. Final terrain03 source checks similarly retain three raw consumers/eleven triangle pairs and qualify only exact named source-road/roadside boundary contacts, with maximum reported edge distance0. No other scenery, forest, source-terrain or unsupported geometry was waived. Raw `Blocked` reports and qualified bounded results remain distinct.

These qualifications are explicit static engineering allowances. They are not zero-overlap claims, observed tire behavior or physical-equivalence acceptance. Native low-speed junction traversal remains Unknown.

## Historical findings retained

Engineering02 geometry remains unchanged. Its nearly duplicate source/generated midpoint fractions produced thousands of collapsed triangles under a conditional float32 stress. Current native vertex-storage precision has not been established, so this was not reported as an observed native failure. Engineering03 preserves every source boundary vertex while removing the unnecessary generated midpoint fraction.

The first terrain01 repeat differed in its vertex provenance ledger after the generator gained an additional provenance field. That finding remains in `terrain.json` and `terrain_repeat_differences.json`; geometry was not silently rewritten. The final terrain03 generator/profile are pinned separately and its actual repeat is byte-identical.

## Readiness and limits

The eight project deliverable documents correctly distinguish planning, actual static geometry, qualified source clearance, native registration, human driving and numerical physical equivalence. The 5 km route1/route2 designs retain actual source-mountain intersection rejections; route3 at 5/6 km retains unchanged grade-limit failures. The source-clearance-qualified 7.5 km alternative is not claimed globally shortest or artistically selected. The 10 km option is not selected automatically.

Mandatory native TerrainBlock yaw/render/query/collision/material/bounds compatibility and class-specific omitted transform defaults remain unresolved. Complete transformed-stage compilation and a runnable rotated-world package are therefore blocked. Existing source forest counts are protection coverage, not a claim that a new world containing all transformed forest placements has run.

Generated terrain now shares the generated road's actual top edge, but this does not establish source-stage landscape blending away from the road boundary, drainage, water crossings, source-equivalent environmental behavior or new vegetation placement. No first-pass new forest is claimed. Material registration/draw binding, ground selection, friction, performance and human driving remain Unknown for these new components.

JSON schemas were reviewed as versioned interface descriptions; no external JSON-schema validation framework was installed or claimed. Semantic geometry/source gates remain separate.

No new runtime authorization was requested by this independent review. A future narrowly scoped TerrainBlock/class-default diagnostic requires its own concrete package, fresh profile, integrity baseline, capacity checks and explicit approval.
