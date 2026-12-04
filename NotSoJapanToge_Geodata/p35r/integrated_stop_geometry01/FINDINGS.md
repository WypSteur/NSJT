# Independent focused P35RI_STOP geometric investigation

**Observed:** the corrected source scene bases, six native Forest orientation witnesses and 69,337 native placement count passed their precheck. Native exit was 0. The new failure is a disagreement between finite authored geometry and two distance-only physics rays, not a recurrence of the rejected scene-matrix convention.

**Root cause: Unknown.** Neither an infinite z=0 fallback nor an Akina-specific expanded collision footprint is established by these observations. No source, scene, package, helper, profile or frozen evidence was modified. All 22 original session files were rehashed unchanged during this review.

## Actual finite geometry and captured native state

The two unchanged packaged plane DAEs each contain two finite triangles and four unique corners. This analysis transforms their actual DAE vertices with the captured native TSStatic basis, position and scale, rather than taking compiler expectations as native geometry.

* Akina native transformed corners differ from offline intended corners by at most **0.000314740 m**; Akagi by **0.000136573 m**. The negative probes are metres away from the finite edge, so this captured precision difference cannot move them inside the authored polygon.
* `akina_outside` lies **1.999943656 m outside** the native-transformed polygon. `akina_unrotated_only` lies **2.641278961 m outside** it. Both lie inside its axis-aligned world bounding box. Each returns physics-ray distance 5 m from z=5, implying a z=0 hit.
* Among captured native TSStatic collider bounds, **only the Akina planar TSStatic** nominates either segment. The finite plane itself does not geometrically intersect either ray. Bounds nomination is not hit attribution.
* The loaded authored scene contains no TerrainBlock or GroundPlane. The native context also reports zero TerrainBlocks. It does not enumerate every possible internal engine physics primitive, so this does not disprove a physics fallback.
* The log reports completed static-collision construction: 1,001,327 triangles / 673,128 vertices, 11,004 generated collision instances. These totals do not identify either hit or prove that the finite plane collision was constructed as intended.

## Quantified predictions versus all twelve observations

Distances in metres; 10 means no hit before the 10 m endpoint. The 4.99999 predictions reflect native float precision at the Akagi plane height.

| Probe | Actual physics ray | Finite native geometry | Opposite basis | Identity basis | Both plane AABBs | Finite geometry + infinite z=0 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| akina_inside | 5 | 5 | 5 | 5 | 5 | 5 |
| akina_edge_inside | 5 | 5 | 10 | 10 | 5 | 5 |
| akina_outside | 5 | 10 | 10 | 10 | 5 | 5 |
| akina_rotated_only | 5 | 5 | 5 | 5 | 5 | 5 |
| akina_unrotated_only | 5 | 10 | 5 | 5 | 5 | 5 |
| akagi_inside | 5 | 4.99999 | 4.99999 | 4.99999 | 4.99999 | 4.99999 |
| akagi_edge_inside | 5 | 4.99999 | 10 | 10 | 4.99999 | 4.99999 |
| akagi_outside | 10 | 10 | 10 | 10 | 4.99999 | 10 |
| akagi_rotated_only | 5 | 4.99999 | 4.99999 | 4.99999 | 4.99999 | 4.99999 |
| akagi_unrotated_only | 10 | 10 | 4.99999 | 4.99999 | 4.99999 | 10 |
| independent_positive_control | 5 | 5 | 5 | 5 | 5 | 5 |
| independent_negative_control | 10 | 10 | 10 | 10 | 10 | 10 |
| Matches within 1 mm | — | **10/12** | **8/12** | **8/12** | **10/12** | **12/12** |

The opposite-basis and identity models retain the captured object origin and transpose/remove only its orientation; they are specific testable alternatives, not a claim to cover every possible collision-transform defect.

## Evidence-ranked hypotheses

| Interpretation | Evidence / contradiction | Status |
| --- | --- | --- |
| Correct finite geometry with native hits from an additional z=0 physics surface/fallback | Fits all twelve distances. All five Akina rays cross z=0; the three existing negative controls outside Akina remain entirely above z=0. **No far-empty z=0-crossing negative control was collected.** | Plausible; unverified. The perfect fit does not prove implementation or a physical floor. |
| Akina-specific expanded/incorrect physical footprint, possibly arising during collision construction | Only Akina's native collider AABB nominates the two failing rays. Both are outside its finite triangles but inside that box. | Plausible; unverified. No physics triangle/consumer identity was captured. |
| Both large two-triangle planes reduced to AABB collision | Would also hit both Akagi negative rays; those actually miss. | Contradicted as a universal explanation. Akina-only variant remains unverified. |
| Collision yaw universally opposite the captured visual basis, or yaw universally ignored | These models each mismatch four actual distances, including `akina_edge_inside`, `akagi_edge_inside` and `akagi_unrotated_only`. | Contradicted as the sole universal cause. |
| Ordinary captured transform rounding | Native corner differences are sub-mm; failed points are about 2.0 and 2.64 m outside. | Insufficient to explain these polygon classifications. This does not rule out an unrelated native collision numerical/tiling defect. |
| Generic huge-triangle tolerance or collision-batching defect | Both planes have the same bounded two-triangle topology, but differ in origin, yaw, height and material. No collision implementation or per-triangle native output is available. | Unknown; cannot establish causation or choose a tessellation workaround from this session. |

## Installed-engine-supported read-only distinction

Installed `lua/ge/extensions/editor/rayCastTest.lua` explicitly separates its Gameengine Raycast mode (`Engine.castRay`) from Physics Raycast (`castRayStatic`). Therefore agreement with finite scene geometry is not guaranteed merely because object transform/bounds are correct.

Installed `lua/ge/ge_utils.lua:1329` provides `castRay(origin, target, includeTerrain, renderGeometry)`, backed by `Engine.castRay`. It documents nil on no hit, otherwise a table, and converts `pt` and `norm` to vec3. Installed MCP scene tooling uses the same wrapper, records those two fields and any additional primitive-valued fields. No stable object ID/name return field is demonstrated by this inspected code; do not invent one or equate a ray hit with TSStatic identity.

The installed Lua consumers consistently interpret `castRayStatic(origin, direction, length)` as a numeric distance and use a value at/above length as no hit. Its native implementation and any z=0 fallback semantics are **not present in the inspected Lua files**. No arbitrary collision flags or unverified optional parameters are proposed.

Official [TSStatic documentation](https://docs.beamng.com/modding/levels/level_classes/tsstatic/) describes visible-mesh collision and notes that ray-query contexts can use different shape representations. It does not document this failure or a zero-height fallback. The [historical official API announcement](https://beamng.com/game/oldblog/get-busy/) describes a distance-to-static-geometry/ground query, without establishing current no-terrain or negative-z behavior. Third-party forum suggestions were not used as implementation proof.

## Smallest discriminating future observation

This is a proposal only: fresh profile and separately approved start, same unchanged ZIP, no driving, no geometry/material/visibility/collision mutation, no reloadCollision and no editor.

1. At the two failing Akina segments and one matched Akagi negative/positive control, record `castRayStatic`, `Engine.castRay(from,to,false,false)` and `Engine.castRay(from,to,false,true)` side by side. Record nil versus hit, `pt`, `norm` and only observed primitive-valued extra fields. Preserve Unknown attribution if no supported identity is supplied.
2. Add far-empty XY **[10010,-10000]**, already outside the isolated control deck's footprint, with four independent segments: z=5→−5; z=15→5; z=−5→−15; and z=−5→5. Recheck all source/forest/generated collider bounds before approving these exact new controls. The first distinguishes a global z=0 return from a footprint limited to Akina; the other segments separate crossing, above-zero, below-zero and direction effects without assuming fallback behavior.
3. Retain the known positive deck ray z=105→95 at [10000,−10000]. It validates the APIs within the session while staying separate from z=0 questions.

An observation-only helper must collect the complete bounded set even when the exploratory queries disagree with finite-geometry predictions; that disagreement is the evidence being sought. It must not mark finite footprint/contact Passed, permit driving or weaken the integrated crossing STOP. Invalid inputs, API exceptions or integrity failure still stop the session. A far-empty z=0 hit would support a broader physics-query behavior; it would not alone prove a drivable infinite support surface. No geometry change is justified until these mechanisms are distinguished.

## Reproducibility and preservation

`analyze.py` in this directory reproduces the Möller–Trumbore finite triangle predictions, native AABB relationships and input hashes. It requires a fresh output directory for a repeat; do not rerun it over these frozen review outputs. `result.json`, `plane_geometry_and_native_bounds.json`, `probe_model_comparison.json` and `frozen_session_before.json` retain machine-readable measurements and all exact package/contract/log/installed-source hashes. The frozen integrated ZIP remains SHA-256 `73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d`.
