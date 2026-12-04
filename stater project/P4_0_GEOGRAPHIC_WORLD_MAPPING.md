# P4.0 geographic world mapping

2026-12-01 — Implemented and tested offline.

`tools/p40_mapping.py` separates geographic reference coordinates, gameplay XY, generated Z and protected source geometry. `RegionalMapping` creates a continuous piecewise-affine regional field on a triangulated disk with a convex affine boundary. Matched route chainage supplies interior anchors; unrelated DEM coordinates are never sampled directly from gameplay XY.

The unrestricted matched-anchor field folded: minimum Jacobian −21.684. The deterministic residual-attenuation search accepted fraction 0.34. All 68 final cells have positive orientation, minimum Jacobian 0.2609459, maximum 14.3456. A simple convex boundary plus positive cells provides the implemented nonfolding regional construction. Shared cell edges use the same vertices and are tested for continuity.

This stabilization sacrifices exact route-feature matching: source-anchor residual RMS **326.405 m**, maximum **571.423 m**. The resulting MLIT zones are broad inspiration, not accurately relocated cadastral parcels, streams or buildings. Fine geographic attribution must not be inferred from them.

Retained references, without new downloads:

| Reference | Actual retained file / interpretation |
|---|---|
| GSI DEM | `D:/NotSoJapanToge_Geodata/p32/processed/dem_gsi_mercator.tif`; 4096×5632, Mercator pixel about 9.55 m, about 7.68 m on the ground locally; mixed source DEM quality. |
| MLIT land use | `mlit_landuse_2021.tif`; angular cells, nominal 100 m classification, not exact 100 m field squares. |
| Real route | `reports/p32_routes01/final02/real_routes.json`, route `haruna_akagi_3`; local JGD2011 / EPSG:6677 frame defined by `p32_geo_frame`. |
| Road evidence | Existing OSM itineraries and retained MLIT road references; no new lane precision is claimed. |

Source URLs, licensing and original acquisition/vertical-datum limitations remain in `GEODATA_SOURCES.md` and the P3.2 provenance reports. All generated manifests pin the actual cached inputs. Original stage assets retain private-use/unknown-rights restrictions.

`tools/p40_terrain.py` blends frozen road-height anchors and 30% of mapped regional DEM residual relief, then adapts generated heights near actual source/foundation boundary segments. Serialized vertices retain source XY, longitude/latitude, DEM heights, land-use codes and mapping confidence. Final generated Z minus raw DEM ranges from **−289.690 to +449.502 m**; these are recorded design adaptations, not measurement error or geodetic equivalence.

Mapping tests cover affine behavior, shared-cell continuity, determinism, folded anchors, reversed/ambiguous inputs and out-of-domain rejection. Positive Jacobians do not establish drainage correctness, source seam closure or native compatibility.
