# P4.0 regional terrain generation

2026-12-01 — Working partial regional terrain; complete valley acceptance Blocked.

`tools/p40_terrain.py` generated `D:/NotSoJapanToge_Geodata/p40/terrain02`: **23,797,916.952 m²**, 44,781 vertices, 75,824 triangles and 129 logical chunks. World bounds are approximately X[−9157.110,−148.675], Y[−243.645,4963.694], Z[510.411,1228.847] m. Original stage placement and the 7,500.523 m road are unchanged.

The current engineering domain starts from an **1,800 m route buffer**, subtracting actual source-ground projection, the complete frozen road lane and frozen roadside foundation. This is a broad intermediate pilot, **not the requested completed view-derived valley envelope**. A supplied `coverage_geojson` can extend coverage, but automatic horizon-driven envelope refinement is not yet implemented. The coverage limitation is retained as a mandatory gate rather than presenting a fixed-width domain as a completed valley.

Logical chunks are 512 m, with a common 16 m boundary lattice. Interior sampling is 16/32/64 m according to near/intermediate/distant bands. Clipped polygons use constrained triangulation. Shared geometric vertices receive identical global heights. The serialized triangle mesh is the downstream sampling authority for vegetation and parcel slope tests.

Independent actual-triangle review confirms:

- Zero projected intrusion into the protected road lane and selected source-ground union.
- Zero unintended open edges away from intended domain boundaries.
- Domain/triangle coverage discrepancies below 0.00055 m², retained as floating-point clipping tolerance.
- Five original plant roots fall above new terrain by about 0.058–0.089 m; no root burial above 10 cm in this bounded check. This does not replace full canopy/scenery clearance.

The original `landscape03` physical foundation remains byte-identical. Its footprint is excluded from new regional collision. A separate render-only finish reuses its geometry 4 mm above the surface; the original collision remains authoritative.

The first terrain output is retained as failed evidence: independent QA found 39,764.108 m² of unwanted road-lane overlap. The corrected generator explicitly unions the actual lane into exclusions even when the context convenience mask contains only source ground. A regression test retains this failure case. No verification tolerance was relaxed to accept it.

Remaining mandatory work: resolve the 21 actual source/foundation boundary-height conflicts, replace the initial buffer with a driver-view-derived coverage envelope, bound design-to-mesh interpolation errors, and complete 3D source-scenery clearance. See `P4_0_SOURCE_BOUNDARY_INTEGRATION.md`. No playable P4 ZIP or runtime proposal is released.
