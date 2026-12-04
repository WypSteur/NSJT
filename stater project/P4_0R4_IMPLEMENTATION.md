# P4.0R4 — Targeted reconstruction and physical ownership

2026-12-03. **Bounded offline implementation complete; playable/native candidate Blocked.**

The actual finite crossing02 inset was built. Its transition fails a necessary boundary-slope constraint, independently confirmed. Per the requested bounded exit, no wider reconstruction, environment regeneration, complete ZIP or runtime proposal follows this failure. No game staging, launch, cleanup, source change or P5 work occurred.

## Actual construction

`tools/p40r4_inset.py` starts from the frozen R3 `coverage_composition03`, clips 6,297 generated parent facets inside one finite source-edge-aligned domain, inserts actual frozen P33 facet pieces, and triangulates new side/end transition cells. It does not blend elevations on the old skinny graph. All original input vertices remain exact. The source mountain sheet and road are not rewritten.

The single declared domain is `u=[-70,45], v=[-2,35] m`; inset `u=[-35,15], v=[-0.1,6] m`, local grid 4 m. Its origin is crossing02 XY `[-7132.802402087,2164.852092472]`; basis columns are `[0.9981740032411087,0.06040413275280987]` and `[-0.06040413275280987,0.9981740032411087]`. These are generated construction choices, not surveyed boundaries. Repeated outputs use this same domain; there was no bearing/radius or global-density search.

| Actual output | Result |
|---|---|
| Finite P33 inset | 520 triangles / 284.318095 m²; zero above 45° |
| New transition ring | 1,064 triangles / 3,619.061058 m²; **107 above 45°** |
| Complete failed engineering array | 550,499 triangles; one numerical degenerate new face retained as a failure |
| New graph solve | 411 free / 840 fixed vertices; residual 5.684e-13 m |
| Necessary fixed-edge failures | **51**: 43 generated-outer/outer, eight protected-road/outer |
| Repeat result | Identical geometry and local-construction arrays; geometry SHA below |

The 45° limit is the existing ordinary-soil design gate, not a road-grade limit or a claim that every source wall must meet it. Explicit source interfaces require their own finite ownership qualification.

At crossing02, the immutable road edge remains Z **666.693899624 m**, and original mountain facet32893 remains Z **675.841742443 m**. The original source is `p24_akina_fadba82c27312994c3e3`, `sm_akina_dry_mountain_04_4a7d2283_4f31a85d.dae`, consumer facet2129. Neither elevation is made into a common heightfield.

## Exact obstruction and smallest additional freedom

Worst imposed generated-rim edge:

```text
A = [-7087.940170043688, 2168.489033141199, 668.9741175291509]
B = [-7087.949281620556, 2168.639601301737, 668.4284536126387]
horizontal run = 0.150843600464 m
height change = 0.545663916512 m
necessary edge grade = 3.617415090 / 74.547045844°
```

No interior height solver can make every adjacent ordinary facet ≤45° while retaining this edge. At the same height difference, this edge alone requires at least 0.545664 m horizontal run: 0.394820 m more than now. That is a necessary one-edge bound, **not** a sufficient reconstruction width or proof of a feasible replacement.

All 51 failures include a generated outer control. Their finite catalog contains 45 generated controls and two protected-road controls. The smallest additional *kind* of design freedom is to release/reconstruct the listed generated rim and its incident outside generated strip, while keeping source geometry, P33 inset and road controls fixed. At least one generated control on each violating edge, or the imposed interface itself, must change. This does not authorize an automatic wider iteration or establish a minimum vertex-cover solution.

Actual annotated geometry and finite triangle/plane sections:

- [3D inset and source/road ownership](D:/NotSoJapanToge_Geodata/p40r4/preview02/crossing02_3d.png)
- [3D fixed-rim obstruction](D:/NotSoJapanToge_Geodata/p40r4/preview02/fixed_rim_3d.png)
- [Finite cross-sections](D:/NotSoJapanToge_Geodata/p40r4/preview02/finite_sections.png)
- [Exact controls, source identity and input pins](D:/NotSoJapanToge_Geodata/p40r4/preview02/obstruction.json)

The blue layer shows actual frozen deck facets offset by the existing declared 3 m vehicle-clearance screen. It is not a measured vehicle envelope or completed whole-mesh clearance proof. The nearby failed ring still requires that proof.

## Local topology and source-wall interfaces

`tools/p40r4_junction.py` provides two bounded generated-only patches, separately retained from the failed inset:

- X junction: remove exterior face141624, area1.4311493667e-9 m². Its two other edges were already free; adjacent valid faces and all vertices are preserved. No enclosed hole is introduced.
- Sample1822: follow actual source upper/wall/lower crease using two appended source-coordinate vertices and two face-to-two-faces splits. All four finite boundary segments have source-facet coverage at 1e-7 m. Independent local query found 12 source, 18 retained-generated and six new/new contacts to be boundary-only.

**Geometric coverage does not prove active wall support.** Later independent scene inspection found the relevant `_soko` wall consumers and sample1822 upper consumer have `isRenderEnabled:false`, `collisionType:"None"`, one TSStatic consumer per canonical shape and no Forest consumer. No coincident active physical wall was found in the bounded same-region consumer check. Controller/native activation remains Unknown. The new endcaps are therefore geometric-interface constructions, not accepted replacements for an original physical wall. Source flags were not changed.

For the lower cliffs, 28/30 queried finite free edges are covered by actual source wall **or ground** facets. Two cross-source chords remain unqualified: edges10308–10310 (0.7106 m) and10357–10771 (1.3799 m), sampled gaps about0.00080/0.00026 m. Original ground-to-wall discrepancies of0.000059–0.005454 m remain distinguished from generated gaps. No replacement 25 m cliff or unsafe projection was built.

## Functional collision ownership

`tools/p40r4_infrastructure.py` qualifies **824/1,568** retained infrastructure contact pairs as local finite soil/foundation joints. The two closed authored components are nonconvex and have10/12 actual self-contact pairs; they explicitly fail global-solid qualification. Qualification uses local matched cap/base footprints excluding those projections, with exposed-cap clearance1.337156/1.039107 m and zero road-prism conflicts against124,895 retained road facets. No convex hull or blanket consumer waiver is used.

**744 pairs in20 components remain open:** 676 support crossings and68 other open contacts. Many positive generated-minus-source excursions are only about0.0002 m; these are not744 demonstrated visible defects or driving obstacles. Their finite ranges and unresolved interface/role requirements remain recorded.

`tools/p40r4_roots.py` rechecks actual collision geometry in all seven retained Forest contact regions. Only node`:141` intersects collision-enabled generated terrain. Its closed, oriented, simple76-facet shell has one finite planted contour, complete branch-qualified soil coverage, buried bottom/exposed top, source-derived collar bound and50.463739 m protected-road separation. Independent review passes this local functional policy. The other six regions meet inherited render-only chunks; no collision was disabled. Historical exact-curve failures remain preserved. This is not a full69,337-node collision or visual acceptance claim.

## Readiness and preserved baseline

All original stages, rigid placements, canonical resources,69,337 Forest placements, two Option B planes, frozen7.5 km road/seams and historical packages remain unchanged. The six R3 coverage cells and two corrected far owners are exact inherited geometry in the failed inset; their earlier nine-witness/accuracy evidence is retained, not upgraded into a new whole-world pass. The0.5444627248 m² source-owned coplanar premise replays exactly on15 finite nondegenerate local input facets.

The local patches, failed inset and ownership classifications have **not** been assembled into a qualified successor. Mandatory blockers are the crossing02 rim, physical ownership of the source-wall interfaces, two lower-cliff chords, remaining infrastructure interfaces and whole-composition clearance/topology/coverage requalification. Affected plants/parcels are intentionally not regenerated before those gates pass. Native rendering, tire contact and performance remain Unknown. See the accompanying verification report for commands, evidence and independent review.
