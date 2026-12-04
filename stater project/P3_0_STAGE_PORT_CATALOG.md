# P3.0 Stage Port Catalog — 2026-11-18

Status: **Observed source geometry / Verified by automated static tests. Native junction traversal Unknown.**

`tools/p30_ports.py` produces `reports/p30_ports01/catalog.json` (`nsjt-road-ports/1`). This is a bounded reuse of the retained P1 geometry catalog and source endpoint neighborhoods, not a new whole-stage audit. The original ZIPs are opened read-only and their SHA-256 values must equal the retained P1 fingerprints both before and after the operation.

## Actual terminal geometry

AI-associated P1 positions nominate the search neighborhood only. The tool reparses the four original collision-bearing road shapes and composes their COLLADA instance and original scene transforms. It finds the actual triangle boundary edge touched by the retained outward boundary probe, then traverses its connected transverse boundary chain. Branching, closed chains and a probe that does not touch an actual boundary are rejected. No world AABB extremum is treated as a road end.

| Port | World reference XYZ, metres | Edge chord width m | Outward grade % | Edge crossfall degrees | Maximum boundary plane residual m |
|---|---|---:|---:|---:|---:|
| Akina start | 36.709925, 30.925430, 1130.000000 | 5.599455 | 0.000000 | 0.000000 | 0 |
| Akina end | 2074.290000, 2126.020000, 668.016850 | 5.678478 | -0.052670 | 0.249224 | 0.000050 |
| Akagi start | 6748.637900, 1971.210000, 469.998500 | 8.421771 | 9.592967 | -0.646327 | 0.040884 |
| Akagi end | 4760.8330205, 0.0815585, 0.0085000 | 6.751551 | -3.811881 | -0.144267 | 0.000366 |

The reference XYZ is the midpoint of the two outer boundary vertices, **not a claim that the center of a crowned road lies on that chord**. Exact source boundary polylines, triangle references, vertex normals derived from triangles, source shape hashes, canonical consumer names and canonical shape paths are in the machine catalog. Three midpoint XY positions are outside the slightly bent boundary chain, so their separately attempted vertical center intersection is explicitly null.

Akina uses the accepted identity transform. Akagi uses only `[4760.9279, 0, 0]`, yaw 0, scale 1. All positions are retained both stage-local and world-space. Original geometry has not been transformed or rewritten on disk.

## Endpoint attachment contracts

All four source consumers explicitly use `collisionType: "Visible Mesh Final"`. They are:

- Akina start: `p24_akina_5ca0d5dd2184fa0f6309`, source exported record 673.
- Akina end: `p24_akina_7addbe3d38b4a39c1114`, source exported record 732.
- Akagi start: `p25_akagi_36dd8ea7ec90896a769f`, source exported record 1084.
- Akagi end: `p25_akagi_0ff40a8a8096f59cedfd`, source exported record 1143.

The surface cross-section has 3, 3, 7 and 5 boundary vertices respectively. The seven-vertex Akagi start is nonplanar by about 4.09 cm. A single planar MeshRoad endpoint section cannot meet a 1 mm geometric seam target there; a generated transition mesh preserving every original edge vertex is required. This is a backend limitation, not rejection of the source terminal. Widths are geometric source edge chords, not calibrated drivable lane widths.

Each port includes inward evidence at 0, 1, 5 and 10 m. Exact per-breakpoint vertical intersections and source face normals support a transition's local grade treatment. One outermost breakpoint at each nonzero offset falls outside the selected source strip because its lateral alignment changes; these are null rather than extrapolated. The original boundary breakpoint itself remains supported. Centerline inward surface samples at 0.05, 1, 5 and 10 m all find the original road surface.

A prospective connection should use the exact polyline at the seam and preserve its crossfall/crown through a generated transition. No source barrier or road adaptation is approved by this catalog.

## Bounded obstacle qualification

The tool uses retained per-primitive source bounds for broad-phase lookup of nearby collision-enabled TSStatic records. It then reparses each selected source shape and performs triangle-versus-oriented-box separation tests, including edge cross axes; a triangle crossing the box is detected even if all triangle vertices lie outside it.

The tested volume extends 0.05–30 m outward, full source width plus 0.5 m at each side, and 0.15–3 m above the local road plane. These are declared **engineering search settings**, not measured vehicle envelopes or universal safety thresholds. Respectively 2, 1, 2 and 4 nearby TSStatic instances were tested. No source triangles intersected these bounded volumes. This supports further route generation; it does not certify a complete drivable connector.

**Unknown:** Forest and terrain interaction, clearance farther along the route, native collision-detail selection, contact through the seam, exact friction and vehicle behavior. The complete route clearance stage must account for forest and terrain independently. Absence of a nearby TSStatic triangle does not erase these unknowns.

## Technical pair recommendation

**Proposed:** Akina end to Akagi start. Their reference points are about 4.677 km apart horizontally, with about 198.018 m elevation decrease. Both are geometric road terminals, and the bounded TSStatic approach checks find no obstruction. Akagi's outward tangent points approximately north with 9.59% grade, so arriving from Akina requires a curved alignment and reversal of its outward tangent into the source road. A straight center-to-center segment is not an acceptable attachment calculation.

Selection remains conditional on route, terrain/forest clearance and source-matching seam verification. Alternative ports remain in the same schema, and no stage placement changes are authorized or made by this catalog.

## Verification

Commands from the project root:

```powershell
python tools/p30_ports.py
python -m unittest discover -s tests -p test_p30_ports.py -v
```

Observed result: **9 tests passed**. Tests cover rigid frame composition, actual original archive-backed boundary detection, all four physical source consumers, preservation of the Akagi cross-section kink, original versus world transforms, rejection of a false boundary probe, triangle-box crossings without contained vertices, and deterministic repeat generation from the originals. Native tire contact is not tested by these commands.

## Additional independent junction review

`reports/p30_ports01/original_seam_surfaces.local.json` records the actual neighboring original triangles, with a reproducible read-only script. The source primary roads end at the recovered chains. The Akina road-marking shape (`collisionType: None`) has a measured maximum 0.928 mm outward overhang near this seam and about 10.66 mm height above the boundary. The Akagi road-marking A shape (`Visible Mesh Final`) has a maximum 2.567 mm outward overhang and about 14.66 mm height above the boundary. These original markings are retained and must remain explicit in collision/contact review; they are not evidence of a clear zero-overlap join or a reason to remove source geometry.

Akagi's ground-00 triangles meet the two outer road edges. One background ground vertex is 43.65 mm outward but 6.99 m laterally from the center, outside the road's 4.21 m half-width. The measured nearby ground triangles do not span the road lane. Full route clearance uses the actual triangles and cannot replace this with a generic endpoint-radius exemption.

The planner's source-matching direct candidate (tension 0.4) was independently checked against the catalog: all source boundary vertices are retained with zero double-precision coordinate gap. Maximum generated longitudinal strip grade is 10.6592% and maximum transverse segment grade is 9.2571%, both below the declared 12% technical-profile screening limits. These full-width measurements differ from the centerline/frame-bank values and are required independently.

The first generated strip departs from the original adjacent triangle planes by at most 0.000052 degrees at Akina and 0.000181 degrees at Akagi in this candidate. Actual inward 1 m source probes, where supported, give outward continuation direction differences at most 0.01395 and 0.00617 degrees respectively. This is static geometry evidence, not wheel-contact acceptance. Float32 local-coordinate plus origin rounding estimates are about 0.044 and 0.167 mm for the two endpoints; native importer precision remains unmeasured.

Independent root planner/contracts/surface-gate review: 19 checks pass, including malformed configuration rejection and a synthetic interior cross-section spike that must fail even with unchanged centerline metrics. Evidence: `reports/p30_ports01/planner_independent_review02.local.json`. Full route protected-region verification is separate.

## Selected-route closure — 2026-11-19

The final northward detour has separate full clearance and exact generated-deck evidence in `reports/p30_clearance03/`. Its worst normal discontinuity across **every incident generated top face and original boundary segment** is 0.014215° at Akina and 0.731767° at Akagi. This stricter quantity differs from the earlier local continuation-direction/plane measurements above; use it for the final seam gate. Vertex gaps remain zero. Actual full-width maximum grade is 10.6552%, maximum transverse crossfall 9.2659%. Raw original edge and marking contacts are preserved and precisely qualified, with native contact still Unknown. `P3_0_VERIFICATION.md` records the selected package and limitations.

Catalog saving now preserves existing bytes/timestamps for an identical semantic repeat and rejects differing measurements at an existing path. Use a fresh explicit `--output` for any revised evidence.
