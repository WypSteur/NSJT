# Independent isolation of the proposed 20 read-only ray queries

**Verified by offline finite-geometry calculation.** All twelve original query segments and finite-geometry expectations are unchanged. All eight additional segments are empty against the known finite stage, Forest, generated-corridor, source-plane and diagnostic-control geometry within the stated margin. No native result is assumed or accepted.

Exact inputs:

* New contract SHA-256: `f3e0e349140821cdd095756f7a352aeccfd503bf290514af0a915865581590f5`.
* Unchanged package SHA-256: `73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d`.
* Previous contract SHA-256: `6defe13efcdd07bbc6451a94530b13fd770c62b10c4ca618b086ac8caf0f1b69`.

## What was actually checked

1. All **2,367** packaged TSStatic consumers match the captured native TSStatic observation coverage. Each query segment, expanded by **2 cm**, was tested against every captured native world bounding box. Every nominated source, generated, planar or diagnostic mesh was refined using its actual packaged instantiated DAE geometry under the captured native basis, position and scale.
2. All **69,337** Forest bounds were recomputed from the actual packaged placements, original shape bounds and the measured column convention. Each packaged orientation, position and scale was checked against the original source rigid placement. **No Forest bound nominates any of the twenty segments.** No old row-major or both-hypothesis instance cache was used.
3. Nominated triangulated meshes were tested using two-sided Möller–Trumbore finite-segment intersections. Reversing a segment cannot conceal an authored finite surface behind a winding convention in this conservative check.
4. One hidden source satellite shape needs a different refinement, described below. No unsupported polygon was silently triangulated or omitted.

`query_clearance.json` records every query's segment, mesh bound nominations, exact triangle hits or polygon-envelope discharge, zero-crossing state and the absence of Forest nominations. `input_hashes.json` binds the analysis, source helpers, actual package, both contracts and frozen collection.

## The eight added queries

| Query | Segment | Known finite-surface result |
| --- | --- | --- |
| zero_far_a | [10000,-10000], z=5→−5 | Empty; the diagnostic deck at this XY is z=99..100, outside the segment |
| zero_far_b | [−20000,−20000], z=5→−5 | Empty |
| elevated_far | [10000,−10000], z=538.008350025001→528.008350025001 | Empty after source satellite polygon-envelope refinement |
| zero_above_only | [10000,−10000], z=15→5 | Empty; remains below the isolated deck |
| zero_below_only | [10000,−10000], z=−5→−15 | Empty |
| akina_outside_reverse | Same outside XY, z=−5→5 | Empty against actual finite plane triangles and all other nominated geometry |
| akina_unrotated_only_reverse | Same outside XY, z=−5→5 | Empty against actual finite plane triangles and all other nominated geometry |
| zero_far_a_reverse | [10000,−10000], z=−5→5 | Empty; remains below the isolated deck |

The two reversed Akina segments still nominate the planar object's AABB. They are discharged by the actual finite triangle test, not by assuming that a broad box nomination is a hit or that reversal makes the plane disappear.

## Hidden satellite bound: a real candidate, explicitly discharged

`elevated_far` is inside the enormous native bounding box of `p24_akina_6f6a419683fdd1244e0d`, a retained source satellite object. Its source-equivalent scene flags are `collisionType: None`, `hidden: true` and `isRenderEnabled: false`. The analysis does **not** assume those visibility flags make every game-engine render query ignore it.

The shape's 4,096 authored nonplanar quads are retained by the strict parser without choosing triangulation. Their actual source position indices are unambiguous. For every quad, all authored vertices were transformed with the captured native object basis/scale/position, and its convex vertex AABB tested against the expanded query segment. **Zero of the 4,096 polygon envelopes nominates the segment.** At the query XY, the one relevant quad's vertices span approximately z=299.24..305.54, well below the proposed z=528.01..538.01 segment. Either diagonal or any triangle formed only from the original quad vertices remains inside that envelope.

This is an exclusion proof, not a conversion, triangulation or native visual acceptance. The first analysis attempt correctly rejected the absence of supported satellite triangles; its original script is retained as `attempt01_analyze.py`. The completed analysis adds only polygon-envelope discharge and preserves the source polygon ambiguity. The `result.json` method field abbreviates this mixed triangle/envelope method; the per-query evidence explicitly records the polygon-envelope branch.

## Limits and preservation

* The original twelve finite-geometry results are unchanged, including the two Akina finite misses that contradicted the previous physics query.
* These are known authored finite-geometry exclusions. They do **not** disprove a native physics fallback, internal expanded collision surface or different query representation. Those are the questions the new observation is meant to investigate.
* Native results for all new queries remain **Unknown**. No global z=0 fallback, sidedness behavior, effective hit identity, wheel support or friction is inferred.
* All 22 frozen session files were rehashed unchanged before/after this analysis. No project code, source, package, profile, installation or frozen evidence was edited. No game staging, launch, collision reload or scene mutation occurred.

The runnable analysis is retained only in this new ignored review directory as `analyze.py`. A repeat must use a fresh output directory; existing review files must not be overwritten.
