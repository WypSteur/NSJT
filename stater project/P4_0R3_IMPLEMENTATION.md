# P4.0R3 — Source-aware local closure

Date: 2026-12-03. **Partial implementation; complete playable candidate remains Blocked.** No new runtime proposal or world ZIP is issued. This report does not declare the requested complete landscape achieved.

## Preserved scope

The immutable functional world remains `D:/NotSoJapanToge_Geodata/p35r/integrated01/not_so_japan_toge.zip`, SHA-256 `73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d`. Original stage geometry, rigid placements, collisions/materials, 69,337 Forest placements, two Option B planes, the physical 7.5 km road and exact junctions remain unchanged. No source/canonical conversion, road replanning, density increase, GIS acquisition, cleanup, installation/profile modification, staging or native start occurred. P4.0R2 reports and rejected outputs remain frozen. BeamNG.Earth/ADR-0001 and the prospective roadmap are not reopened or edited.

New code is additive:

| File | Implemented behavior |
|---|---|
| `tools/p40r3_branches.py` | Exact shared-3D-edge source components, vertical facets without XY area, finite wall intervals and actual cross-sections; one fixed source-informed lower-sheet fallback trial |
| `tools/p40r3_contacts.py` | Requery actual facets, distinguish Forest collision nodes from render details, require entire same-facet contact-segment coverage; strict source-owned removal rejects unsupported area/rims; reapply owner08 by geometric premises |
| `tools/p40r3_domains.py` | Explicit construction-role contracts; roles remain unqualified without geometry review; branch-qualified serialized soil sampler refuses ambiguous/missing sheets rather than taking the highest Z |
| `tools/p40r3_refine.py` | Bounded conforming refinement in two declared ordinary-reference rectangles; existing vertices and semantic role arrays retained; separate inherited distant-visual policy from physical ordinary slope checks |
| `tools/p40r3_composition.py` | Append external coverage while subdividing only required old boundary faces; preserve every old vertex and finite parent; verify all facet vertices, winding, inherited area and references |
| `configs/p40r3_world.json` | Frozen inputs, two local domains, unchanged 600,000-triangle cap, false runtime authorizations |

## Corrected source interpretation

**Observed and independently corroborated:** the source contains vertical `_soko` walls that projected scalar tests did not represent. In the retained source context, facets 45851–45854 span Z 981.65–1006.65 at the lower-cliff witnesses. Sample1822 has source walls 44439/44440 spanning approximately 648.791–673.791, with exact upper-edge adjacency to mountain facet43757. All original resources are retained.

Consequently, the historical approximately 25 m lower-cliff and 3.329753 m sample1822 scalar differences are **not measurements of equally large empty 3D gaps**. Independent finite-wall distances at the deliberately offset sample positions are approximately 0.080000 m and 0.108309 m respectively. These are sample-to-wall distances, not accepted seam tolerances. Complete finite edge coverage and the generated boundary still require qualification; no new 25 m wall is added.

`branches01` records four witness neighborhoods, source component IDs, local geometry and finite-plane sections. It preserves 122,127 selected source facets, including 1,120 vertical facets, in its read-only analysis. It is not a renewed archive audit or a native collision claim.

## Layer junctions and numerical witnesses

Independent review of `layered_ownership03` establishes:

- 196 junctions are a one-sided regional termination at two opposite coplanar halves of a continuous collar. The shared indexed 3D edge has no gap; source/vehicle ownership is a separate question.
- The remaining four-face junction is an actual tiny X crossing, not automatically a valid T contact. Its below-collar regional sliver has approximately 1.431149e-9 m² 3D area, with the third point approximately 51.14 µm below the collar. It is retained as a mandatory ownership issue, not silently deleted under a general tolerance.
- All 41 old unstable SAT witnesses are disjoint at zero tolerance. Independent finite triangle distances are approximately 0.893–10.419 nm. This resolves their interpretation as numerical near-boundary witnesses, not transverse interior penetrations. It does not qualify unrelated source contacts.

Evidence: `D:/NotSoJapanToge_Geodata/p40r3/independent_layers01/qualification.json`, `review_distances.json`, `source_wall_review.json` and `source_wall_edges.json`.

## Two local accuracy failures and semantic domains

`local_ordinary03` starts from the actual separated-sheet mesh, not rejected `source_band01` or `ownership04`. Two declared rectangles cover the retained far-reference failures. Four local splitting iterations add **20 triangles**; all existing vertices remain exact. The finite edge/centroid sample screen changes six initial failures/max3.041699 m to zero/max **1.998045643 m ≤ 2 m** over 897 final local facets.

An initial universal slope screen rejected 11 changed facets. Independent review proves that every such facet belongs to complete chunks61/63, which already had collision `None` in seed05, with stored connector distances 1715.877 m/759.646 m. The changed facets themselves are at least1260.793 m from the connector. Their parents already had slopes approximately57–73°. The final compiler retains that preexisting whole-chunk distant-visual policy; it does not select failed faces for exemption or remove collision. The 2 m reference requirement remains. Ordinary physical soil retains the 45° construction screen. Native distant appearance remains Unknown.

The roles also distinguish roadside soil, agriculture, source-owned surfaces, rocky boundaries and lower/upper transitions. A rock label cannot pass a failed ordinary facet: source-qualified controls, boundary ownership, clearance and independent geometric review remain required. No generated rocky face is accepted in this phase.

## Coverage composition actually preserved

An early application of the old generic union to the layered mesh was rejected by the new parent regression: 28 inherited parents were lost and29 faces reversed during unrelated interior welding. Its output remains `coverage_composition01`; it is not activated.

The boundary-only append implementation instead retains all existing vertices and every finite parent, splitting just one old boundary edge for the coverage interface. `coverage_composition03/geometry.npz` has **554,937 triangles**, including11,288 inherited coverage subfacets in six cells. Actual checks show:

- No missing inherited parent, reversed face or area failure.
- Maximum all-vertex finite-parent distance3.771357e-9 m; maximum parent-area difference2.842171e-14 m².
- All nine frozen coverage targets retain actual coverage triangles;270 coverage interface edges are shared exactly.
- The197 original layer junctions are retained, with their separate qualification limits.
- Current-code reconstruction into a memory hash sink reproduces the exact NPZ payload without another full asset library copy.

The composed geometry is **engineering-only**. Its parent-preservation result does not make the inherited crossing02 or other source-boundary defects acceptable. Nine-target retention is not a rerun or native acceptance of the full driver-view model after an accepted physical correction; that final view check remains pending.

## Source collision and Forest contacts

The previously verified owner08 correction is requalified on the actual new composition in `source_collision_owner01`: exactly0.5444627248 m² delegates physical ownership to original hidden `roadother_56` facet507; three generated pieces retain rendering without duplicate collision. The source collider and total render coverage remain unchanged. This is the only applied source-collision override.

The actual composed/corrected geometry is requeried against the22 retained physical-priority consumers. Collision-enabled results retain1570 unresolved new contact extents,960 boundary contacts and two exact same-facet source-native contact segments. These are triangle-pair classifications, **not1570 independent native defects**. Inherited distant noncollision policy is accounted for rather than reported as a new collision removal.

All seven Forest collision-node regions remain separately attributed. Matching endpoints or similar maximum root height does not prove complete old contact-curve coverage. Five regions have small uncovered bridge portions (approximately23–119 µm); two contain added contact extents of approximately22–148 mm. For the latter, removing whole generated faces fails finite-source coverage and rim checks: it would expose approximately22.971844 m² and0.578476 m² without proven source support. These removals are rejected unchanged.

Independent source-planted trunk/soil analysis supports a **Proposed**, per-node root-domain interpretation; it does not grant a blanket Forest waiver. Original placement origins are not reliable ground levels: the examined collision cylinders extend both below and above them. Full native equivalence remains Unknown.

The near-horizontal source-floor examples are part of two closed, consistently edge-oriented **nonconvex** authored colmesh components (60 and244 facets), connected to barrier walls. This is stronger source context than a generic floor label, but closed topology alone does not establish a safe solid Boolean or native behavior. Their convex hulls include additional volume, so no convex-hull terrain exemption or collision trim is applied.

## crossing02: bounded fallback rejected

The exact protected road/source controls remain Z666.693899624 and675.841742443 at XY[-7132.802402087,2164.852092472]. Their9.147842819 m separation is preserved. No averaging or forced common first source hit is used.

Two concrete conservative tests are retained:

1. Deleting the connected steep generated component (2056 facets,47.345578 m²) fails actual 3D rim closure:793 of1464 endpoint/midpoint probes lack a finite same-Z source/P33 parent. Projected P33 coverage alone does not qualify the removal.
2. One fixed lower-sheet blend using actual P33 facets (`branches_fallback03`) changes2902 generated vertices/5455 facets, lowers at most about11.646 m and leaves protected collar/road/source data unchanged. Affected facets over45° decrease from3684 to1388, but30 become newly/increasingly steep, three active vertices lack a finite frozen reference and maximum slope remains about89.955°. **Rejected; not composed into the engineering output.** A visually improved one-dimensional section is not full boundary/clearance acceptance.

No larger bearing/radius search or global reconstruction is started. These failures do not prove every explicit 3D construction impossible. They identify the remaining construction decision: an actual clipped/retriangulated frozen lower-sheet inset with finite side/end interfaces is required, rather than deleting by XY coverage or changing heights on the existing skinny graph. Its interface must also accommodate the separate original upper sheet without entering the road/vehicle envelope. This remains engineering work, not an artistic placement question or a request to weaken a gate.

Offline cross-sections: `D:/NotSoJapanToge_Geodata/p40r3/branches01/source_generated_sections.png` and `preview01/crossing02_before_after.png`. The latter explicitly labels the rejected trial; neither is an in-game screenshot.

## Exit

Actual local code and geometry are delivered, but the complete playable P4 objective is **not achieved**. crossing02, finite source-boundary closure, the one X-junction and remaining source/Forest ownership prevent mandatory physical acceptance. No environment is regenerated on rejected soil; existing agriculture, vegetation and road appearance resources remain retained. No package is declared ready and no native approval is requested.

Further work must address those finite local construction/ownership contracts, then requalify the actual composition, source/vehicle clearance, driver views and affected generated environment before producing one self-contained ZIP. P5, upstream adoption and the long-term roadmap remain untouched.
