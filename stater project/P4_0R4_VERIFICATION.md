# P4.0R4 — Verification and bounded exit

2026-12-03. **Static local results only. Complete candidate: Blocked. No native proposal.**

## Reproducible checks

From `C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter`, using the already authorized isolated GIS Python:

```powershell
$py = 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe'
& $py -B -m unittest discover -s tests -p 'test_p40*.py' -v
```

Actual result: **245 tests Passed,29.847 seconds** (31.053 seconds including process setup). Log and exact argument array: `D:\NotSoJapanToge_Geodata\p40r4\tests_final01\{tests.txt,receipt.json}`. This includes194 retained tests plus51 new local-policy/construction tests; the count is evidence, not an acceptance target. No tests assert game behavior from offline geometry.

Construction/preview replay commands below require fresh output directories. They do not authorize packaging or a game start:

```powershell
& $py -B tools/p40r4_inset.py --output D:\NotSoJapanToge_Geodata\p40r4\inset_replay_new
& $py -B tools/p40r4_preview.py --inset D:\NotSoJapanToge_Geodata\p40r4\inset03 --output D:\NotSoJapanToge_Geodata\p40r4\preview_replay_new
& $py -B -m unittest discover -s tests -p 'test_p40r4_*.py' -v
```

`inset01`, `inset02` and `inset03` preserve the same actual geometry, despite later fail-closed input-guard improvements. SHA-256: `b3a80ee1c8a8e90f279778496a03e3591fb8cfe42649b6b3516671d61dc78140`. Reports retain their actual code pins/timings; no old receipt was rewritten.

## Scope and independent findings

| Check | Actual evidence and limit |
|---|---|
| Inset source preservation | Independent520-facet replay: maximum vertex distance to its actual finite P33 parent3.922521e-9 m; zero inset facets above45°; all inherited vertices exact; no inherited face reversal |
| Transition feasibility | Independent recomputation confirms107 steep ring facets, one numerical degenerate,51 necessary fixed-edge violations;43 outer/outer and8 road/outer; **Blocked** |
| Repeatability | Full geometry and local-construction arrays repeat exactly; byte-identical NPZ geometry; no global/domain search |
| X patch | Actual output-versus-input comparison; only the declared microscopic exterior face removed; no other face/vertex changes |
| Sample1822 | Finite coverage and12+18+6 local contact checks pass; active source-wall rendering/collision **not established**, scene flags are disabled |
| Foundation policy |15 positive/negative/actual tests; independent replay of all824 paired-cap/base claims and all source facet pairs confirms10/12 excluded self-intersections;744 unresolved pairs; no global-solid waiver |
| Forest policy |16 positive/negative/actual tests; independent shell, vertex-link, self-contact, soil, collar and real protected-road replay; one physical node in seven retained regions qualifies |
| Coverage/far preservation | `inset03/regression.json`: only old owners41/49/273 touched; all six coverage owners274–279 and far owners61/63 exact. Existing270 seams/nine witnesses/two accuracy corrections remain inherited evidence |
| Source-owned overlap | `inset03/coplanar_local_premise_replay.json`:15 actual nondegenerate finite candidates, same source507 and0.5444627247725045 m² delegated area / three pieces; no complete-collision pass |
| Whole mesh / vehicle envelope / new driver views | Not Passed: local failed transition triggers bounded exit; patches/classifications are not a qualified integrated composition |
| Generated vegetation/parcels | Not regenerated before mandatory terrain gates |
| Resource/native closure | Existing accepted registry/package retained; no new full package to qualify; native rendering/contact/performance Unknown |

The earlier whole-input coplanar premise scan emitted an invalid-normal warning on the already reported degenerate failed-inset face. Its receipt remains retained. The final **local** premise replay explicitly selects all15 candidates by source507's finite3D bounds and rejects any degenerate candidate before evaluating ownership. It does not suppress the failed ring or authorize the full mesh.

Three independent workstreams have separate file ownership: junction/interface QA, infrastructure policy, and Forest policy. Root implementation and final inset output were independently checked. Review material is under `D:\NotSoJapanToge_Geodata\p40r4`:

- `independent01/inset_review04.json`: latest inset03/code pin, exact payload repeat and independent fixed-edge lower bound.
- `independent01/junction_output_review.json`, `fold_contact_review03.json`: actual X/interface comparisons and geometric-only wall disposition.
- `independent01/lowercliff_source_interface.json`:28 finite supported edges and two explicit unsupported chords.
- `independent01/wall_source_scene_flags.json`, `wall_all_same_shape_consumers.json`, `wall_physical_coincident_support.json`: geometric walls versus actual consumer flags/physical support.
- `infrastructure03/{review,components,contacts}.json`, `infrastructure_verification01.json`: actual finite foundation claims,20 remaining components, exact three-file repeat.
- `independent_infrastructure01/{review.json,review.py,author_tests_replay.txt}`: independently recomputed824 contact pairs, all finite source self-contacts, local cap/base coverage and road-prism screening. Nearest excluded self-intersection projections are4.492893/1.320339 m from affected patches; global solids remain unqualified.
- `roots06/root_catalog.json`, `roots_verification01/receipt.json`: exact repeated catalog (`roots07`), history preserved.
- `independent01/roots_policy_review02.json`, `infrastructure_root_review01/review.json`: independently replayed node141 shell, planted soil and actual road/access polygon.
- `preview02/{obstruction.json,finite_sections.json,crossing02_3d.png,fixed_rim_3d.png,finite_sections.png}`: pinned finite geometry, annotated views and serialized section intersections. Display clipping affects pictures only.
- `independent01/preview_review.json`: all three images reviewed and finite section endpoints independently checked against actual facets (maximum error7.43e-13 m).

Independent review concerns about NaN slope limits, invalid triangle budgets, inherited winding, vertex links, transitive welds and synthetic access bounds were addressed with fail-closed guards and actual retained witnesses. Source self-intersections and disabled wall flags were **not** repaired or waived.

## Integrity and readiness boundary

Start reference: `retention_start01/receipt.json` pins31 code/report/planning references and41 immutable source/accepted/historical files. End reference: `final_verification01/receipt.json` rechecks those pins, records any explicitly additive status prefixes, and pins the actual new code/reports/tests/evidence. Historical reports, failed artifacts, ROADMAP, ADR and BeamNG.Earth assessment remain unchanged. No profile/installation state was modified or restored.

Preserved accepted integrated baseline:

```text
D:\NotSoJapanToge_Geodata\p35r\integrated01\not_so_japan_toge.zip
SHA-256 73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d
```

The exit is an actual failed finite construction with measured obstruction, not a declaration that all local terrain is impossible. The next narrowly defined work would release the finite generated outer rim/incident strip and establish actual physical/visible ownership at the disabled-wall interfaces, preserving road/source controls. Its feasibility is unproven; no automatic broader correction or runtime request is made. P4.0R4 stops here as instructed.
