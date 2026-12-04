# P3.3 independent QA — initial evidence

Status: Verified by tests within the explicitly bounded scopes below. Complete new corridor acceptance remains pending actual 3D geometry, terrain and source-clearance evidence. No BeamNG session, staging, downloads or source writes were performed.

- `baseline_integrity.json`: all thirteen relocated original archives match retained SHA-256/size references; accepted P3.1S ZIP and canonical registry match retained SHA-256 references (15 checks).
- `p32_regression.txt`: 64 existing P3.2 tests passed in the approved isolated GIS environment.
- `initial_qa.json`: actual four source-port boundary polylines, source identities and grade conventions independently extracted from the retained P3.0 catalog.
- `hidden_source_records.json`: four source-hidden TSStatic objects are all explicitly collisionType None. Source-specific exclusion is supported; future hidden colliding shapes must remain protected.
- `xy_screen.json`: three real geographic route references × 5 / 7.5 / 10 km targets, seed0. Each exact optimized control array repeated identically. Independent 200,001-point analytic-derivative sampling found no greater curvature than the reported continuous-piece critical-point maximum; numerical differences are at most 2.43e-11 per metre. Headings agree within 1.5e-8 rad. This does not prove full-width source clearance, vertical feasibility, native collision or driving.

Potential acceptance pitfalls sent to engineering

1. Akina lower-port edge midpoint Z668.01685 is not its measured crowned surface-center Z668.01690. Exact source boundary vertices must survive independently of the chosen centerline reference. Akagi lower port likewise has multiple nonplanar breakpoints.
2. The arrival direction is negative source outward tangent. Longitudinal grade uses horizontal chainage, therefore `t.z / hypot(t.x,t.y)`, not `t.z` of a normalized 3D tangent.
3. Internal generated C2 continuity is independently testable. Matching one measured source grade does not establish the original source road second derivative.
4. A valid Shapely buffer alone does not certify lack of road self-overlap. Check nonadjacent full-width sections or offset boundaries explicitly.
5. Generated road inner-edge radius differs from centerline radius. Actual width changes at source junctions must remain visible in the test.
6. Full-width clearance must include crowned surface peaks, actual deck thickness, forests and source objects, with source-marking lip contacts narrowly qualified by identity and measured extent.
7. TerrainBlock rotation/render/collision compatibility remains a separate mandatory native contract, regardless of successful rigid-transform mathematics.

No complete-candidate or runtime verdict is issued by this initial review.
