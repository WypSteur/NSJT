# P4.0R5 — Adaptive generated terrain construction

Status: **bounded crossing02 reconstruction verified; complete experimental world Blocked.** No ZIP, native proposal, staging or game start. Original stage geometry, Forest, Option B planes, frozen road and prior evidence remain immutable. This is a partial engineering result, not a playable-world acceptance.

## Implemented

`tools/p40r5_constraints.py` implements sparse constrained PL terrain fitting with SciPy/HiGHS. It minimizes L1 departure from previous generated elevations. Exact road/P33/retained-boundary heights, finite source cap inequalities and vertex bounds are hard constraints. Thirty-two directional inequalities inscribe the actual L2 facet-gradient disk: at most 0.48153% additional restriction. A failed LP alone does **not** prove general L2 or alternate-topology infeasibility. Success requires convergence, residual checks and independent cross-product gradients on actual serialized triangles.

`tools/p40r5_adaptive.py` starts from the actual R4 affected parent facets. It releases incompatible generated boundary edges and their finite incident stars. Same-sheet fixed-control checks use actual connected triangulation paths, never XY shortcuts through holes. Bounds: 128 fronts, 16,000 old facets, 14,000 m², four LP calls, 30 seconds per LP. These are construction budgets, not artistic limits or a radius search.

Actual output `D:\NotSoJapanToge_Geodata\p40r5\adaptive12` reaches front 93, 9,157 selected old facets, 5,198.707725 m² and 148 retained interface edges. One LP suffices after feasibility checks: 1,960 iterations, residual 9.997e-9. Its 2,299 new facets have maximum gradient 1.0000000000012381 (45.000000000035°), within the declared 1e-7 verification tolerance. Hard height error is zero. No global density increase occurred.

Independent review found genuine nanometre-scale cracks in earlier attempts. The final implementation nodes a **single shared generated planar arrangement** before triangulating its ring and inset. A documented 1e-7 m generated Boolean precision is used; new outer points reattach to exact retained edges. Original P33 resources remain byte-identical. Generated inset vertices remain on their finite P33 parents within 6.58e-8 m; no heightfield extrapolation or source re-export occurs. This numerical derivative convention is explicitly reported, rather than described as bit-identical generated geometry.

Adaptive12 independently passes internal topology and retained-interface checks. Its 548,153-face engineering geometry has SHA-256:

`7c5a42de784a92e5c15b6d0216a55e10a4c21428576e635aa4513ac89993e5cb`

`adaptive_repeat01/geometry.npz` and local construction repeat byte-for-byte. The failed/development directories remain unchanged. `adaptive07` contains no completed construction receipt because its numerical guard interrupted construction; it is not a successful attempt. Final success follows the actual shared-arrangement correction, not a waiver of earlier topology failures.

## Active interfaces and infrastructure

`tools/p40r5_interfaces.py` distinguishes render+collision, render-only, collision-only, disabled and unresolved activation. The focused frozen-controller review establishes that source `_soko`/mountain05 visibility toggles are not executed by the current log-only authored-level controller. Disabled source walls therefore receive **no active support credit**. No original object is activated.

The two lower-cliff chords receive 33 explicitly generated finite seam/fan facets against active physical source support. They pass their bounded old/new/source/road contact query. X-trim removal is explicitly superseded where its exact original facet is now reconstructed by the adaptive domain. It is not reapplied as a count exemption.

The sample1822 construction remains **rejected**. A five-parent finite replacement trial leaves seven nonzero open edges plus a collapsed edge/face. None of the eight reported edges has full retained collision support; some unsupported boundaries are 15.23, 25 and 38.66 m long. Adding copies of hidden source reference facets is insufficient to close this interface. The successor converter rejects collapsed generated reference facets before contact qualification. Historical `interfaces03` evidence is retained as a rejected construction, never a production asset.

`tools/p40r5_infrastructure.py` constrains every vertex of finite source/soil intersection polygons using barycentric inequalities. Infrastructure04 lowers generated soil under 94 actual support facets, preserving source payloads and collision flags; 544 vertices move by more than 1e-9 m, maximum downward change 0.259163 m (811 vertices differ bitwise). Independent finite-cap replay passes this local construction. It does not qualify inherited steep collars as ordinary terrain.

The actual recomposed query reduces the formerly unresolved 744 nonqualified infrastructure pairs to **58 nonfoundation/nonForest pairs**: 8 for consumer `249d…`, 46 for `63fe…`, 4 for `eaa…`. These are unresolved contacts, not 58 proven defects. The original 824 foundation pairs retain their separate functional policy; no blanket exemption is introduced.

However, infrastructure04 moves the finite soil interface under Forest node141 by about 0.15 mm and breaks its previously closed planted contour. Its local cap success is therefore **not accepted as a complete correction**. Infrastructure05 preserves the previously qualified six-facet soil patch but is infeasible in that constrained model. Infrastructure06 diagnoses 42 explicit finite-cap/bound rows before LP; four unique fixed-vertex groups independently reproduce. Worst example:

- World XY `[-7680, 2199.489317711]`.
- Conserved soil minimum Z `675.4919542562052`.
- Actual finite source support Z `675.4918`.
- Required change to this model: `0.00015425620518 m`.

This is a contradiction between the **current cap and conserved-soil policies**, independent of the gradient polygon. It is not proof of global geometric or physical impossibility, nor authority to move a tree, change original geometry or waive contact verification.

## Composition and artifacts

`tools/p40r5_composition.py` merges actual branch patches by exact original indexed face identities. It rejects conflicting vertex edits, overlapping replacements and retained collision/owner/role changes; new generated owner IDs are namespaced. The single superseded X deletion is explicit. Geometry is reproduced in `composition03` and `composition_repeat01`:

`003d69074e21180c0b5b094c05287d8d48dbc2c9a20591837cfd67649c184da3`

This 548,192-face, 294,220-vertex **partial, blocked engineering composition** contains adaptive12, the lower seams and the infrastructure04 trial with source-owner08 preserved. It deliberately excludes the rejected sample1822 addition. Its root141 regression is recorded, not concealed. It must not be used as a runtime release.

Other modules: `p40r5_verify.py` performs actual 22-consumer contact requery and finite retained-support inspection; `p40r5_preview.py` produces actual before/after sections and a finite 3D preview. Artifacts are private under `D:\NotSoJapanToge_Geodata\p40r5`.

See [verification](P4_0R5_VERIFICATION.md), `preview01/before_after_sections.png`, `preview01/constrained_patch_3d.png`, and machine-readable `preview01/finite_sections.json`. These are offline geometry views, not game screenshots.

## Exact exit condition and next construction

No complete-world ZIP or runtime proposal is justified. The next work is bounded to:

1. Reconstruct sample1822 with a complete finite active boundary arrangement and nondegenerate generated end interfaces; cloning the five reference facets is inadequate.
2. Resolve the specific source support / root-soil joint around `[-7680,2199.49]` using source-qualified physical ownership, without sacrificing node141 continuity. Requery the 58 remaining contacts by actual component function and accessible-space clearance.
3. Compose only qualified corrections; then recheck the nine coverage witnesses, meaningful terrain accuracy and source/road/Forest clearance. Regenerate affected generated vegetation/parcels only after soil qualification, and build one deterministic standalone ZIP if all gates pass.

No artistic decision is required to understand these blockers. The smallest engineering choice is the finite joint ownership/construction policy at those named interfaces; another broad terrain, GIS or stage audit is unnecessary. P5, upstream reuse, normal profiles, installation, cleanup and native execution were not entered.
