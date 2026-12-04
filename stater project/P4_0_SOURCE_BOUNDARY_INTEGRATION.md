# P4.0 source-boundary integration

2026-12-01 — Actual source-facet evidence; mandatory Blocked gate.

`tools/p40_context.py` reads the frozen world ZIP and existing source-qualified scene analysis. Full COLLADA geometry and accepted native column transforms provide 122,127 world-space triangles from 391 relevant consumers. The conservative projected ground union covers 21.264 km². It includes declared LOD geometry; it does not select an unobserved native active detail level.

Boundary fitting uses exact STRtree nearest-segment geometry. A first nearest-midpoint approach could miss long edges and was corrected with a regression test. Source segments are clipped against the actual exposed projected union boundary rather than discarded by their midpoint.

The exact facet audit is frozen in:

`D:/NotSoJapanToge_Geodata/p40/source_conflicts02/source_boundary_conflicts.json`

It compares 1,572 generated near-boundary vertices against 2,240 nearest source-facet pairs, barycentrically interpolating only nondegenerate XY facets. **21 samples exceed the declared 0.10 m engineering screen.** All include source consumer, canonical member, original member name, facet index, coordinates and competing heights. This screen is a static construction criterion, not a native contact tolerance.

Ten samples coincide with the frozen foundation boundary within 0.00001 m:

- Six Akagi conflicts: 50.72–75.21 m between foundation constraints and nearby original `mountain00` geometry.
- Four Akina conflicts: signed differences approximately −10.62 to +18.93 m involving `mountain_soko`, `mountain_04` and `mountain_05` consumers.
- Eleven other samples retain projected-boundary/LOD ambiguity or mismatched surface height.

For example, near world [−2333.911,2127.726], the frozen-side constraint is Z663.216 m while the nearby source facet is Z588.008 m, about 0.08 m away in XY. A single heightfield cannot smoothly satisfy both constraints there. This is **not proof that the original stage is defective**, nor that the closest all-LOD facet is the native visible surface.

No protected vertex, source material, collision object, Forest placement or stage transform was changed. No automatic 75 m wall, coplanar cover, new source exclusion or arbitrary height selection was used as a fix.

The smallest useful next engineering work is a generated-only 3D transition collar at these source-qualified conflicts, with explicit intersection, slope and visibility checks. Where two frozen height constraints are genuinely incompatible, investigate re-engineering only the generated foundation's outer terrain, outside the protected road deck, under a separately recorded change and regression proof. Native detail-level observation is justified only if actual LOD ambiguity cannot be resolved statically. Full integration remains blocked until a verifiable representation exists.

Other scenery beyond the selected ground/road consumers still needs complete 3D clearance. Successful XY exclusion and original-root checks do not prove this broader gate.
