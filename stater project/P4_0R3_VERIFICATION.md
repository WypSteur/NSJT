# P4.0R3 — Verification and bounded readiness

Date: 2026-12-03. **Whole-world readiness: Blocked. Native acceptance: Unknown.** A passing component or test suite does not qualify the unresolved combined physical construction.

## Reproducible commands

From `C:/Users/WypSteur/Desktop/Not so Japan Toge/beamng-japan-codex-starter`, in PowerShell:

```powershell
$py = 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe'
& $py -B -m unittest discover -s tests -p 'test_p40*.py' -v
```

Actual final result: **194 tests Passed in23.888 s**. Log: `D:/NotSoJapanToge_Geodata/p40r3/tests_final02.txt`. The initial unchanged baseline was156 tests Passed in23.336 s. The first new local run had one failing test because the test's reference array aliased the modified output fixture; copying the reference fixed the test without changing or relaxing the verifier. That failed log remains `tests_local_01.txt`.

New tests exercise complete contact segments versus misleading endpoints, source-owned removal with actual rim/coverage rejection, original Forest141's measured new contact extent, vertical source walls, connected sheets, ambiguous branch sampling, nonfinite tolerances, local budgets, no empty-domain vacuous pass, missing/negative parent references, reversed/moved/missing inherited geometry, boundary-only conformance and rejection of overlapping external coverage. No new test claims native wheel contact.

Reproduce local construction into **fresh** output directories; do not overwrite completed evidence:

```powershell
& $py -B tools/p40r3_refine.py --config configs/p40r3_world.json --output 'D:\NotSoJapanToge_Geodata\p40r3\local_reproduction_new'
& $py -B tools/p40r3_composition.py --geometry 'D:\NotSoJapanToge_Geodata\p40r3\local_reproduction_new\geometry.npz' --ownership 'D:\NotSoJapanToge_Geodata\p40r2\layered_ownership03\ownership_manifest.json' --coverage 'D:\NotSoJapanToge_Geodata\p40r2\coverage01' --output 'D:\NotSoJapanToge_Geodata\p40r3\composition_reproduction_new'
& $py -B tools/p40r3_branches.py --output 'D:\NotSoJapanToge_Geodata\p40r3\branch_reproduction_new'
& $py -B tools/p40r3_branches.py --fallback --output 'D:\NotSoJapanToge_Geodata\p40r3\rejected_fallback_reproduction_new'
& $py -B tools/p40r3_contacts.py --output 'D:\NotSoJapanToge_Geodata\p40r3\contact_reproduction_new'
```

The fallback command reproduces an explicitly rejected engineering trial, not an accepted candidate. Default contact reproduction uses layered03 and its recorded chunk collision policy; `source_collision_owner01` separately records the actual composed-mesh requery. None of these commands stages or runs BeamNG.

## Actual artifacts and review limits

Paths below are relative to `D:/NotSoJapanToge_Geodata/p40r3`.

| Evidence | Actual verified result | Limit |
|---|---|---|
| `retention_start01/receipt.json` |56 current/frozen reference hashes match; authorized prospective ROADMAP change is bound to its own earlier receipt |No normal-profile snapshot or native action |
| `independent_layers01/qualification.json` |196 exact T-contact edges; separate four-face X crossing;41 numerical disjoint witnesses; source wall evidence pinned |Does not accept all197 junctions or full source clearance |
| `independent_layers01/source_wall_review.json`, `source_wall_edges.json` |Finite vertical source walls and exact source adjacency; offset witnesses distinguished from seams |Does not turn0.08/0.108 m sample distances into accepted seam tolerances |
| `independent_layers01/far_domain_review.json` |All11 steepened facets belong to preexisting noncolliding distant chunks; no failed-face-only role selection |Native appearance remains Unknown;2 m accuracy retained |
| `independent_layers01/forest_semantics03.json` |Actual per-node/source-contact controls and limited root/soil interpretation |Proposed, not full curve or physical acceptance |
| `local_ordinary03/report.json` |20 triangles added; local finite error≤1.998045643 m; old vertices unchanged; ordinary physical slope violations0 |Does not qualify the source-boundary domain |
| `composition_requalification01/review.json` |554,937 facets; all-vertex parent preservation; zero missing/reversed parents;270 shared coverage edges;9/9 targets retained; exact hash-sink repeat |Coordinator requalification; not independent final-world physical acceptance |
| `source_collision_owner01/review.json` |Owner08 requalified geometrically on actual composition; no residual duplicate coplanar physical pair in priority requery |1570 other new extents remain unresolved, not waived |
| `source_floor_components01/review.json` |Two closed consistently edge-oriented nonconvex source components |No self-intersection/solid/native proof; no convex-hull approximation adopted |
| `branches_fallback03/fallback_manifest.json` |Actual generated-only fixed trial with before/after geometry and explicit failures |Rejected; not included in composed output |
| `preview01/manifest.json` |Pinned before/after finite cross-sections |Offline diagnostics, not native appearance or traversal |

Independent work covered source branches, contacts and local geometric QA in separate files. The final complete-world independent acceptance requested by the phase has **not** been achieved: mandatory construction is still blocked. Later coordinator regression must not be described as independent full-stage acceptance. Earlier code-review findings, including the corrected nonfinite-tolerance issue, remain preserved.

## Mandatory gate matrix

| Gate | Status | Specific reason |
|---|---|---|
| Original/accepted preservation | Passed within hash scope |Source/accepted and historical checks retained; exact pins rechecked in final receipt |
| Frozen road, seams, placements and Forest | Passed within immutable-baseline scope |Functional ZIP unchanged; no source/road/Forest regeneration or edits |
| Integrated ownership | Blocked |One four-face X junction remains; source branches not fully qualified |
| Source integration boundaries | Blocked |crossing02 lower-sheet interface, source-wall rim closure/sample1822 not closed by accepted geometry |
| Source/Forest intersections | Blocked |Noncoplanar roadother/foundation and seven per-node Forest regions retain explicit unresolved classifications |
| Ordinary/local accuracy | Passed locally; whole-domain Blocked |Two far-reference regions closed; unrelated near-source construction not accepted by changing a scalar label |
| Final vehicle-envelope clearance | Unknown |No accepted complete geometry on which to establish it |
| Resource/registry closure | Unknown for complete successor |No final environment/canonical patch compiled on rejected physical geometry |
| Determinism | Passed bounded composition; Unknown release |Actual NPZ repeat exact; no accepted complete release to repeat |
| One self-contained new playable level | Unknown as new release |Existing world remains intact; no new playable ZIP |

The six coverage cells and nine witnesses are retained, but final full driver-view requalification follows accepted local trimming/reconstruction, not before. The same applies to affected parcels/plants and their actual branch-qualified soil sampling. Existing qualified environment and noncolliding road visual resources remain unchanged.

Final ledger: `D:/NotSoJapanToge_Geodata/p40r3/final_verification01/receipt.json`. It binds the actual artifacts, current code/tests/config/reports,194-test log and explicit Blocked/Unknown gates. All41 original/accepted/historical hash checks pass. The56 retained-reference checks also pass: only `AGENTS.md` and `CURRENT_STATUS.md` receive documented current-phase prefixes, with their entire previous bodies retained byte-identically. The roadmap, assessment, ADR and P4.0R2 implementation/verification evidence are unchanged. Historical receipts are not rewritten.

## Bounded stop and limitations

Both tested crossing02 shortcuts fail concrete tests: deletion lacks a3D supporting rim; fixed height blending leaves new steep facets and missing finite frozen references. This is **not** proof that every local3D construction is impossible. The next finite operation would require clipping/retriangulating an explicit frozen lower-sheet inset and constructing its actual source/outer interfaces; further parameter search on the rejected graph is not justified.

The source-floor interpretation also now requires an explicit nonconvex foundation/soil ownership contract, not a generic horizontal-floor or convex-solid waiver. Forest root contact needs a reviewed per-node construction policy or actual local geometry correction; similar maximum root heights alone are insufficient.

No new artistic question, source adaptation, stage move, density escalation, broad audit, P5 work or native retry is initiated. No `P4_0R3_RUNTIME_PROPOSAL.md` exists because mandatory gates fail. No exact friction, physical equivalence, FPS, VRAM or native visual claim is made. Frozen functional worlds and every successful/failed historical result remain available.
