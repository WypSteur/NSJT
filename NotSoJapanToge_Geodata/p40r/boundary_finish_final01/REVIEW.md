# P4.0R boundary continuation — 2 December 2026

The final local prototype bundle is `boundary_road_collars10`. Its actual combined geometry is byte-identical to independently reviewed bundle09 (SHA-256 `04bf9decec53955ffec486aa00268c128ed6b828235f874549303ed57132fe08`). Final module/test snapshots and input pins are retained beside this note. Historical bundles04/06/09 and all failed attempts remain unchanged.

## Observed / Verified scope

- Twelve actual source/road projected crossings retain separate 3D source and road heights; projection is not a solid mountain.
- Eleven bounded generated-only collar prototypes, 9,775 actual triangles. One crossing02 remains Rejected by the declared geometric search; this is not proof every possible landscape design is impossible.
- Pairwise collar XY overlap is zero. This does not prove complete landscape endcap closure.
- Collar05 originally crossed source roadline59 in four transverse triangle pairs. A source-qualified generated-only trim removed 0.0393639844545 square metres from four generated triangles. Original consumer, geometry, material slots, rendering flags and collisionNone remain unchanged.
- Seven new trim-boundary edges were measured at endpoints/midpoints:21 samples, all actual original source hits, maximum9.7mm height residual. This is a finite construction screen, not native contact acceptance.
- Collar00 target chords bridged source facets1595–1597. Source-facet-conforming target rows13→16 correct the generated contact. Maximum generated target-height change7.759214mm; maximum generated triangle slope43.218602degrees. Original source normals remain unchanged. No source-tangent-equivalence claim is made.
- Independent QA09:0 transverse interior/coplanar positive-area contacts,245 original-scene T contacts,21 original shared-boundary contacts,1465 frozen-road shared-boundary contacts,0 original Forest/OptionBplane contacts and0 unknown consumers. Exact source contact classification remains distinct from visual/physical acceptance.
- The full original roadline59 source-to-canonical chain (9resources including the mesh, two original material variants and six DDS resources) is retained in `boundary_finish_review01/roadline59_consumer_chain.json`.
-26 tests pass. Command: `D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe -B -m unittest discover -s tests -p test_p40r_boundaries.py -v` from the project directory.

## Exact historical21sample revisit

`boundary_sample_ledger05/before_after.json` records actual seed05 triangles against all frozen21 observations, not a resampled or conveniently selected replacement:

-18 samples meet the0.1m original-facet construction screen.
-Two samples retain24.996m residuals against a lower original cliff branch while agreeing within0.00414m with the separately qualified geometric upper rim. Both original branches and all residuals are retained; native active surface remains Unknown.
-One near-road Akina sample_1822 remains3.32975m low against the actual source facet. It is an unresolved generated-terrain discrepancy, not an original-stage defect.

## Remaining mandatory gates

These are local prototype artifacts, not a complete landscape candidate. Crossing02, regional terrain/source multi-surface closure, collar endcaps, the complete generated terrain clearance and visibility/error gates remain unresolved. The original source geometry is not changed to force those gates. No runtime package, staging, game start, profile change, registry migration, roaddeck change or Forest edit occurred in this work.

The rejected first target-normal refinement is documented in `boundary_finish_review01/target_refine07_failure.json`. The failed version did not print its maximum slope, so that value is explicitly Unknown; the later generated-profile correction does not conceal that failure.
