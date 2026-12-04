# P4.0 terrain backend, detail and performance

2026-12-01 — Offline resource measurements only.

Chunked static meshes are the implemented backend. They reuse the project's accepted DAE/TSStatic path and preserve the current zero-active-TerrainBlock ownership. Newly generated axis-aligned TerrainBlocks remain a possible future alternative; the old source-yaw result does not prohibit them. They would, however, introduce terrain height/material/query contracts requiring new native evidence. No TerrainBlock or graphics API change occurred here.

The mesh uses a **single active conforming mixed-resolution surface**, not dynamic overlapping LODs. Logical chunks are 512 m, invariant boundary lattice 16 m, interiors 16/32/64 m. Material splitting creates more actual TSStatic consumers than logical chunks. Near/intermediate chunk collision is `Visible Mesh Final`; distant chunks are render-only `None`. Road/source/foundation footprints are excluded. Existing road and source collision are not replaced with this terrain.

| Measured output | Count |
|---|---:|
| Regional terrain unique vertices / triangles | 44,781 / 75,824 |
| Logical terrain chunks | 129 |
| Emitted terrain + foundation-finish vertices / triangles | 102,709 / 135,840 |
| Additional road-visual vertices / triangles | 39,820 / 53,972 |
| Combined emitted generated vertices / triangles | 142,529 / 189,812 |
| New collision triangles | 59,149 |
| New TSStatic instances | 499 |
| New independent material definitions | 7 |
| New Forest types / placements | 6 / 4,579 |
| Texture payload bytes added | 0 |
| New canonical resources | 512 |
| Actual uncompressed overlay payload | 35,670,310 bytes (34.02 MiB) |

Vertex counts for emitted resources include deliberate repetition at material/chunk boundaries. The 60,016 frozen foundation triangles remain in inherited collision; its new finish is render-only. No complete ZIP was generated, so compressed package size and native RAM/VRAM impact are Unknown. The baseline 584,032,285-byte ZIP is reused rather than materializing its library again.

Independent review finds no unintended interior open edges and near-zero clipping-area residual. **Interpolation-error bounding, dynamic distance LOD/culling and skyline simplification are not yet completed.** These must be distinguished from the already passed mesh-edge checks.

Seven road positions ×24 azimuths yield 168 conservative XY coverage rays, sampled every 50 m to 4 km. **124 encounter an uncovered selected footprint**, earliest 500 m. This is a risk screen without terrain occlusion or complete original planar-surface accounting; it is not a count of visible native holes. The initial 1,800 m buffer is insufficient to claim horizon acceptance. Future coverage must follow actual sight lines and local relief, not merely increase a uniform radius.

Prior P3.5R2 observations remain 30.784 s loading, 3.937 GiB maximum sampled working set and 6.044 GiB private bytes in one session. They are not a benchmark or P4 forecast. FPS, VRAM and frame times remain Unknown; D3D12MA shutdown allocation counts do not prove a leak. No performance settings, source LODs or original vegetation were changed.
