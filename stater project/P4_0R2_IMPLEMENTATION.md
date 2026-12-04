# P4.0R2 — Unified terrain implementation

Date: 2026-12-02. Scope: offline generated-landscape integration only.

**Outcome: substantial components are implemented and independently checked, but no complete native-ready landscape candidate is declared.** The remaining issues are source-branch ownership and actual source/scenery contacts, rather than a need for more DEM pixels or uniform subdivision. Rejected constructions remain evidence and are not activated.

## Protected baseline

`D:/NotSoJapanToge_Geodata/p35r/integrated01/not_so_japan_toge.zip`

SHA-256: `73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d`.

P3.1S, the original archives, prior P4/P4.0R evidence and completed runtime profiles are retained. The source disposition scope remains 1,355 DAE resources, 2,448 scene records, 69,337 original Forest placements and 35 original definitions. The accepted canonical assets, stage XYZ/yaw placements, Option B planes, road seams and physical 7.5 km road are not edited. Preservation is checked against the frozen receipts, rather than by redoing a source audit. No staging, game start, profile change, GIS download, cleanup, third-stage import or P5 geometry occurred.

## Implemented pipeline

The new files are additive; the previous `p40r_*.py` implementations remain unchanged.

| Component | Implementation and actual behavior |
|---|---|
| Ownership | `tools/p40r2_ownership.py`: exact collar carving, shared edge conformance, per-face source parent/role/chunk provenance, separated-sheet alternative, bounded transition and crossing searches |
| Coverage | `tools/p40r2_coverage.py`: six witness-driven cells, saved geographic mapping, retained DEM support only, exact predecessor seam authority, bounded refinement |
| Composition | `tools/p40r2_composition.py`: physically composed regional/collar/coverage geometry, propagated cut vertices, six stable coverage owners and inherited chunk collision policy |
| Source contacts | `tools/p40r2_scenery.py`: connected physical regions by consumer and source detail, original-source controls, source-owned coplanar collision split without loss of render coverage |
| Surface sampling | `tools/p40r2_surface.py`: actual serialized upward facets, explicit soil-role selection, holes stay missing, numerical lane projection without coordinate rounding |
| Domain refinement | `tools/p40r2_refine.py`: ordinary domains retain the historical 0.10/0.50/2 m screen; one selected edge per failing facet with conforming neighbor splits and the unchanged 600,000-triangle cap |
| Source-band reconstruction | `tools/p40r2_harmonic.py`: a real positive-weight Dirichlet solve on a predefined 20 m source band, fixed source/road/other-sheet/outer controls; rejects incompatible controls and new steep construction |
| Incremental assets | `tools/p40r2_build.py`: exact canonical reuse without changing existing aliases; versioned changed payloads; typed source-collision overrides separated from inherited distant visual-only chunks |
| Integrated orchestration | `tools/p40r2_pipeline.py`: compatible hybrid engineering tree, environment update only after reviewed geometry closure, complete ZIP only after all reviewed mandatory gates |
| Verification/previews | `tools/p40r2_verify.py`, `tools/p40r2_preview.py`: retained-input checks, explicit readiness, plots from actual triangles |

`configs/p40r2_world.json` records the reuse paths, seed, unchanged error limits/cap and false staging/launch authorization.

The incremental compiler does not copy an unchanged asset tree. A future complete ZIP is streamed from the frozen world, retained P4.0R overlay and changed files. Every included generated payload is checked against its manifest. Registry, geometry, environment, scene and toolchain must be bound to the independent readiness receipt. Only explicitly retired generated terrain payloads may be excluded from a new ZIP; no historical file is deleted.

## Actual terrain integration

Artifacts below are under `D:/NotSoJapanToge_Geodata/p40r2`.

### Carved composition

`ownership04` inserts the eleven collars into the actual regional mesh, rather than overlaying them. It contains 493,386 triangles: 477,579 ordinary, 12,510 conformed collar and 3,297 explicitly unqualified changed seam faces. It removes 11,050.834 m² of conflicting regional projection and has exact generated-to-generated edge conformance. The old 824-endcap count is not reused as a current result.

However, forcing every projected cut edge to a collar changes some generated heights by 74.532831 m. This is a rejected construction, despite its closed topology. Widths 80/160/320 m were then tested with fixed source and collar controls. Twenty-two coincident-XY controls belong to incompatible height branches; none of those finite single-valued attempts qualifies.

`composition02` adds the coverage cells to this explicitly unqualified engineering construction. It has 504,674 triangles and 266,749 vertices, including 11,288 coverage triangles after cell/seam subdivision. It has 270 exact shared coverage interface edges, zero interior open edges and zero nonmanifold edges. Independent QA checks every output facet vertex against its finite parent: maximum distance 3.7714e-9 m. This proves composition, **not acceptance of the inherited 3,297 seam faces**.

`prepared_engineering01` demonstrates compatibility with the actual metadata/asset pipeline. Its geometry is the same composition as `composition02` (the earlier `composition01` and `composition02` NPZ payloads are byte-identical; their verification records differ). It is not a playable release and has not triggered environment regeneration.

### Separate-sheet construction

`layered_ownership03` instead retains regional surfaces genuinely above/below a collar and trims only actual crossing regions. It contains 543,626 triangles and does not impose the 74 m height correction. It removes 94.130866 m² in 189 crossing regions while retaining separated surfaces.

Independent regional-versus-collar narrowphase finds zero transverse interior crossings and zero positive-area coplanar overlaps, with 4,177 shared-boundary contacts and 41 numerically unstable witnesses retained separately. The 197 indexed layer junctions include 196 regional-to-continuous-collar T junctions and one four-face junction. These have explicit topology, but their intended branch ownership and the complete source/vehicle clearance are not yet qualified. They are not silently accepted as ordinary manifold heightfield edges.

### Source band and accuracy

Refining the ordinary part of `ownership04` alone leaves 36,420 initial failed samples, 36,414 within 20 m of source constraints. Three bounded passes increase the mesh to 562,583 triangles without closing the gate; maximum residual remains 29.412975 m. This measured failure is retained, not used as a reason to raise the cap.

`source_band01` performs an actual constrained reconstruction: 114,469 free vertices and 249,861 band faces, with no added triangles. Independent weighted-mean residual is 1.819e-12 m. This numerical solve is nevertheless **rejected**: one fixed source/road control differs by 9.147843 m and 54,742 facets exceed the selected 45° slope criterion while increasing their prior slope. This count is a construction-screen result, not 54,742 proven native collision defects. Maximum generated Z change is 39.031297 m.

The predefined source band is a distinct mesh-graph construction domain, not a way to relabel individual failed scalar samples. Its acceptance requires actual control, slope, branch and clearance tests. No zero interpolation error is claimed by comparing the mesh to itself. Outside that band, the ordinary screen still applies: `ordinary_after_band01` closes all but two sampled failures after 16 additional triangles; maximum remaining error is 2.153923 m. The band itself remains rejected, so this is not whole-world accuracy acceptance.

## Historical boundaries and crossing02

`historical_samples01/before_after.json` replays the actual unified carve `ownership04` (not the later coverage composition or separated-sheet alternative). Eighteen original-facet matches remain. Two lower-cliff witnesses remain separate from the qualified upper branch, roughly 25 m apart; they are not flattened into a scalar error correction.

`p40r_boundary_sample_1822` still has its 3.329753 m residual in the retained construction. Generated-only source-plane fits with 2/4/8 m radii reduce the actual residual to about 45/29/27 mm, but create maximum slopes of 89.185°/88.325°/89.758°. Those attempts are rejected and preserved in `source_patch1822_01`.

`crossing02_search01` records 77 fresh bounded candidates: a 4 m longitudinal window, 11 bearings × 7 grades, reach at most 384 m and an actual-triangle 45° landscape profile. Seventy-six fail to find a common first source contact for every frozen road row; one exceeds the slope profile. This is not proof that every possible 3D landscape is impossible.

The exact source-qualified conflict is at world XY `[-7132.802402087, 2164.852092472]`: protected road edge 113 is at Z 666.693899624 m and context-global source facet 32893 is at Z 675.841742443 m. That facet is consumer-local triangle 2129 (context offset 30764). Source consumer `p24_akina_fadba82c27312994c3e3` resolves to original `sm_akina_dry_mountain_04_4a7d2283_4f31a85d.dae`. This needs distinct connected sheets; averaging the two heights is not an allowed correction.

## Source scenery and physical ownership

20,451 retained contacts are grouped into 499 connected consumer/detail regions. Only 111 regions on 53 consumers contain critical interior/coplanar candidates: 37 explicit collision-None visual regions, 32 explicit source collider regions, two omitted-collision regions, 33 Forest render-detail regions and seven Forest collision-node regions. These categories retain shared/T/root contacts and source-detail uncertainty separately.

**Verified by test:** `scenery_collision_owner08` delegates exactly 0.5444627248 m² to original hidden `roadother_56` collider facet 507. Three generated faces retain rendering but no longer duplicate that physical surface. Render area and source payload are unchanged; no internal open edge is introduced. Independent QA verifies containment, coplanarity, parent planes and the exact collision-mask change. The existing far-None policy is not counted as a new collision removal.

**Still unresolved:** the remaining noncoplanar roadother contacts, source-floor contacts near the unresolved boundary, and seven other Forest regions with actual colmesh nodes. They are not waived.

Forest230 has original source-ground intersections reaching the same local-up maximum of about 4.566 m as the new terrain; its examined new contacts are render-detail facets, not its collision cylinders. Only 42 of 167 new pairs have same-facet original controls. This supports a source/foliage appearance distinction, not a universal Forest exemption. Similarly, only one of 824 colmesh pairs has the same-facet original control. Of the 304 vertical-wall pairs, 286 meet a measured foundation-joint geometric screen; the other 520 pairs involve near-horizontal source floors. All need their actual domain disposition, rather than a blanket wall classification.

## Coverage and visual limits

`coverage01` adds 1.318264 km² in six nominated cells using existing mapping/DEM data. Its 11,224 triangles have maximum sampled error 1.995644 m ≤ 2 m. All nine frozen missing-land witnesses now have actual triangles. A 32,768 m² unsupported outer DEM margin is clipped without losing any target; it is not filled with zero or extrapolated.

The same assumed 64-camera/3,584-ray model changes nine uncovered targets to zero and retains zero generated underside hits. Of 5,376 expected-land probes: 4,114 are occluded, 385 match actual visible surfaces, 193 have a farther surface, 123 are unrealized within the projection and 561 lack qualified reference coverage. The latter categories remain attributed Unknowns, not 877 proven landscape holes. Source projections, finite planes, reference-to-fiction differences, LOD/alpha and actual line-of-sight remain distinct. No requirement that every ray hit ground is introduced.

The new patch has zero contacts in the complete retained source/Forest/plane/road screen. All seven deterministic coverage outputs reproduce exactly through a hash sink. This does not transfer full clearance to a later altered whole-world mesh.

Offline diagnostic images:

- `D:/NotSoJapanToge_Geodata/p40r2/coverage_previews04/01_bounded_coverage_before_after.png`
- `D:/NotSoJapanToge_Geodata/p40r2/coverage_previews04/02_actual_patch_elevations.png`
- `D:/NotSoJapanToge_Geodata/p40r2/preview01/ownership_overview.png`
- `D:/NotSoJapanToge_Geodata/p40r2/preview01/transition_controls.png` — explicitly shows the rejected seam construction.

## Environment, roadmap and next work

No generated vegetation/parcels are regenerated on rejected geometry. The existing qualified environment remains retained. The implemented update step samples actual upward serialized triangles, changes only generated root Z/filtering and affected agricultural coverage, and requires reviewed physical geometry closure first. New placement clearance must then be checked again. The existing noncolliding road-appearance resources remain unchanged.

The approved prospective P4–P10 roadmap is recorded at the top of `ROADMAP.md`, preserving its historical sections. P5 is a shared all-twelve-stage network/master plan with loops, alternatives, motorways/interchanges and travel-time analysis, not 66 separate direct roads. POI/urban construction stays deferred. Credits, download links, provenance and private-use/redistribution restrictions remain; no Car Killer private code or publication authorization is introduced.

The next engineering task is the source-qualified, connected multi-sheet boundary reconstruction, using the explicit crossing02, source-floor and Forest collision-region witnesses. The accepted separate-sheet contacts and coplanar ownership correction should be reused. No new density increase or native session can resolve that missing offline construction by itself. A complete ZIP/runtime proposal is intentionally absent until those mandatory gates close.
