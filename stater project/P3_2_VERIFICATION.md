# P3.2 verification and artifact index — 2026-11-20

**Verified:**55 automated tests passed, no skips;21 independent checks on actual source/data/package artifacts passed within bounded static scope. Independent report: `reports/p32_independent_qa01/REVIEW.md`; machine result: `actual_qa.local.json`, SHA-256 `5a19b236c54aa49cc0a85560909c20ae6aecc243f594bf83670779372201f169`. Full test output: `tests_output.txt`. The reviewer edited only its report directory and independently rebuilt the component.

Coverage includes source relocation identity, CRS axes/true north/inverse operations, yaw-only/no-Z placement failures, full scene/forest source comparisons, four source-road invariant checks, OSM directed topology/access/no-crossing-invention, deterministic alternatives, grade/radius and infeasible compression, subjective-score hard-failure precedence,12 unapplied layouts, actual closed DAE topology/reference resolution, lane-excluded terrain, zoning/forest seeds, registry continuity and incremental keys. These tests do not prove in-game compatibility or exact numerical physics.

Actual independent comparisons:

- 13 original ZIP hashes/sizes, all2,448 source scene records,1,355 source DAE identities and69,337 independently recomputed forest transforms.
- Accepted P3.1S package/registry unchanged;1,969 original registry records retained exactly,5 new component records appended.
- 614 cached raw payloads,232,953,981bytes, match provenance; actual normalized raster/vector hashes match reports.
- Three actual directed OSM paths reproduce, preserving source node/edge sequences. All full-route/12compression failures remain failures.
- Actual exported road:264vertices/524triangles, all edge valences2;688side-terrain triangles have no positive area inside the actual lane footprint.
- Independent clean build matches partial02 byte-for-byte:97,115bytes, SHA-256 `7554b24d7a1c2dbfabedc7eebd4c9270d12f30a340edc5be824a51788a9dd04e`.
- Root incremental reuse confirmed all partial02 bytes **and modification times** unchanged: `reports/p32_foundation01/final_reuse01.local.json`.

Reproduction from repository root (ordinary PowerShell, no game operations):

```powershell
$py = 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe'
$env:MPLCONFIGDIR = 'D:\NotSoJapanToge_Tools\p32_mpl_cache'
& $py -B -m unittest discover -s tests -p 'test_p32*.py' -v
& $py -B tools/p32_world.py verify --output D:\NotSoJapanToge_Geodata\p32\build\partial02
& $py -B tools/p32_world.py build --config configs/p32_world.json --output D:\NotSoJapanToge_Geodata\p32\build\partial02
```

The existing build command verifies/reuses identical generated inputs. To reproduce a **clean** independent build use a fresh output path; never overwrite completed artifacts. The QA script/clean-build output remain retained under `reports/p32_independent_qa01`. The JSON Schema is a published configuration contract; no separate JSON Schema validator installation/execution is claimed. Python policy guards and actual negative tests establish the reported executable behavior.

Key machine artifacts:

| Artifact | Path |
|---|---|
| User-supplied original source relocation | `reports/p32_foundation01/source_relocation.local.json` → `D:\Initial D The Arcade Map Ports` |
| Dataset audit and portable metadata | `D:\NotSoJapanToge_Geodata\p32\audit.json`; `data/geodata_manifests/p32_bundle_v1.json` |
| Actual stage matching + surface corroboration | `reports/p32_stages01/road_matching.local.json`; `road_matching02.local.json` |
| All-scene geographic transform dispositions | `reports/p32_stages01/geographic_transform_audit.local.json` |
| Actual routes, profiles and selected partial | `reports/p32_routes01/final02/` |
| Preference/error comparison + layout proposals | `reports/p32_routes01/comparison01.json`; `layout_proposals01.json` |
| Config and schema | `configs/p32_world.json`; `schemas/p32_world.v1.schema.json` |
| Actual generated component | `D:\NotSoJapanToge_Geodata\p32\build\partial02\` |

Partial02 includes `manifest.json`, append-only-copy `registry.json`, `report.json`, `build_result.json`, the small non-runtime ZIP and `prototype_diagnostic.png`. Earlier partial01 and route/stage analyses are retained as history. No large accepted library was duplicated. Raw/private binaries remain ignored/outside Git; no deletion, runtime staging or BeamNG start was performed. No claim is made about unrelated changes by other processes to normal profiles.

**Limits retained:** precise orientation landmarks; TerrainBlock yaw; omitted native defaults; source/DEM vertical agreement; source seams/protected clearance; fine-scale road widths/bridges/water; tree-root contact; native material/contact/performance. The partial3D preview has crowded Z labels; plan/elevation panels remain readable and it is explicitly a diagnostic, not game imagery. Full blocker/readiness classification: `P3_2_BLOCKERS.md`.
