# P4.0R boundary subsystem — 2026-12-01

Observed / independently measured source analysis; successor terrain closure remains unverified.

The immutable P3.5R ZIP SHA-256 is `73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d`. All work here reads that archive and writes separate private generated analysis. Original `landscape03` remains historical; its heights are no longer source constraints.

## The original 21 samples

Deterministic stage-qualified connected components at 250m grouping distance produce five regions, not 21 independently defective junctions:

| Region | Samples | Source consumers | Old foundation coincidences | Minimum physical road-edge XY distance |
|---|---:|---|---:|---:|
| Akagi perimeter | 6 | mountain_00 | 6 | 30.000m |
| Akina mountain04 perimeter | 9 | mountain_04 | 0 | 648.714m |
| Akina remote lower/upper perimeter | 2 | mountain_soko | 0 | 1702.753m |
| Akina multi-consumer roadside region | 3 | mountain_soko, mountain04, mountain05 | 3 | 12.000m |
| Akina roadside region | 1 | mountain04 | 1 | 12.000m |

Full source consumer, canonical member, original alias, DAE geometry/node path, primitive and triangle index, actual world-space facet and normal are retained in `boundaries07/conflict_regions.json`. All four offending consumers have exactly one instantiated geometry, `base00/start01/node_a200`; competing instantiated LOD geometry is not the observed cause. Native active detail/render selection remains Unknown. The numeric suffixes are recorded verbatim without guessing engine selection.

## Implemented ownership

`load_constraints` clips **every actual facet edge** to the exposed projected union boundary. Open topological mesh edges alone were insufficient: a closed mesh also has a projected silhouette. This correction recovers the nine Akina boundaries missed by the first intermediate implementation.

The complete raw set is 1,638 source-qualified edges. It carries 929 co-located endpoint-pair height events; these are pairwise samples with duplicates, not 929 independent defects.

`upper_exterior_constraints` splits source intervals at actual facet projection boundaries and plane-height crossings, then selects the first geometric vertical-ray hit from above. Actual upper rims of original vertical cliff facets are valid 3D hits even without an upward normal. Lower branches and two unresolved global downward-facing cases are retained separately. No native LOD, shader visibility or terrain-contact assertion is made.

Tolerant barycentric clipping bounds both physical XY tolerance and barycentric extrapolation. This prevents nearly vertical sliver facets from extrapolating huge false elevations across the numerical neighborhood. Actual contour edges additionally represent zero-XY-area vertical cliffs. Final `boundaries07` contains 1,624 selected segments, 711 retained lower-branch interval dispositions and two unresolved global cases. The selected segments still have 109 different-height endpoint-pair events: geometric upper interface selection does not make every original perimeter into one single-valued heightfield.

`first_hit_projection` applies the explicit upper ownership only to numerically co-located feet within 1e-5m. Equidistant distinct XY feet with incompatible heights are returned as ambiguous. This avoids dependence on STRtree insertion order. Independent actual-source endpoint QA found 99 differences above 0.1m in 2,790 queries versus the root's earlier exact-nearest policy, maximum 36.1518m; see `boundary_segment_policy_qa01.json`. This is a real successor field defect to correct, not permission to move source geometry.

## Actual successor scope

`boundary_scope03` uses the real `visibility_seed03/adaptivecoverage.geojson`, its explicit 0.081m construction-moat closure, and subtracts the source-ground, frozen physical road lane and both actual Option B plane footprints. Domain area is 41.982605km². Of 109 endpoint-pair events, 59 events at 43 distinct XY locations touch the current generated boundary. Neither unresolved downward-only interval is active there.

Only nine of those 59 pairwise events have an original vertical facet spanning both branch heights within the declared evidence screen. Fifty do not. They must not be blindly converted into walls or called authored cliffs. Their lower-branch visibility, actual successor geometry and source surface ownership need explicit disposition. See `boundary_cliff_evidence01.json`.

`repair_source_cliff_fans` is a real generated-only 3D collar helper. It duplicates a source-boundary corner into its two proven branch heights, preserves contiguous generated fan topology and closes the intervening 3D face. It requires a proven original vertical facet spanning both source levels; it rejects arbitrary wall creation, ambiguous fans, missing exact corners and protected road intersections. Its default 50m height /128m reach values are explicit bounded prototype design limits, not safety or BeamNG acceptance criteria. No actual successor repair has yet passed artifact QA; do not describe the helper's synthetic tests as applied-world success.

## Tests and limits

`python -B -m unittest discover -s tests -p test_p40r_boundaries.py -v`: 14 tests passed, including actual source-artifact provenance, closed contour clipping, exact feet, co-located first-hit ownership, ambiguous distinct feet, source-plane crossing, vertical source rims, rejected arbitrary walls and generated-only fan topology.

No BeamNG start, staging, source edit, normal-profile mutation or claim of native visual/collision acceptance occurred. The root successor mesh must still be inspected quantitatively, then the actual permitted collars applied and independently checked. The preserved physical road and original junctions remain authoritative.
