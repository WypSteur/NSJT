# P4.0R — Integrated landscape implementation

Status, 2026-12-02: **concrete engineering overlay built and independently verified; complete integrated release Blocked**.

## Actual artifacts

All private generated outputs are under `D:/NotSoJapanToge_Geodata/p40r`:

- `terrain_seed05`: 41.982605 km² reconstructed regional geometry, saved mapping, constraints and adaptive residuals.
- `environment_qualified06`: 2,265 parcels and 4,351 new placements; originals untouched.
- `boundary_road_collars10`: eleven source-qualified 3D local transition prototypes, 9,775 triangles. **Not yet integrated into the regional surface.**
- `canonical_overlay_qualified06`: actual standalone-world overlay resources, registry, mappings and scene patch.
- `previews_qualified06`, `previews_lateral05`, `visibility_preview05`: actual-mesh regional, elevation, ownership, cross-section, forward/lateral and visibility previews. Illustrative colors/cameras; not BeamNG renders. Earlier `previews_seed05` retains the prefilter 4,364 plant markers.

The overlay preserves the `not_so_japan_toge` level, one Forest manager and controller. It removes one superseded generated foundation instance, retains all original source dispositions/accepted stage payloads, and appends generated resources to the canonical registry. It does not require either original ZIP at runtime.

Independent actual serialization QA passes 10,510 checks. All 532,837 regional facets reproduce the NPZ within 5.684×10⁻¹⁴ m; active source records, all 69,337 Forest placements, 35 original types, road deck/seams and Option B planes remain unchanged. The accepted 2,448 source-record disposition scope includes eight previously excluded distant shells; 2,440 active inherited records remain preserved. No new source exclusion occurs.

## Measured engineering scope

| Resource | P4.0 partial | Current overlay |
|---|---:|---:|
| Regional area | 23.798 km² | 41.982605 km² |
| Regional triangles | 75,824 | 532,837 |
| Logical chunks | 129 | 273 |
| Added collision triangles | 59,149 | 324,987 |
| Added static consumers | 499 | 855 |
| Added canonical resources | 512 | 867 |
| Added generated Materials | 7 | 6 |
| Actual overlay payload bytes | 35,670,310 | 100,436,289 |
| New texture payload bytes | 0 | 0 |

The substantial triangle/collision growth has not produced a passed seam/error gate. It is an engineering result, **not a recommended production density or forecast for ten additional stages**. No FPS, VRAM or native loading measurements exist for this world revision.

A final integrated ZIP is deliberately **not created**: mandatory geometry gates fail. Final ZIP size and full-world native performance therefore remain Unknown, not estimates presented as measurements. The reusable overlay avoids copying the accepted 584 MB world repeatedly.

## Remaining mandatory blockers

1. Couple the qualified 3D collars and regional terrain without overlapping generations or open endcaps; crossing02 is still rejected.
2. Resolve actual source-boundary residuals and multivalue ownership; the 2D heightfield still has 12 incompatible seed constraints.
3. Pass adaptive error limits; 52,712 sampled queries fail, with maximum 49.344623 m. Preserve exact boundary coordinates to eliminate tiny welding slivers.
4. Correct attributed generated-terrain intersections with original collision/scenery/Forest geometry.
5. Extend/qualify driver-view coverage: nine uncovered expected-land targets and attributed Unknown observations remain.
6. Complete generated vegetation/card suitability beyond the targeted 13 removals.

The next useful engineering step is one combined regional/3D ownership compiler and local source-scenery fitting, not another native driving baseline. These changes remain generated-only.

## Runtime boundary

No staging, profile creation, game launch, deletion or cleanup is performed. All prior starts remain consumed. No native proposal is issued for this blocked revision. Once corrected geometry passes, a new exact proposal must pin the final package, requalify physics-query expectations, include the missing planar views and request fresh authorization. Historical Z=0 query observations are not transferable acceptance rules.
