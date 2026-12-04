# P4.0R2 — Verification and readiness

Date: 2026-12-02. **Whole-world static readiness: Blocked. Native acceptance: Unknown.**

This report distinguishes passed component checks from unqualified complete-world geometry. It does not promote the rejected constructions into a playable candidate.

## Reproducible tests

From the repository in native PowerShell:

```powershell
Set-Location -LiteralPath 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter'
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B -m unittest discover -s tests -p 'test_p40*.py' -v
```

Final actual result: **156 tests passed in 22.520 s**. Log:
`D:/NotSoJapanToge_Geodata/p40r2/tests_final_20261202.txt`.
The earlier complete run (156 tests,22.919 s) remains in `tests_complete_20261202.txt`.

The suite covers the retained P4/P4.0R behavior and the new ownership, composition, source collision split, geometry references, constrained source-band solve, sampling, incremental registry and readiness behavior. Actual-source regressions include the original roadother facet507 Boolean/conformance case and the nine frozen visibility witnesses. Negative tests reject incompatible height controls, unsupported multi-height ownership, missing geometry gates, changed review evidence, collision-mask ambiguity and changed registry semantics. Counts are evidence of tested behavior, not native tire contact.

Preservation can be repeated to a **fresh** output directory:

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B tools/p40r2_verify.py --retention-output 'D:\NotSoJapanToge_Geodata\p40r2\retention_recheck_new'
```

`retention_start01/receipt.json` contains 83 passing checks against the frozen prior receipt: source/accepted hashes, old code, reports, tests/configs and retained evidence. It does not claim that the normal profile was newly compared or modified. Historical profile drift and failed sessions remain unchanged.

## Actual-artifact independent reviews

All paths below are under `D:/NotSoJapanToge_Geodata/p40r2`.

| Evidence | Verified scope | Limit |
|---|---|---|
| `independent_composition02_01/review.json` | All three vertices of every one of 504,674 facets fit finite parents; maximum 3.7714e-9 m. 270 indexed coverage seams; zero interior open/nonmanifold edges | Does not qualify inherited 3,297 transition faces |
| `independent_layered03_local01/review.json` | Actual regional/collar narrowphase: zero transverse interior/coplanar-area intersections; nondegenerate faces | 197 explicit layer junctions and 41 unstable numerical witnesses still require ownership qualification; no full-world clearance pass |
| `independent_scenery_owner08_01/review.json` | Three source-owned faces, 0.5444627248 m², original facet507 containment/coplanarity, complete render area, exact collision-mask change, zero internal open edges | Does not clear 80 other roadother transverse pairs |
| `coverage_clearance01/result.json` | New bounded coverage checked against 2,354 retained scene consumers, 69,337 original Forest placements, two planes and frozen road; zero contacts/unsupported consumers | Applies to coverage01, not a later changed whole-world surface |
| `coverage_repeat01` | Seven exact repeated coverage outputs through hash sink | Whole-world reconstruction not qualified/repeated as a release |
| `coverage_composition_freeze01/receipt.json` | Frozen component code/tests and actual artifact/review pins | Component acceptance only |
| `independent_root_tooling_review01` and successor review | Independent code/tests of incremental assets, source sampling, refinement and gate binding | Packaging code not executed because physical gates fail |
| `independent_root_tooling_review02_supplement01/review.json` | Ten additional tests, including actual rejection of changed composed/prepared geometry and changed gate evidence before output | No promotion of rejected source-band output or native acceptance |
| `source_band01_strong_consumer_review01/review.json` | Actual three-consumer requery of rejected harmonic construction | Some counts decrease, but actual intersections remain; no activation |

The early composition centroid comparison reported a 49 µm vertical discrepancy on nearly vertical skinny parents. Its failed record is retained. The later finite-parent 3D-distance test, followed independently at **all facet vertices**, establishes numerical serialization conformance. This change is not a relaxation of the 0.10/0.50/2 m landscape design screen.

## Numerical lane-coordinate policy

`numerical_lane_snap01` applies the numerical projection only to allowed ordinary generated vertices; other role vertices are excluded. It retains full coordinates rather than replacing them with rounded hash keys.

- 11,952 ordinary vertices move, maximum XY displacement 6.9803e-8 m, within a declared 1e-6 m numerical band.
- Ordinary projected lane overlap decreases from 0.000124881798 m² to 1.38046e-7 m².
- The measured remainder is retained, **not reported as exact zero or as proven physical intrusion**. It requires the dimensional/numerical review and a final whole-world seam/clearance screen after branch reconstruction.
- Independent review reproduces 3,833 positive-area residual pieces, with maximum minor width of their oriented bounding rectangles 3.017e-8 m. This bounds the observed numerical remainder; it is not a general exemption for meaningful source/road intersections. Other-role vertices, all Z coordinates, topology and metadata are unchanged.
- Source geometry, physical road and original placements are not modified.

The predecessor complete-mesh overlap figure, 0.000125994859 m², and this ordinary-only subset are different scopes. Their difference is not concealed or treated as a measured road-contact defect.

## Accuracy and rejected attempts

| Actual construction | Result |
|---|---|
| Frozen seed05 historical screen | 52,712 / 2,131,348 sampled failures; max49.344623 m, retained |
| Ordinary part of ownership04 | Initially36,420 failures, of which36,414 are <20 m from source; three bounded passes end562,583 triangles/max29.412975 m, still Blocked |
| Finite-width collar transitions | Width80/160/320 m all rejected;22 fixed height-branch conflicts, no accepted wall |
| source_band01 | Independent graph residual1.819e-12 m; one incompatible source/road control and54,742 selected slope-screen increases>45°; Blocked despite numerical solve |
| Ordinary domain outside predefined source-band construction | Six initial failures; three local passes add16triangles, leave two failures/max2.153923 m; Blocked |
| Coverage01 | 44,896 edge/centroid samples, max1.995644 m≤2 m; Passed bounded patch |
| Historical21 samples |18 source-facet matches preserved; two lower branches separate; sample1822 still3.329753 m in retained construction |
| Source patch1822 trials, radii2/4/8 m | Actual residual27–45 mm but maximum slopes88.3–89.8°; Rejected |
| crossing02 fresh search |77 actual candidates;76 missing common first source contact, one slope failure; no qualified solution in declared search |

No failed ordinary sample is accepted merely by assigning a new role. The source-band prototype actually solves a predefined geometric construction with independent boundary and residual checks, but its physical construction gate fails and remains rejected. No global cap, refinement-pass policy of the old generator, DEM resolution or source geometry was increased/changed to force a pass.

## Contact attribution and remaining risk

The 111 critical physical regions are not 20,451 independent native defects. Nevertheless, known source/collision contacts are not waived:

- Near-horizontal colmesh/source-floor candidates remain tied to source-boundary height ownership.
- The source-qualified foundation-wall screen covers286 of304 vertical-wall pairs; it does not cover the other520 colmesh pairs or establish native contact.
- Seven Forest regions involve actual colmesh nodes, including contacts beyond an ordinary root band. They require generated-only correction/ownership, not removal of original trees.
- Forest230's source-native visual intersections and all-LOD alpha-card ambiguity do not clear unrelated consumers.
- `source_band01` reduces the three strong examples' contact counts but still has793 colmesh interior pairs,49 roadother interior plus one coplanar pair, and113 Forest230 render-detail interior pairs. The tested construction is rejected.

## Readiness gates

| Mandatory gate | Status | Reason |
|---|---|---|
| Source preservation | Verified by test | Frozen accepted/source/old-evidence hashes match |
| Frozen road and junction preservation | Verified by test | Immutable accepted package and road inputs retained; no geometry/material/transform edits |
| Integrated terrain ownership | Blocked | Single-valued seam construction rejected; multi-sheet junction ownership incomplete |
| Integration boundaries | Blocked | Generated coverage seams close; source branches/crossing02/sample1822 not closed by an accepted construction |
| Source intersections | Blocked | Bounded coplanar correction passes; remaining collider and Forest regions explicit |
| Meaningful domain accuracy | Blocked | Source-band construction rejected; two ordinary samples still fail |
| Complete vehicle-envelope clearance | Unknown | No final accepted geometry exists on which to establish complete clearance |
| Resource/registry closure | Unknown for complete successor | Existing resources preserved; incremental code tested, final assets deliberately not compiled on rejected terrain |
| Full reconstruction determinism | Unknown for successor release | Components repeat; no accepted complete release to repeat |
| One self-contained successor level | Unknown as new release | Existing architecture/baseline preserved; no new complete ZIP created |

Artistic parcel polish, complete alpha/LOD understanding, unmeasured FPS/VRAM, optional gameplay/audio and native appearance are separate limits; they are not used to block a physically closed engineering candidate. The blockers above concern actual construction/ownership.

## Exit and next action

No `P4_0R2_RUNTIME_PROPOSAL.md` is issued. No launch or staging is requested: a native observation cannot substitute for the unclosed static source geometry.

Reuse the passing coverage, exact seam composition, actual separated-sheet constructor and source-owned collision split. Next resolve connected source-boundary sheets at the explicit 9.147843 m crossing and adjacent near-horizontal floor regions, then recheck the seven original Forest collision regions, whole-world clearance and accuracy. Regenerate only affected generated plants/parcels **after** that closure; repeat final independent checks, canonical patch compilation and deterministic ZIP composition before requesting one combined native session.

The accepted playable P3.5R/P3.1S worlds remain available. No complete source-behavior, native landscape appearance, new tire contact, performance or public-distribution acceptance is claimed by this offline milestone.

## Measured offline costs

Recorded single executions, not a controlled benchmark: ownership04 12.874 s; layered ownership03 27.286 s; rejected source-band solve7.903 s; ordinary refinement01 608.439 s; ordinary-after-band01 268.281 s. These are geometry-tool costs, not game loading or frame time. At the measured inventory point, the complete new `p40r2` evidence/intermediate tree contained174files totaling147,720,983bytes; later small verification receipts are additional. No duplicate full canonical asset library or complete world ZIP was written.

Final gate/evidence ledger: `D:/NotSoJapanToge_Geodata/p40r2/readiness_final01/gates.json`.
Final phase receipt: `D:/NotSoJapanToge_Geodata/p40r2/final_verification01/receipt.json`; its `retention/receipt.json` repeats the 83 retained-input checks. It also freezes the actual new code/tests/configs, consolidated reports, roadmap/status and evidence hashes while retaining the explicit Blocked/Unknown gates.
