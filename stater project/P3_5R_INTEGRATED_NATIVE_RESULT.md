# P3.5R — Corrected integrated world: native precheck stop

2026-11-27. **Stopped / traversal not accepted. Both approved starts are consumed. No retry is authorized.**

## Actual outcome

The corrected complete world loaded in the isolated `D:\NotSoJapanToge_Runtime\rural_recovered01\current` profile on BeamNG 0.40.6 / D3D12. The user reported `P35RI_STOP`. The native session exited normally with code 0; the wrapper retained its exit and diagnostics. This was a mandatory precheck refusal, not a recorded engine crash.

The precheck stopped at frame 0 before accepting vehicle identity, movement or camera captures. Missing traversal, final vehicle, camera and finish records in the collector are consequences of that stop. They are not evidence of additional driving or visual defects. No crossing, wheel-contact, landscape or finite-plane visual acceptance is claimed.

## Bounded native evidence

| Check | Observed result | Limit |
| --- | --- | --- |
| Loaded mission | `/levels/not_so_japan_toge/main.level.json` | One integrated mission; no traversal claim |
| Scene consumers | 2,410 observations; no required class, resource, position, scale, collision-field or source-basis mismatch reported | Registration and sampled native fields do not prove visible appearance or numerical collision equivalence |
| Material definitions | 134 observations; no expected mapTo/groundType mismatch reported | Not a new per-draw visual acceptance |
| Forest ownership | One manager; native count 69,337; 35 type definitions | Not visual enumeration of every placement |
| Effective Forest witnesses | Six unique source-qualified items; position, scale, type and native basis checks passed | Six effective bases sample the previously measured source dialect |
| TerrainBlocks | Zero, as required by approved experimental Option B | Mesh-plane physical equivalence remains open |
| Short static-physics rays | Ten matched; two Akina misses unexpectedly returned hits | Distance-only results have no consumer attribution |
| Exit / collection | Native exit 0; diagnostic collection Complete, verdict Failed | The collector correctly retained the refusal |
| Integrity | Source/accepted inputs, frozen evidence, pinned code, staged ZIP/helper/contract and 67 watched protected files verified | Applies to the recorded watched scope |

The source-basis comparisons that previously failed near Akina Parking no longer report a mismatch. This is useful native evidence for the corrected transform pipeline. It does not establish that the remaining flat-plane collision question is resolved.

## Exact triggering measurements

All rays point vertically downward, with a 10 m range. A returned distance of 10 means no nearer hit under the current protocol.

| Probe | Expected | Native distance (m) | Result |
| --- | --- | ---: | --- |
| akina_inside | Hit at z=0 | 5 | Matched |
| akina_edge_inside | Hit at z=0 | 5 | Matched |
| akina_outside | Miss | 5 | **Mismatch: inferred hit z=0** |
| akina_rotated_only | Hit at z=0 | 5 | Matched |
| akina_unrotated_only | Miss | 5 | **Mismatch: inferred hit z=0** |
| akagi_inside | Hit at plane height | 5 | Matched |
| akagi_edge_inside | Hit at plane height | 5 | Matched |
| akagi_outside | Miss | 10 | Matched |
| akagi_rotated_only | Hit at plane height | 5 | Matched |
| akagi_unrotated_only | Miss | 10 | Matched |
| independent_positive_control | Hit | 5 | Matched |
| independent_negative_control | Miss | 10 | Matched |

The two unexpected rays cross z=0 and lie within the native Akina plane's world AABB, but outside its intended rotated finite polygon. An AABB alone is not its collision footprint. Neither the package nor the native scene observations contain a GroundPlane or TerrainBlock.

Independent actual-DAE/native-transform review subsequently measured the two probes **1.999944 m** and **2.641279 m** outside the finite Akina polygon. Native plane corners agree with the intended geometry within 0.315 mm (Akina) and 0.137 mm (Akagi). A universal inverse-yaw or omitted-yaw model matches only eight of twelve distances; both-plane AABB collision matches ten. Finite geometry plus a hypothetical infinite z=0 return matches twelve, but the old controls cannot distinguish that hypothesis from an Akina-specific collision issue. These fits do not establish an engine implementation.

Independent findings and exact input manifest: `D:\NotSoJapanToge_Geodata\p35r\integrated_stop_geometry01\FINDINGS.md` and `review_manifest.json` (SHA-256 `15253e93dc6c22a80e49c55ae8bce4c3c4579f3a0bb26b0cd752aa6ce7c4a000`). All 22 frozen session files were independently rehashed unchanged. Follow-up preparation is dated November 28; the native session above remains the November 27 record.

**Unknown:** whether these returns originate from the Akina mesh's effective physics footprint, another engine collision representation or a zero-altitude ray/ground behavior. The existing independent negative control remains above z=0; it does not discriminate those possibilities. The prior static polygon-isolation QA did not establish native physics-ray behavior, and must not be promoted to that claim.

## Supported next investigation

Installed `lua/ge/extensions/editor/rayCastTest.lua` distinguishes “Gameengine Raycast” (`Engine.castRay`) and “Physics Raycast” (`castRayStatic`). Installed `lua/ge/ge_utils.lua` implements the read-only `castRay(origin, target, includeTerrain, renderGeometry)` wrapper: nil on no hit, otherwise a result with point and normal. Installed `lua/ge/extensions/mcp/tools/scene.lua` retains available scalar result fields without assuming a particular object-identity field. Reading these files did not open the editor or run engine code.

The smallest discriminating future native observation should reuse the **unchanged integrated ZIP**, in a separately approved fresh isolated scope, and compare the existing physics rays with gameengine collision/render-geometry rays. Add negative controls that actually cross z=0 outside both plane AABBs, plus corresponding controls around Akagi's elevated plane. Record only fields supported by the installed return values; do not invent hit-object APIs or treat a render-ray result as tire contact.

Do not relax the failed gate, mutate the consumed helper, remove vegetation, change source geometry, tessellate/rescale planes speculatively, or repeat the same test. If native observations cannot distinguish the responsible collision consumer, retain Unknown and prepare a separately justified minimal representation experiment. No new launch is authorized by this report.

## Frozen evidence and reproducibility

- Package: `D:\NotSoJapanToge_Geodata\p35r\integrated01\not_so_japan_toge.zip`, SHA-256 `73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d`.
- Consumed session: `D:\NotSoJapanToge_RuntimeEvidence\p35ri_runtime01\session_integrated01`.
- Native log SHA-256: `37f96bd281666a5e62bfb325ce248e902d22ecd70923a82fc1e202dbe335062a`.
- New read-only review: `D:\NotSoJapanToge_RuntimeEvidence\p35ri_runtime01\review_stop01`; preserves fingerprints of all 22 session files and the three staged inputs, probe comparisons and full collector failures.
- Review implementation: `reports/p35ri_stop_review01/review.py`. It refuses to overwrite the recorded review; the original runtime wrapper/helper/package and consumed session remain unchanged.

No converter or generated geometry was changed in response to this stop. No additional automated test count or native success is claimed. The accepted P3.1S driving reference remains preserved.
