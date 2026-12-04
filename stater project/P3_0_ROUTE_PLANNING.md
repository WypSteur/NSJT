# P3.0 route planning and engineering profile

Status: implemented offline search and generated road frames. Native traversal **Unknown**. No source-stage transform has changed.

## Measured ports and selected engineering pair

The terminal catalog contains both ends of each actual primary road chain. Akina end `[2074.29, 2126.02, 668.01685]` and Akagi start `[6748.6379, 1971.21, 469.9985]` are the pilot pair. They avoid the substantially greater elevation difference to Akagi's lower terminal. Selection uses actual source edge geometry, preserved collision consumers, approach evidence, extensibility and limited elevation change. It does not connect map centers or declare a final artistic route.

The reference point is the midpoint of the outer edge vertices. It need not lie exactly on a crowned surface; every seam uses the complete measured polyline. Akagi's seven-point edge has approximately 4.09 cm departure from a single best-fit section plane. The generator retains this source crown and transitions it over 20 m. A single planar seam would be an avoidable conversion error.

## Declared profile

`technical_two_lane_v1`, seed 3001: width 7 m; longitudinal grade at most 12%; horizontal radius at least 45 m; vertical radius at least 250 m; transverse crossfall at most 12%; bank change at most 0.002 radians/m; 2 m sampling; deck thickness 0.35 m; vehicle clearance envelope 4.5 m above the road. Lateral clearance grows from zero at the exact source seam to 0.5 m over the 80 m approach transition, symmetrically at both ends.

These are chosen technical screening values. They are neither a Japanese road standard nor a measured safe-driving threshold. The first native traversal must be cautious. Bridges and generated earthworks are permitted in this profile; cutting protected source geometry, removing barriers and excavating tunnels through source scenery are not.

## Deterministic search

Quintic segments match measured endpoint directions and longitudinal trends, with zero endpoint acceleration and shared waypoint derivatives. Dense analytical derivative samples establish alignment grade, horizontal curvature and vertical curvature; arc-length samples generate the actual triangle deck. At each source edge, the full transverse residual and original incident-triangle longitudinal slopes are carried into a bounded generated transition. Source geometry is never flattened or re-exported.

The search evaluates 21 initial alternatives: direct and symmetric midpoint detours of 500, 1,200 and 2,400 m, each at tension 0.4, 0.7 and 1.0. Explicit waypoints are also accepted by the API. Fifteen initial alternatives pass the alignment/full-width screening in `reports/p30_planning02/alternatives.json`; this is not obstacle or native acceptance. The technical ranking records length, grade and curvature penalties. Hard violations cannot be traded away for a better score.

The direct tension-0.4 route measures 4,856.140 m but intersects Akina's original `sm_akina_dry_mountain_04` scenery around the first several hundred meters. It is rejected. The northward 500 m alternative measures 4,871.023 m and avoids that intersection. Its actual full-width clearance, retained junction contact details and generated foundation checks are recorded separately in `reports/p30_clearance03/`.

The plain generated-landform backend would create very wide slopes from these 470–668 m elevations to a zero-meter design datum. An intentional temporary viaduct provides a materially narrower engineering alternative. Its source-ground foundations are generated-only adjustments; it does not move mountains or alter source road elevation. Bridge structure certification, realistic geological terrain and visual completion remain unverified.

## Feasibility gates

Centerline metrics are only the first gate. Every generated lateral strip is checked for longitudinal grade and transverse crossfall. Actual deck triangles must have positive top winding, no degeneracy and a closed oriented collision shell. Both source boundary chains must survive exactly. Incident surface normals, width, banking and serialization roundoff sensitivity are reported.

Source obstruction checks include the full road/vehicle envelope and authored scenery details, with forest instances retained separately from mesh sharing. Generated support triangles and closed pier volumes need independent checks. Source marking lips are retained as explicit measured contact conditions, not erased or disguised as zero overlap. The package gate requires exact candidate, profile and generated-file fingerprints so stale clearance cannot approve a changed foundation or deck.

A qualified static route remains a **Proposed native candidate**. Collision loading, wheel support through both seams, braking and uninterrupted crossing inside one mission require actual BeamNG testing.

## Reproduction

```powershell
python tools/p30_ports.py --output reports/<fresh_ports_directory>/catalog.json
python tools/p30_pipeline.py --output reports/<fresh_route_directory>
python -m unittest discover -s tests -p 'test_p30*.py' -v
```

Fresh output directories preserve existing evidence. The accepted measured catalog is reused by the route tool. Diagnostic plan/elevation/grade/curvature preview: `reports/p30_planning02/route_diagnostics.png`. No runtime file is staged by these commands.
