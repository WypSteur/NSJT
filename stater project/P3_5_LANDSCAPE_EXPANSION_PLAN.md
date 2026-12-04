# P3.5 — Generated-only landscape expansion strategy

2026-11-26. **Proposed next development, not generated or artistically approved.** The accepted P33 side component remains a useful60,016-triangle road-adjacent foundation; it does not establish a complete rural valley. No XY route optimization, GIS download, source mountain modification, third-stage import or massive support floor is required for this plan.

## Retained geographic evidence

Reuse the existing processed inputs under `D:\NotSoJapanToge_Geodata\p32\processed` and their raw download/license manifests:

| Input | Recorded identity / limitation |
|---|---|
| `dem_gsi_mercator.tif` | SHA-256 `5c24bec5a97d8d801455ab2aab446f0be9702a06a459ccf592415a4c17e7e1f1`;4096×5632 raster;9.5546285m Mercator pixels, approximately7.6825371m on-ground at36.48°;GSI DEM5A and coarser fallback mixture, not a uniform high-resolution survey |
| `mlit_landuse_2021.tif` | SHA-256 `209cedcf97a21592e5b433cff604f1edab103127ce360b0a7b7b07aee1e92fbe`;300×360cells;official nominal100m mesh has angular dimensions1/800°×1/1200°, not exact100m squares;2021 land use |
| `mlit_roads.local.geojson` | SHA-256 `73559f1861b07f02092aa0a937124a3168e264df3f5f0b82c28b4fe335eabe99`;184,683retained2024segments;recorded horizontal standard deviation25m;not lane-exact alignment or proved driveable geometry |

These are identities from retained `dem_report.json` and `mlit_report.json`, not new downloads or new accuracy claims. Real geographic coordinates, compressed gameplay coordinates and generated elevations must remain separate with exact transformation/provenance records. GSI elevation is not ellipsoidal and is not a literal mandatory stage altitude.

## Incremental construction

1. **Coverage envelope:** derive ordinary driver-view visibility masks from the frozen selected road frames and declared camera-height/horizon assumptions. Start with bounded lateral coverage and expand around exposed voids/valley sight lines; record chosen distances as design settings. Avoid changing the road or original stages to fit the mask.
2. **Terrain constraints:** freeze both source-stage meshes, collisions, source planes and selected road/landscape as protected boundaries. Extract measured boundary profiles only where supported. Generate transition surfaces outside protected geometry with shared seam vertices, bounded slopes and no hidden lane support. Reject intersections rather than moving source mountains.
3. **Valley and distant slopes:** sample existing DEM reference in geographic space, then apply a separately recorded gameplay-scale relief mapping anchored to the selected world placements and road profile. Add broad valley floor and surrounding hills in generated-only zones. Design elevations, compression and blending weights are generated data, not recovered source measurements. Preserve meaningful mountain→foothill→valley→approach progression.
4. **Water and drainage:** use available water evidence if retained coverage supports it; otherwise retain Unknown water-course topology. Check downhill drainage and crossing conflicts before adding rivers, bridges or embankments. Do not invent a DEM-derived channel where only a coarse raster supports a hypothesis.
5. **Land use:** resample MLIT categories with nearest-neighbor/categorical rules and a traceable geographic-to-world adapter. Use field/forest masks as broad zoning, not exact farm boundaries. Existing canonical vegetation may be reused only through proven compatible type/material resources; new placements remain distinct from all69,337 original items and avoid road/visibility/protected corridors.
6. **Roadside transitions:** expand outward from landscape03's verified outer edge. Retain its lane exclusion, exact junction seams and source-protection evidence. Add shoulders/ditches only as explicit generated resources with their own collision policy.
7. **Chunks and LOD:** propose deterministic world-grid chunks with stable IDs, shared edges and explicit vertical bounds. Measure boundary errors and avoid T-junctions; use coarser distant meshes only after native culling/LOD behavior is verified. Initial chunk size/view coverage are configurable engineering parameters, not performance claims. No source LOD alteration.

## Acceptance before a larger playable landscape

Statically check finite coverage, edge continuity, lane exclusion, source/forest clearance, generated-only resource provenance, categorical land-use handling, registry closure and repeat-build identity. Produce diagnostic driver-view coverage maps and a generated-versus-real elevation difference raster before artistic acceptance. Later native observation must confirm absence of exposed voids on representative normal driving views, terrain appearance, collision policy, actual frame time/memory/VRAM where reliably measurable and continuous driving.

No FPS, VRAM or loading estimates are inferred from triangle counts. The two flat source-plane representation decision remains independent of final valley polish. This plan does not authorize full terrain generation, scene staging or a native start.
