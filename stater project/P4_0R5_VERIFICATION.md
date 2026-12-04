# P4.0R5 — Verification and limits

**Complete candidate: Blocked. Bounded adaptive crossing02 mesh: Passed offline.** Neither label establishes native collision or visual acceptance.

## Actual checks

| Scope | Result | Evidence under `D:\NotSoJapanToge_Geodata\p40r5` |
|---|---|---|
| Actual 2,299 new facet gradients / hard heights | Passed: max 1.0000000000012381, height error 0 | `adaptive12/report.json`, `independent01/adaptive12_independent_replay.json` |
| Internal mesh / retained indexed interfaces | Passed: zero interior open/overincident edges; zero unmatched actual retained frontier edges | `independent01/adaptive12_local_topology.json`, `adaptive12_frontier_gaps.json` |
| P33 finite parents / old generated coordinates and collision flags | Passed in explicit 1e-7 m numerical derivative convention | `independent01/adaptive12_independent_replay.json` |
| Original source collision near new adaptive patch | No finite 3D pairs among the actual relevant retained consumers | `independent01/adaptive12_active_source_requery.json` |
| Frozen/source road requery | No original-road positive-area overlap. All 166 P33 top overlaps wholly within BOTH 1e-7 m boundary rims; max height difference 5.59e-8 m | `independent01/adaptive12_road_roles_and_rims.json` |
| Frozen road sides/underside | 760 side/end and 261 bottom pairs classified separately by verified deck topology | Same; not wheel-surface burial or native contact acceptance |
| New lower-cliff seams | 33 facets pass bounded physical/source query | `interfaces03/lower_cliff.json` |
| Source-owner08 | Original finite 0.5444627248 m², three generated render-only pieces and all inherited flags retained | `composition03`, independent branch replay |
| Infrastructure04 | Local finite cap constraints Passed; complete acceptance rejected by root141 regression | `infrastructure04`, `independent01/infrastructure_cap_replay02.json` |
| Root141 on actual composition | Failed: maximum soil discontinuity 0.00015000193 m, open planted contour | `composition02_roots01/root_catalog.json` |
| Conserved-root alternate | Rejected before LP: 42 cap/bound contradictions; four unique fixed groups independently reproduced | `infrastructure06/review.json`, `independent01/infrastructure06_fixed_cap_replay.json` |
| Sample1822 | Failed: seven nonzero unsupported free edges plus collapsed zero-area face; 0/8 complete retained-support edges | `interfaces03/sample1822.json`, `sample1822_retained01/report.json`, final independent review |
| Actual 22-consumer recomposed contact ledger | 58 nonfoundation/nonForest physical pairs unresolved; foundation824 and Forest141 separately tracked | `composition02_contacts01/contacts.json` |
| Branch composition | Exact added world geometry and collision flags; no overlapping replacement silently accepted | `independent01/composition02_branch_replay02.json`, `composition03/report.json` |
| Deterministic reconstruction | Adaptive12/repeat and composition03/repeat geometry SHA-256 identical | `adaptive_repeat01`, `composition_repeat01`, final receipt |
| Related automated suite | **285 Passed**, 32.862 s; 40 R5 tests also Passed | `tests_final01/unittest.txt` and successor assertion log |
| Independent QA | Eleven regression tests and actual finite source/mesh/cap replays; complete readiness Blocked | `independent01/final_scope_review01.json` |

The retained-frontier test is not a claim that every free outer source-exclusion boundary has been closed. Nor does a full geometric support interval prove indexed conformance. Both distinctions are preserved in the raw reports.

The cap/root obstruction applies to the supplied constrained construction, not all possible soil shapes or source-qualified ownership policies. The 42 rows are not 42 independent physical defects; they include repeated clipped-polygon vertices. The direct bound proof avoids falsely attributing infeasibility to the conservative gradient approximation.

## Reproduction

Use the existing isolated GIS Python, from the project directory. All construction outputs require a **fresh** output directory; do not overwrite the directories below or frozen evidence.

```powershell
$py = 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe'
& $py -B -m unittest discover -s tests -p 'test_p40*.py' -v
& $py -B -m unittest discover -s tests -p 'test_p40r5*.py' -v
& $py -B tools/p40r5_adaptive.py --output D:\NotSoJapanToge_Geodata\p40r5\REVIEW_FRESH_ADAPTIVE
& $py -B tools/p40r5_composition.py --output D:\NotSoJapanToge_Geodata\p40r5\REVIEW_FRESH_COMPOSITION
& $py -B tools/p40r5_verify.py --geometry D:\NotSoJapanToge_Geodata\p40r5\composition03\geometry.npz --output D:\NotSoJapanToge_Geodata\p40r5\REVIEW_FRESH_CONTACTS
& $py -B tools/p40r4_roots.py --geometry D:\NotSoJapanToge_Geodata\p40r5\composition03\geometry.npz --contacts D:\NotSoJapanToge_Geodata\p40r5\composition02_contacts01\contacts.json --output D:\NotSoJapanToge_Geodata\p40r5\REVIEW_FRESH_ROOTS
& $py -B tools/p40r5_infrastructure.py --output D:\NotSoJapanToge_Geodata\p40r5\REVIEW_FRESH_CAP_OBSTRUCTION
& $py -B tools/p40r5_preview.py --output D:\NotSoJapanToge_Geodata\p40r5\REVIEW_FRESH_PREVIEW
```

The current interface converter intentionally rejects the actual collapsed sample1822 trial. Historical `interfaces03` records its earlier rejected output; rebuilding it does not silently pass. The current infrastructure builder conserves the original qualified root-soil patch and reports the measured contradiction; it does not reproduce infrastructure04 as an accepted solution. Historical code evidence remains pinned by each artifact.

## Preservation and unperformed gates

`retention_start01/receipt.json` pins 172 existing source/history files before R5. `final_verification01/receipt.json` rechecks those references and pins the final R5 tools, tests, reports and actual artifacts. Status updates are additive prefixes; prior bodies are independently hashed, with no attempt to call the edited status files wholly byte-identical.

Frozen world ZIP remains SHA-256 `73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d`. Original archives, stage resources/relative placements, all 69,337 Forest placements, both Option B planes, frozen road and accepted packages are retained. The whole archive hash protects those resources; this phase does not recount or reconvert them.

The blocked composition is not exported to BeamNG. Affected vegetation/parcels are not regenerated onto unqualified soil. The nine prior coverage witnesses and complete regional accuracy/clearance are **not upgraded to a final recomposed-world pass**. No complete successor ZIP, new runtime proposal, staging, game start, profile change, installation edit, source edit, cleanup or P5 implementation took place.

See [implementation and precise remaining construction](P4_0R5_IMPLEMENTATION.md). Historical failed attempts, including pre-LP and numerical guard failures, are retained without relabelling them as success.
