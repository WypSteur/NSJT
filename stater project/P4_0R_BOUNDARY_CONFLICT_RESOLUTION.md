# P4.0R — Source boundary resolution

Status, 2026-12-02: **implemented offline; complete regional closure remains Blocked**. No native start or staging.

## Observed geometry

The 21 historical P4.0 conflict samples form five physical regions. Their source-qualified facets, transforms, nodes and materials are retained in `D:/NotSoJapanToge_Geodata/p40r/boundaries07`. The four critical source consumers each instantiate one geometry node; the earlier possible-LOD explanation is not established for these consumers.

The reusable solver extracts actual facet contours, resolves the upper exterior by first vertical geometric hit, and retains lower branches separately. It supplies 1,624 constraints. This is a geometric ownership rule, **not proof of native active LOD, transparency or collision selection**. A projected union is not a solid mountain.

Twelve protected-road/source contours cross in XY with different elevations. Independent actual-triangle inspection found no vertical source face spanning the road elevation at those crossings. Forcing both elevations into one heightfield creates false walls or discontinuities.

## Actual historical-point comparison

`boundary_sample_ledger05/before_after.json` binds each old sample to actual `terrain_seed05` triangles and original source facets.

| Disposition | Samples | Evidence |
|---|---:|---|
| Within original-facet 0.10 m construction screen | 18 | Actual successor triangles |
| About 24.996 m above a lower source branch | 2 | Within 0.00414 m of the qualified upper cliff rim; lower branch retained, native ownership Unknown |
| Unresolved near Akina | 1 | `p40r_boundary_sample_1822`, 3.329753 m residual |

Neither the two branch cases nor the last sample is silently promoted to complete seam acceptance.

## Generated three-dimensional transitions

`tools/p40r_boundaries.py` searches actual source contacts under a declared landscape profile, preserves every frozen road-edge frame, and rejects lane intrusion, unqualified intersections and excessive slopes. Both source-above-road and source-below-road cases are explicit. Source normals are not forced onto intentional authored hard edges.

Final local bundle: `D:/NotSoJapanToge_Geodata/p40r/boundary_road_collars10`.

- Eleven local collars, 9,775 triangles; one crossing (`02`) remains rejected after recorded bounded searches.
- No pairwise positive-area XY overlap between accepted local strips.
- Generated-only trim against original `roadline_59`: 0.039364 m²; sampled new trim-edge residual at most 9.7 mm.
- Facet-conforming source target correction at collar00: at most 7.759 mm. No original vertex changed.
- Independent actual full-scope QA of identical bundle09: zero transverse interior/coplanar area penetrations, zero original Forest/Option B plane contacts. Remaining 245 T and 21 shared source contacts and 1,465 shared road contacts are recorded.

These are **local geometry results**. The strip ends are not yet integrated into the regional mesh; 824 endcap edges in the earlier exported bundle identify the remaining coupling work. Do not mount these strips over the regional heightfield as overlapping layers.

## Verification and next action

26 boundary tests pass. Actual reviews: `boundary_finish_final01`, `boundary_trim_edge_review06`, `independent_road_collars09_01`, and `boundary_segment_policy_qa02.json` beneath `D:/NotSoJapanToge_Geodata/p40r`.

Next: compile a single ownership-consistent regional/3D transition surface, close its endcaps, and solve or explicitly reject crossing02. Re-run actual scenery clearance after that change. No source road, original scenery or stage transform intervention is authorized or proposed as an implicit fix.
