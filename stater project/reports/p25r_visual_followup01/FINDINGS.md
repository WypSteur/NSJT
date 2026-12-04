# P2.5R visual follow-up — 2026-11-17

**Observed:** the four supplied screenshots close the earlier uncertainty about whether large forest-textured surfaces also appear in normal3D. They do. The map screenshot shows repeated near-concentric textured walls around the two stage regions. The fourth screenshot shows very large surfaces/undersides, sharp geometry edges and visible open space near the driving scene. The second shows close vegetation imagery alongside individual trees/grass. These are visible symptoms, not proof that every forest-like surface belongs to the same mesh family.

The user has explicitly chosen to suppress the distant backdrops in early **generated** versions while retaining source meshes/textures for later. That is an authorized temporary artistic/world-assembly policy, independently of whether every screenshot surface has a uniquely proven draw identity. Root implements the bounded eight-instance exclusion separately; this read-only work does not alter a build or profile.

## Correlation and remaining limits

The already measured source assets provide eight strong candidates: four thin circular distant-view shells per stage at approximate scales/radii2.9,3.7,5.1 and7.0km. Their original source geometry, transformed footprints, alpha-tested materials and positions explain the kind of repeated concentric textured wall visible in the map image. The source controllers' optional bigmap branch hides the original `exported` group and substitutes satellite geometry; the unified controller intentionally does not perform this swap. Both facts remain supporting evidence rather than a captured per-draw identity.

The fresh native Observation evidence contains **one `precheck` sample only**, with `bigMapActive:false`, ordinary `orbit` camera and FOV65.000098°. No `map_overview`, `map_close`, `scene_akina`, `scene_akagi` or final sample was recorded. Therefore those camera coordinates must not be assigned to any supplied screenshot. Normal exit0 and screenshot inspection do not convert the incomplete labelled-capture sequence into a Passed planned visual gate.

At that precheck, all eight named distant-shell candidates are found, report `hidden:false`, `isRenderEnabled:"false"`, `useInstanceRenderData:"1"`, `collisionType:"None"`, and their expected canonical shape paths. Both satellite consumers report hidden. Native `bigMapLevelBorderVisible` is0. These getters are object-state observations, not direct draw attribution. The apparent earlier three-band count and actual four source instances per stage are still not a proven one-to-one correspondence.

The native `getWorldBox` bounds need not numerically equal the tight transformed-vertex AABBs: a rotated conservative local mesh box may be larger than the actual rotated circular shell. This difference is not itself evidence of corrupted geometry, scaling or a coordinate-transform regression.

No image contains a source object identifier or a linked camera snapshot. A future visual test should confirm the bounded suppression's effect rather than claim this static/screenshot correlation proves every artifact's identity. In particular, local `kakiwari`/forest billboard scenery and actual vegetation placements are separate retained resources and must not be removed by the eight-backdrop policy.

## Utility pole in image3

**Observed:** image3 shows a utility pole close to a road edge. Its exact world position, source DAE member and collision interaction cannot be identified from this unlabelled perspective screenshot. It is not justified to relocate or delete it.

**Verified retained-manifest comparison:** the current packaging-only revised ZIP contains2,363 TSStatic records. All2,362 original source-qualified TSStatic names remain represented; the only extra is the disclosed `p25_omitted_position_witness`. That witness duplicates the source Akagi `SM_akagi_dry_forestA_00_47511802_51e561b5.dae` consumer from original `main/missiongroup/exported/items.level.json:736`, has collisionNone and render-disabled settings, and contains no newly authored utility-pole mesh. The source-preserving importer has no utility-pole-generation step. Accepted complete geometry/transform preservation remains the baseline.

**Conclusion:** there is no importer-added utility pole to remove. The pictured pole's precise source consumer remains Unknown; retain it under the user's instruction to leave original source poles unchanged. Do not infer that its apparent location is newly introduced by conversion or treat it as one of the distant backdrops.

## Files and verification

`review.local.json` records image hashes/dimensions, eleven-object evidence provenance, eight native candidate states, the exact native observation count and full source-qualified TSStatic coverage. `review.py` uses frozen manifests and the immutable packaging-only release01 ZIP, not a new broad source audit. It creates only this report directory's result and rejects overwriting it.

Executed:

```powershell
python reports/p25r_visual_followup01/review.py
```

Result:4images inspected,8shell candidates correlated,1native precheck,2,362source TSStatic names covered,only1disclosed forest-mesh witness extra. Source archives, completed builds, canonical resources, profile and logs are read only. No native session, retry, staging, shader/geometry mutation or new driving acceptance occurred.
