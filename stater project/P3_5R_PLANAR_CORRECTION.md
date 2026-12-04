# P3.5R — Corrected finite Option B scene consumers

2026-11-27. **Finite geometry verified offline; native contact and source-equivalent appearance Unknown.** The user's experimental Option B consent remains bounded to the two flat source terrains.

`tools/p35r_compile.py` reuses the approved four-vertex/two-triangle DAE resources byte-for-byte. Source rounded diagonal terrain basis is already baked into these local vertices. The generated TSStatic therefore receives one mathematical stage yaw encoded as native columns, `R.T` flattened, not another application of the source diagonal basis or stage yaw.

The compiler decodes the actual serialized DAE with the existing strict `p35_planar.decode` checks. The independent verifier calculates all corners from original terrain position, original basis and the native-bounds-supported 3,584 m span. The old 3,570 m interpretation is not reinstated. Output scale stays `[1,1,1]`; collision stays `Visible Mesh Final`; no thickness or collision floor is added.

| Quantity | Akina | Akagi |
|---|---:|---:|
| Nominal finite side span | 3,584 m | 3,584 m |
| Intended plane Z | 0 m | 533.008350025001 m |
| Failed scene maximum corner displacement | 37.988329022 m | 127.547785068 m |
| Independent corrected corner discrepancy | ≤2.04e-12 m | ≤9.10e-13 m |
| World face normal | `[0,0,1]` | `[0,0,1]` |
| Geometry | Four vertices, two triangles | Four vertices, two triangles |

Both surfaces retain dimensions, footprint, altitude, UVs, material identities/textures and source provenance. Physical ground association remains the existing experimental `ASPHALT` mesh-material mapping; TerrainMaterial shader/projection equivalence is not established by this correction.

Fresh artifacts under `D:\NotSoJapanToge_Geodata\p35r\scene02`:

- `planes.json`: exact corrected scene records, original payload SHA-256, four world corners, normals and measured old-versus-corrected discrepancies.
- `planar_probes.json`: ten independently regenerated finite-footprint cases plus separate positive and negative controls.
- `manifest.json`: eight recomputed corner markers, all noncolliding. Prior-to-corrected marker changes are only floating-point roundoff, maximum about 2.04e-12 m; the intended corners were already correct, while actual submitted plane orientation was not.
- Scene overlay and exhaustive old/corrected transform ledger. Original plane DAE/material payloads are not re-emitted or changed.

The previous four native probe failures remain frozen in P35I evidence. Corrected mathematical footprint is an explanation and a new testable expectation, **not** proof of native collision/contact. Future integrated precheck must use independently source-derived columns/corners, requalified short-ray isolation, genuine hit/no-hit controls and the existing STOP boundary. A future unexplained contact failure must investigate the open two-triangle surface; it does not authorize a slab or hidden floor.

Source-wide requalification finds the two planes do not intersect source surfaces or the generated road/landscape after exact refinement of the large sky bounds. See `P3_5R_CLEARANCE_REQUALIFICATION.md`. Native wheel contact and terrain-query API equivalence remain separate gates.
