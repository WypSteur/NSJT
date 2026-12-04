# P3.3 junctions and protected-source clearance

**Verified by tests:** `tools/p33_clearance.py` extends the accepted P3.0 geometric checker to the current rigid XYZ + yaw placement policy. It does not edit or reconvert original assets. Native contact and terrain-yaw compatibility remain separate requirements.

## Source evidence and protection scope

The reusable source-local index verifies the Akina and Akagi archive SHA-256 values against the retained P1 geometry catalog before reuse. It accounts for 2,448 original scene records, 2,362 TSStatic objects, 69,337 forest placements and two TerrainBlocks. There are 71,689 retained protected instances with no missing broad-phase bounds.

The eight approved noncolliding distant-background shells are excluded under the existing artistic policy. Four additional TSStatic instances were already hidden in their original scenes and explicitly have `collisionType: "None"`: the satellite view and thunderbolt shape in each source stage. Every exclusion has an exact source-qualified record in `reports/p33_clearance01/source_index_summary.local.json`. Hidden objects with colliding or omitted collision settings are not excluded.

All source-clearance outcomes are **conditional static mathematics**, not native stage-placement acceptance. Source `TSStatic` fields omitted from the source are evaluated with the retained analysis convention of position [0,0,0], identity rotation and unit scale where omitted. Their omission/provenance remains in the index; no generated source field is silently authored by this checker. Class-specific native defaults and their applicability to a rotated complete world must satisfy the separate engine-transform report. Neither this clearance result nor the accepted old zero-yaw crossing proves native yaw or omitted-default semantics.

World placement uses precisely the `p32_placement` version-2 anchor convention, yaw, and XYZ translation; scale remains one. Every instance matrix is composed as stage rigid matrix × original scene matrix. Forest placement/type identities are distinct even when meshes are shared. All authored shape details are checked conservatively; this is not an assertion that every LOD participates in native collision.

## Full-width geometry method

A broad phase nominates protected instances by transformed 3D AABBs against every sampled road span. It includes all supplied crown/cross-section breakpoints, deck depth, vehicle clearance and lateral margin. Exact shape triangles are parsed lazily only for nominated shapes and cached by original archive identity plus member path. Neither nominal stage centers nor centerline-only tests establish clearance.

The narrow phase reuses P3.0 triangle/tetrahedron separating-axis tests against each full-width cross-section strip. A source triangle lying wholly within the swept volume is detected. Touching, including coplanar contact, is retained. AABB overlap alone is never reported as proven collision. Unsupported exact geometry becomes **Unknown**, and missing broad-phase bounds prohibit a clean result.

Default design screening values are 0.4 m deck depth, 2.5 m vertical vehicle clearance and 0.5 m lateral clearance. They are explicit engineering screening parameters, not measured stock-car dimensions or road standards. Lateral margin ramps from zero at the measured source section to the declared interior value over 40 m. The actual deck is never narrowed to obtain clearance.

## Junction handling

Only an explicitly nominated source consumer can receive an endpoint exception, and only where its actual triangle contact lies on the exact supplied source boundary polyline in the first/last road span. There is no endpoint-radius exemption, no complete-road-mesh exemption, and no blanket original-road exclusion. A wall even 2 cm beyond the junction remains a blocking intersection. The complete crowned boundary is retained by the strip lattice.

Raw intersections and clipped junction contact polygons are preserved. Original marking lips remain intersections until their measured extents are separately qualified against a documented source-specific policy. The old P3.1S traversal is not acceptance of a differently aligned seam.

## Terrain and stage overlap limits

Source terrain is represented in static geometry by the retained flat source sample grid and its original object transform, followed by the whole-stage rigid transform. Its physical role is not discarded. Intersections are checked and reported. This conditional plane cannot establish native TerrainBlock yaw, rendering, height queries or material alignment; the separate engine compatibility gate remains **Unknown**.

`stage_overlap(placements)` examines all retained instance bounds for both complete stages, including forest and terrain. No pair nominations proves conservative AABB separation in this mathematical representation. Enormous retained skybox nominations are refined against every actual skybox triangle AABB; they are discharged only when no triangle bound meets the other source instance. Remaining nominated pairs are **Unknown** until refined; overlapping boxes alone are not actual collision evidence. On the accepted old temporary placement, all 26,662 raw nominations came from the enclosing Akina skybox and were discharged by this exact geometric refinement. This is a checker regression, not acceptance of a new P3.3 placement.

Generated road-terrain/support assets require their own actual triangle or closed-volume checks in addition to road clearance. `evaluate_surfaces` checks actual generated triangles, including the normal-extruded deck underside and any resulting small lateral offset; the vertically extruded vehicle envelope alone is not proof of those exact deck boundaries. Water crossings and unseen source behavior are not inferred from missing collision triangles.

## Implementation verification

Eleven tests in `tests/test_p33_clearance.py` passed at initial implementation. They exercise actual complete-source coverage, rigid anchored XYZ/yaw consistency, full-width crowned broad-phase coverage, off-center overhead obstruction, missing-evidence rejection, exact-edge-only seam handling and immutable evidence output. The inherited P3.0 checker has independent detailed SAT/contact regression tests.

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B -m unittest discover -s tests -p test_p33_clearance.py -v
```

An actual near-Akina-source-port query parsed eight nominated shapes successfully; its evidence is `reports/p33_clearance01/source_port_query.local.json`. It is a cache/geometry inspection, **not** clearance acceptance of any P3.3 route.

## Candidate acceptance status

The selected corrected resource is `D:\NotSoJapanToge_Geodata\p33\engineering03\haruna_akagi_3_7500_3301`. Its actual source-protection evidence is in `reports/p33_clearance04/haruna_akagi_3_7500_3301`, bound to candidate SHA-256 `b65191d1196b2cdcf2418ead46e4a4b2aa6d438d04f38226564420a63a10d93f` and geometry NPZ SHA-256 `eb967921872381d12de7649b41ee7f84d1e960ad1851454863737b03305eebed`.

| Check | Verified static result |
| --- | --- |
| Complete source coverage | 2,448 records / 69,337 forest placements indexed, zero missing bounds |
| Full-width/vehicle envelope | Four raw contacts, all explicitly qualified below; no other intersections |
| Exact generated closed-deck surfaces | Three source consumers touched only along exact nominated boundary polylines |
| Other source scenery and forest | No refined road intersections; no forest instances nominated by the final road footprint |
| Both flat source terrains | Retained in complete-source screening; no road contact nominated at this placement |
| Stage-to-stage retained instances | Zero unresolved AABB pairs after actual skybox-triangle-bound refinement |
| Unsupported geometry | Zero for all nominated shapes |
| Native road/terrain contact | Unknown; no game launch |

The four raw envelope contacts remain frozen. Only the following measurements satisfy an explicit engineering test policy: Akina original marking record 792 rises 9.70–10.66 mm above the source section with at most 0.927 mm longitudinal intrusion; Akina roadside collision record 871 touches the exact two section endpoints; Akagi marking record 1203 rises 9.98–10.24 mm with absolute station at most 0.259 mm; Akagi ground record 895 has a maximum 0.126 mm distance from the section polyline. Only the first/last road spans can qualify. Named marking height limits are 20 mm, the named ground-edge limit 0.2 mm and the longitudinal limit 5 mm. An unlisted object, interior-span contact or larger intrusion remains blocking. These are static screening allowances for unchanged source details, not numerical physical-equivalence claims.

Actual generated deck/source-road contact distances are at most 3.5e-13 m in the double-precision comparison. This is numerical agreement of generated and source coordinate data, not survey precision or a native float32 tire-contact measurement. No blanket source-road exclusion is used.

Earlier 5 km route-1 and route-2 candidates genuinely intersect the retained Akina `mountain_04` scenery and remain rejected. Route-3 avoids that obstacle. Clearance-only results never override a separate road-grade or curvature failure. `engineering01`, `engineering02`, and earlier clearance reports remain historical and unchanged; the final corrected lattice is `engineering03`.

Generated terrain is assessed separately once its actual triangle artifact is available. No BeamNG launch, staging, source modification or runtime contact claim occurred in this workstream.


## Numerical localization correction, preserving history

Inspection of an actual Akina road triangle found an inherited P3.0 clipping-localization defect: plane membership used a negative tolerance, but intersection interpolation targeted the zero plane without bounding the interpolation parameter. On a nearly coincident crown strip, the resulting point lay 0.2759 m beyond the entire source triangle. Such a point cannot be genuine source geometry.

The P3.3 clipper bounds every intersection interpolation parameter to [0,1], keeping all localized points in the convex input triangle. Source triangle lists, separating-axis intersection nomination and tolerances are unchanged. A strict actual-source triangle/tetrahedron regression verifies the correction. The original P3.0 module and all frozen earlier reports remain unchanged. Fresh `p33_clearance03` and `p33_clearance04` reports distinguish corrected localization from historical results.

The updated eleven tests also cover rejection of interior-span and unlisted-source contact exceptions. Their actual final output is `reports/p33_clearance04/test_results.txt`.


## Provisional landscape01 rejection

The first actual generated side-terrain mesh was also checked, without exemptions. Four triangle pairs intersect two retained Akina mountain meshes: three pairs against `mountain_04` near chainage 309–319 m at right-side offsets 17.3–33.0 m, and one against `mountain_soko` near the source junction at approximately 19.38 m right-side offset. There are zero forest nominations or unsupported nominated shapes. These are real generated/source surface contacts, not the corrected clipping-localization artifact. `reports/p33_clearance04/terrain_landscape01.local.json` and `terrain_landscape01_contacts.local.json` retain both raw pairs and independently localized line contacts. This terrain version remains blocked; the road-only clearance result does not waive landscape intersections.


## Final landscape03 source-protection check

The measured landscape revision `D:\NotSoJapanToge_Geodata\p33\landscape03` retains every generated side-terrain face and adapts only its generated footprint. The final mesh contains 37,520 vertices and 60,016 triangles. It uses the actual source-only road-edge geometry at all 3,752 road frames, with zero inner lateral offset; source/terrain geometry is not changed. Explicit generated right-side footprint tapers avoid the two measured source-mountain intersections from landscape01.

The actual final triangle/source check produces 11 raw triangle pairs against precisely three original consumers: Akina road 732, Akina roadside 871 and Akagi road 1143. Independent contact localization places every contact exactly on its nominated original-road boundary polyline (reported maximum distance 0.0 m). **Only exact boundary contact** is accepted for this terrain report; the 20 mm marking-lip allowance used for the vehicle envelope is not used here. There are no other terrain/source-scenery, forest or source-terrain intersections and zero unsupported nominated shapes. The source-protection result is therefore Verified within conditional static mathematics.

Raw contacts remain in `reports/p33_clearance04/terrain_landscape03.local.json`; the separate strict qualification is `terrain_landscape03_qualified.local.json`. Geometry SHA-256: `445f68880215d11937b1c5bc055c2df901214318075f0636e2bf6f638542dcf6`.

This verifies source-object protection and exact road-boundary contact, not complete landscape blending everywhere around the original stage, terrain geological plausibility, native terrain yaw or native road-contact behavior. Those distinct readiness gates remain visible in the combined verification report.
