# P3.2 generated rural road component

**Verified static artifact:** an actual 1,072.915 m horizontal / 1,073.229 m 3D rural road deck and adjoining terrain were generated from candidate 1's measured eligible section, chainage 20,050–21,125 m (sample indices802–845). This is deliberately **partial**: it is not connected to source stages, not a new playable map and not runtime accepted.

Selection requires secondary/tertiary/unclassified context, no positive bridge/tunnel tag, raw DEM grade≤8%, sampled radius≥45 m, then at least80% agricultural/forest land-use samples, then greatest length. Missing bridge tags do not prove that no structure exists. The selected44 samples contain28 agriculture,12forest and4other-land classifications; no artificial bends were injected.

| Implemented component property | Value / status |
|---|---|
| Road width | 6.0 m generated design, not measured existing carriageway width |
| Crown / deck depth / lift | 2% crossfall each side / 0.30 m / 0.08 m above retained center ground samples |
| Sampled maximum longitudinal grade | 6.2824% |
| Sampled minimum horizontal radius | 51.3973 m |
| Sampled maximum vertical curvature | 0.0014184 m⁻¹ |
| Ascent / descent | 17.330 / 3.110 m from sampled DEM |
| Road mesh | 264 vertices, 524 triangles; closed, all undirected edge valences2 |
| Terrain side meshes | 688 triangles, agriculture452 / forest177 / other59 |
| Generated forest example | 51 independent placements using one existing canonical forest type |

The analysis profile (`p32_routes.PROFILE`) is a proposed6.5 m wide screening profile with45 m horizontal and500 m vertical radius targets; full-route vertical curvature was not accepted. The actual partial mesh uses the separately versioned `p32_corridor.PROFILE`: width6 m, maxgrade8%, horizontalradius45 m, discrete verticalcurvature≤1/150 m⁻¹. These are declared engineering settings, not a Japanese legal standard or safe-speed recommendation. The difference is explicit; no full route was accepted under a weaker hidden profile.

`tools/p32_corridor.py` reuses the accepted closed-deck backend and positive `_a300` LOD naming. Road and side terrain declare `Visible Mesh Final`; road material retains `ASPHALT_OLD`, generated soil `DIRT`. Material draw binding, collision import, actual tire support and numerical physical equivalence remain **Unknown**. No MeshRoad runtime API or synthetic physical measurements are invented.

Terrain triangles are geometrically excluded from the actual lane footprint; a hidden floor cannot mask missing road collision. Generated terrain does not alter protected original terrain. Road end caps are partial-component ends, **not source junctions**. Full-width slope/obstacle checks, source seam frame interpolation and boundary collision acceptance remain blocked.

Package: `D:\NotSoJapanToge_Geodata\p32\build\partial02\p32_geo_overlay.NOT_RUNTIME.zip` (97,115 bytes), SHA-256 `7554b24d7a1c2dbfabedc7eebd4c9270d12f30a340edc5be824a51788a9dd04e`. Rebuilt byte-identically by independent QA. No original ZIP or source-asset copy is included. Forest references resolve against the accepted canonical library when a future integrated compiler explicitly merges this component. Current partial package itself is not self-contained/stageable.
