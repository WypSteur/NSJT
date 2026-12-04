> **Current policy clarification — 2026-11-20:** The user now permits rigid XYZ translation plus yaw. Original source-local geometry, relative elevations, grades and banking remain immutable. Literal GSI altitudes are reference data, not a mandatory stage/world height. The fixed-absolute-Z/~977m release blocker below is superseded; the v1 results remain historical. Current implementation/reassessment: [P3_2_GAMEPLAY_SCALE_RELIEF.md](P3_2_GAMEPLAY_SCALE_RELIEF.md). Old JSON evidence, APIs and tests are retained under their v1 contract.

# P3.2 geographic compression — rejected candidates retained

**Implemented:** `p32_routes.compress_generated` contracts generated territory in XY and preserves the original route's sample order. Stage source geometry is not scaled. Design heights retain the immutable two source endpoint Z values and the DEM relief residual relative to its endpoint trend. These heights are **generated design data**, not unchanged real-world elevations.

Twelve candidates are retained: each of the three routes at 5 km, 7.5 km, 10 km and its sampled geographic length. `tools/p32_layout.py` supplies companion unapplied yaw/XY-only stage layout proposals. Akina's geographic placement is held, Akagi's existing proposed yaw is retained, the compressed line is translated to the measured Akina port, and Akagi XY is solved to place its measured port at the other end. This preserves relative compass orientation and all source Z; no accepted stage is relocated. Destination planar residuals are below 10⁻⁸ m mathematically, which proves neither a three-dimensional seam nor safe source-stage clearance.

| Route | 5 km maximum sampled grade | 7.5 km | 10 km | Uncompressed sampled design |
|---|---:|---:|---:|---:|
| 1 | 301.9% | 201.3% | 151.0% | 50.3% |
| 2 | 403.4% | 268.9% | 201.7% | 53.3% |
| 3 | 242.2% | 161.5% | 121.1% | 37.5% |

**Verified rejection:** all twelve fail both grade and horizontal-curvature screening. These are failures of this direct proportional compression/height-design method; they do not prove that every longer optimized road or redesigned generated landscape is impossible.

The source endpoint drop is 668.00835 m. At the declared 8% grade limit, endpoint difference alone requires at least 8,350.1 m horizontal length, ignoring all other constraints. Retaining route 1's current generated ascent/descent variation requires at least ~24.085 km by total vertical variation alone. These are necessary lower bounds, never feasibility guarantees. Simple shortening cannot repair the ~977 m source/DEM mismatch near Akagi.

Landscape sample order is preserved, but compressed geography no longer occupies unchanged real-world ground; any rebuilt terrain would need explicitly generated coordinates/heights and licensed provenance. No such rejected complete landscape is emitted. No tunnels, viaducts or earthworks are fabricated to conceal failure.

Outputs: `reports/p32_routes01/final02/compression_candidates.json` and `reports/p32_routes01/layout_proposals01.json`. Full-width clearance, vertical curve design, original banking/seams, rotated terrain semantics and named landmark confirmation remain unresolved. The accepted P3.1S technical placement/connector stays the usable fallback.

Next engineering direction: optimize generated-only transition zones with fixed original endpoints, retaining useful rural/forest sequence while allowing road detours and relief redesign. Compare longer and compressed alternatives under explicit constraints before requesting any artistic layout choice. Never translate either stage in Z as an automatic repair.
