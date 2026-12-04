# P3.2 — Gameplay-scale relief and rigid XYZ placement

Current policy: the user's gameplay-scale clarification supersedes the previous fixed-world-Z restriction. **Original stage-local geometry is immutable; complete stages may receive one rigid XYZ translation and a yaw.** No scale, pitch, roll, road deformation, collision simplification or material-slot change is allowed. Literal real-world heights are reference evidence, not required world elevations.

## Implemented change

`tools/p32_placement.py` introduces explicit `nsjt-geographic-stage-placement/2` records with `translation_xyz_m`, yaw, source anchor XY and scale1. It transforms scene positions, world-coordinate AI nodes and forest positions consistently, retaining rotations/scale/metadata and the existing per-class native gates. Directions/normals receive yaw only. Source payloads are read only; no stage resource is reconverted.

Formula: `XY_world = Rz(yaw)*(XY_source-anchorXY)+translationXY`, `Z_world = Z_source+translationZ`. Thus relative elevations, edge lengths, longitudinal grades, crossfall and banking are unchanged. Tests compare **relative ΔZ**, not identical absolute world Z. TranslationZ0 retains v1's exact no-arithmetic source-Z behavior. v1 APIs, frozen reports and tests keep their original contract; their refusal of Z is historical compatibility, not the current policy.

`schemas/p32_stage_placement.v2.schema.json` publishes the contract. `configs/p32_gameplay_relief.json` declares finite search bounds, route evidence, measured source ports, contexts, grade/curvature limits and valley/climb choices. Nothing is applied to the accepted world or a runtime profile.

## Coupled search actually executed

`tools/p32_gameplay_relief.py` evaluates **108** combinations: three actual reference itineraries ×5/7.5/10km generated lengths ×four valley-drop choices ×three destination-climb choices. Akina's Z offset0 is an explicit coordinate gauge; changing it shifts the whole proposal without being mistaken for a better driving solution. Akagi's XYZ offset is solved jointly from the generated endpoint. The bounded Z search is−1000..2000m. Geographic yaw hypotheses are inputs from retained matching, configurable by that input; this particular search does not claim to optimize yaw or accept absolute geographic orientation.

The reference DEM is never overwritten. Smoothed reference heights identify valley **order/location along the itinerary**; generated heights use separate declared relief parameters. A Hermite height design includes measured departure/arrival grades, descent, a gentler rural valley and a hilly ascent. Longitudinal derivatives use actual generated horizontal chainage, with every source-polyline corner retained in the distance calculation. No endpoint-difference-only grade test is used.

Lower-port departure is approximately−0.0526704%; arrival into Akagi is **+3.811881%**, reversing Akagi's outward tangent/grade. This matches scalar endpoint slope mathematically; endpoint XY tangent, bank, crown, width and full collision seams are still unverified.

Context-specific **proposed engineering limits**, not legal/safe-speed claims:

| Context | Maximum absolute grade | Minimum vertical radius | Minimum horizontal radius |
|---|---:|---:|---:|
| Mountain exit | 10% | 250m | 45m |
| Foothill descent | 8% | 350m | 60m |
| Rural valley | 3.5% | 600m | 80m |
| Hilly approach | 8% | 350m | 60m |
| Mountain entry | 12% | 250m | 45m |

Analytic height/grade extrema and vertical-curvature stationary points are evaluated on each cubic piece. Each piece is intersected with closed context intervals and evaluated at both boundary limits, plus dense2m samples; normalized-coordinate rounding cannot hide a knot-side violation. QA found that dense sampling alone understated some rejected-case peaks; the corrected output is **gameplay03**. Earlier gameplay01 and gameplay02 remain retained. C1 height continuity and bounded one-sided curvature do not establish C2 curvature continuity; further transition refinement remains a release gate.

## Actual result

**43/108 vertical profiles pass** the declared context constraints;6at5km,13at7.5km,24at10km. No whole corridor is accepted. All12 previously compressed candidates also failed horizontal curvature, so none had altitude as its sole defect. Releasing fixed absolute altitude does not repair their unchanged cornered XY paths.

Examples along reference itinerary1, selected only to illustrate relief options:

| Generated length | Actual design descent / ascent | Peak grade | Akagi rigid Z offset | Status |
|---|---:|---:|---:|---|
| 5km | 57.4 /137.4m | 7.403% | +748.00835m | Vertical-only pass; XY rejected |
| 7.5km | 97.6 /217.6m | 7.852% | +788.00835m | Vertical-only pass; XY rejected |
| 10km | 157.8 /217.8m | 6.826% | +728.00835m | Vertical-only pass; XY rejected |

For the10km example, original Akina lower port remains worldZ668.01685m, generated valley reaches≈510.21685m, and translated Akagi lower port becomes worldZ728.01685m. Every original Akagi relative elevation stays exact; its original mountain rise is preserved above that endpoint. These are **generated design choices**, not measured GSI heights or final artistic placement. Other reference routes receive independent alternatives. No full-world collision/overlap acceptance is inferred from these numbers.

## Evidence and reproducibility

Actual output directory: `D:\NotSoJapanToge_Geodata\p32\gameplay03`.

- `search.json`: all108 proposals, context metrics, original port references, XYZ placements, DEM/design differences, failures and input hashes.
- `haruna_akagi_{1,2,3}_vertical_only.json`: actual generated3D alignment samples and separate reference elevations/context labels. Each explicitly retains horizontal failure and `runtime_ready:false`.
- `gameplay_relief.png`: reference-versus-designed elevation and actual-chainage grade plots. It is not game imagery.

From repository root, ordinary PowerShell:

```powershell
$py = 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe'
$env:MPLCONFIGDIR = 'D:\NotSoJapanToge_Tools\p32_mpl_cache'
& $py -B -m unittest discover -s tests -p 'test_p32*.py' -v
# Rebuild only into a fresh directory; completed gameplay03 is never overwritten:
& $py -B tools/p32_gameplay_relief.py --config configs/p32_gameplay_relief.json --output D:\NotSoJapanToge_Geodata\p32\gameplay_rebuild_new
```

No new GIS dependency installation was required. No native launch/staging or accepted package/source change occurred. Previous prose snapshots and migration hashes are retained under `reports/p32_gameplay01/previous_policy_docs` and `policy_migration.local.json`; previous machine evidence stays byte-identical.

## Current release gates

The ~977m source/DEM mismatch is **reference information**, no longer a mandatory fixed-Z blocker. Generated terrain can adapt to the new rigid stage arrangement, with every difference recorded as design data. The old8.35km endpoint-drop lower bound applies only to the old fixed-height experiment, not to all future layouts.

Remaining independent gates: replan a smooth generated-only XY alignment respecting meaningful road bends, context radii and actual stage/scenery clearance; complete exact source-seam frames; refine C2 transitions; establish TerrainBlock yaw/default semantics; generate and verify adapted terrain/vegetation under the new layout; then request separate native approval. No complete runnable candidate or native approval request is issued for vertical-only proposals. The existing accepted P3.1S connector and shell-free policy remain unchanged.

The final target remains one self-contained `not_so_japan_toge` level with all12 rigid original stages and physically connected generated environments. No map switching or transition system is introduced.

## Final independent verification

**Verified:**64 complete P3.2 tests pass,0 skipped, including9 new rigid-XYZ/gameplay regressions. Independent polynomial evaluation reproduces43/108 vertical passes and0 whole-road passes; maximum grade discrepancy versus implementation is below7×10⁻¹⁷ and curvature discrepancy is0 in the actual cases. All108 gameplay03 records reproduce exactly from the same input bytes.

Independent13 preservation checks include1,456 actual road triangles, all69,337 forest transformations, source hashes and five historical machine-evidence fingerprints. Root additionally reverified all13 relocated original archives plus the accepted P3.1S package/registry. All remain unchanged. No game/profile/installation operation was performed.

Evidence: `reports/p32_gameplay_qa01/README.md`, `result.json`, `final03_check.json`, `preservation_check.json`; test output is retained in that QA directory. Root pins: `reports/p32_gameplay01/artifacts03.local.json` and `final_integrity.local.json`. Earlier numerical QA findings and the corrected QA JSON-ordering harness result remain retained, not erased.
