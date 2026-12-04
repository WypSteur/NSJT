# P3.5 — Finite planar geometry verification

2026-11-26. **Verified offline finite geometry, not native terrain/material/contact equivalence.** Actual artifacts: `D:\NotSoJapanToge_Geodata\p35\planar01`. Both original .ter payloads and their accepted canonical resources remain unchanged. Original geometry and the selected7.5km road are untouched.

`tools/p35_planar.py` verifies the actual serialized DAE plus proposed scene metadata against the exact authored source surface under the selected rigid P3.3 placement. It parses positions, normals, UV arrays, triangle indices, material slots, ID references and positive detail hierarchy with a proper XML parser. It rejects duplicate identities, unresolved references, changed topology, UVs, normal indexing, source basis, finite corners, scale or collision configuration.

| Offline measurement | Akina | Akagi |
|---|---:|---:|
| Source/native-resolved grid-domain span(m) |3584 |3584 |
| Finite surface area(m²) |12,845,052.172173582 |12,845,052.172173588 |
| Maximum serialized world-corner difference(m) |2.033691978340166e−12 |9.094947017729282e−13 |
| Plane residual(m) |0 |0 |
| Simulated float32 world-corner difference(m) |0.000504259988063614 |0.00032410199880328984 |
| SurfaceZ(m) |0 |533.008350025001 |
| Normal |`[0,0,1]` |`[0,0,1]` |
| Vertices / triangles / finite boundary edges |4 /2 /4 |4 /2 /4 |

Float32 values simulate quantizing local vertices, scene basis and origin to32bit before multiplication; they are **not measured BeamNG errors** and do not capture every importer/physics precision effect. Serializing local positions rather than large world-space vertices retains the authored basis. Native renderer/collision tolerances must be assessed separately.

The finite world-space corners, in perimeter order, are retained at full precision in `geometry_equivalence.json`:

| Stage | Corner | X(m) | Y(m) | Z(m) |
|---|---:|---:|---:|---:|
| Akina |0 |−10180.646782888256 |3253.9373130765844 |0 |
| Akina |1 |−6596.672375373144 |3240.5064101450675 |0 |
| Akina |2 |−6583.241473247482 |6824.480602621689 |0 |
| Akina |3 |−10167.215880762593 |6837.911505553206 |0 |
| Akagi |0 |−2649.743032055994 |5893.4594521488925 |533.008350025001 |
| Akagi |1 |933.9728311327117 |5848.3644989225195 |533.008350025001 |
| Akagi |2 |979.0677816533876 |9432.080147088247 |533.008350025001 |
| Akagi |3 |−2604.648081535318 |9477.17510031462 |533.008350025001 |

Matching all four corners and exact two-triangle convex topology establishes the complete finite surface, its perimeter and area. This is stronger than an infinite plane-equation match. No additional thickness, extensions, sloping skirts or terrain relief are introduced. The authored diagonal deviations remain in those corners rather than being normalized away. The two positive-winding triangles provide a proposed visible-mesh collision surface; actual contact and edge behavior remain unverified.

## Actual-source regressions

Command:

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B -m unittest discover -s tests -p test_p35_planar.py -v
```

Result: **9tests Passed,0skips**, 3.162s after the independent QA correction below. Tests load actual original ZIPs, accepted canonical resources, frozen P3.4 observations and selected P3.3 placements; no fabricated proxy is substituted for the source regression. The first run found an incorrect test call to nonexistent `CanonicalRegistry.from_dict`; the test now uses the actual supported `load` method. Source/build behavior was not weakened.

Coverage includes byte-identical repeat composition against the retained candidate, registry append-only continuity and texture closure, canonical material/slot binding, exact authored basis/corners/normals/topology, native256-versus255 discrimination, and existing-output refusal. Negative tests alter serialized corners, normals, UVs, material slots, references and indices; change scene scale/collision/yaw/altitude; normalize away the authored basis; supply missing/duplicate/contradictory native extent rows; or introduce nonflat, multilayer, tilted, scaled or nonfinite source inputs. Each rejects. Tests compose in memory and do not remove files or rematerialize a large library.

Independent QA demonstrated that pointing `instance_material.target` to an existing Geometry ID bypassed the initial generic reference-existence check. The corrected verifier follows the actual scene Geometry instance → bind_material symbol → Material identity/name → Effect identity, enforcing resource types and unique expected definitions. Five new negative cases target existing wrong-type IDs across those links. All reject; correct planar01 geometry/resource payloads, manifests and registry remain byte-identical. The initial adversarial failure is retained separately under `D:\NotSoJapanToge_Geodata\p35\qa_planar01`; a separate independent rerun must close the finding before final approval recommendation.

## Evidence and acceptance boundaries

| Contract | Status |
|---|---|
| Exact finite mathematical source surface under selected XYZ/yaw |Verified by actual serialized-DAE comparison |
| Complete two-triangle footprint and source altitude/basis |Verified offline |
| Registry/resource identities and typed dependency closure |Verified offline;1,975 inherited resources unchanged,+4 proposed |
| Original/source canonical terrain binaries |Retained byte-for-byte; original Akagi canonical identity rewrite remains accepted historical provenance |
| Source-object spatial relationships, expanded14m edge role |Separate source-wide P3.5 role audit; prior3570m clearance cannot be inherited |
| Native positive-detail DAE import/orientation/rendering |Unknown for this new alternative |
| Terrain shader/projection/tiling equivalence |Unknown; PBR mesh mapping explicitly proposed |
| Exact ground material, sidedness, collision/contact/friction |Unknown; ASPHALT declaration is not a tire-force measurement |
| TerrainBlock API/query equivalence |Not supplied by a static mesh; essential actual consumers would block adoption |
| Active representation adoption |Requires explicit user approval |

Independent QA is coordinated separately from the implementation. These results do not authorize staging, launching or replacing the two active terrains in an accepted release. Neither omission of the planes nor a zero-yaw stage layout is implicitly accepted.
