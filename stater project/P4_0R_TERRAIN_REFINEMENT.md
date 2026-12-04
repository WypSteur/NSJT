# P4.0R — Terrain function and interpolation refinement

Status, 2026-12-02: **working adaptive construction; interpolation acceptance Blocked**.

## Generated design function

The retained geographic mapping has positive cell orientation, minimum Jacobian about 0.26095, approximately 326 m RMS and 571 m maximum anchor residual. It guides regional landscape character; it is not cadastral relocation or literal world altitude.

Two demonstrated missing z14 GSI tiles were acquired into a separate extension. Every retained finite DEM pixel is preserved; no original raster was overwritten. URLs, hashes, fallback layers, decoding, attribution and terms are in `D:/NotSoJapanToge_Geodata/p40r/dem_extension01/manifest.json`. The original GSI raster remains reference data.

The new function uses bilinear design interpolation. Seed05 additionally applies a normalized Gaussian kernel of 60 **EPSG:3857 projected metres** before gameplay mapping. This is an explicit generated relief decision, not a measured ground-distance resolution or a change to the original DEM. Missing geographic coverage remains missing; it is never filled with zero. This removes high-frequency reference-pixel demands from a broad regional landscape, but does not prove drainage or landscape quality.

Source guides blend actual segment projections continuously instead of switching nearest-segment heights across artificial Voronoi boundaries. Exact first-hit source boundaries and frozen road constraints remain explicit. True differing-height branches still require 3D geometry.

## Actual mesh screen

Conforming red/green edge subdivision retains shared chunk vertices. Every pass tests all triangle edge midpoints and centroids against the intended function. Declared limits are 0.10 m near the road or source seams, 0.50 m in the intermediate band, and 2 m farther away. This finite screen is not a continuous analytical supremum guarantee.

Seed05 reached 532,837 triangles / 281,097 vertices in six refinement passes, below the configured 600,000-triangle cap. **52,712 of 2,131,348 final queries still exceed their limits; maximum error is 49.344623 m.** The largest errors occur near incompatible source/road height constraints. Increasing density alone does not converge there.

The unsmoothed seed04 had 146,503 failing queries of 1,764,028 and maximum error 49.347103 m. Query populations and design functions differ; these counts describe the actual artifacts, not a controlled precision benchmark or a passed gate.

Actual regional mesh topology: positive winding, finite vertices, zero unintended interior open edges; area residual 0.000234425 m² on 41.982605 km². Small road-boundary rounding slivers remain separately reported.

## Preservation, reproducibility and cost

Independent DAE roundtrip of every 532,837 terrain facet differs from its NPZ by at most 5.684×10⁻¹⁴ m. The mesh remains the authority for vegetation sampling.

The full numerical reconstruction and compression were repeated into a hash sink: all eight deterministic terrain outputs match exactly, with no duplicate geometry tree written. The historical repeat wrapper incorrectly expected nine deterministic files and retained `Failed`; `independent_repeat_review02` independently explains the count-only error. Neither that history nor the failing geometric verdict was rewritten.

Observed first build: 516.855 seconds; repeat: 540.029 seconds on separate sessions. These are not controlled performance benchmarks. The next step is ownership-consistent 3D seam reconstruction, followed by targeted refinement; not unrestricted density growth.
