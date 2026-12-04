# P3.5 — Verification and next decision

2026-11-26. **Offline scope passed; terrain representation adoption and native readiness remain false.** No BeamNG staging/start, further cleanup, source modification or accepted-package replacement occurred.

## Concrete results

| Subsystem | Verified result | Evidence |
|---|---|---|
| Source role audit | All2,448scene records,2,362originalTSStatic instances,69,337forest placements,4spawns,97parking records and11AI-road records inspected; no direct source Lua terrain query found | `D:\NotSoJapanToge_Geodata\p35\role03` |
| Native yaw investigation | Five installed terrain-specific consumers inspected; no credible supported yaw path established. Original P34 load-path failure preserved, not generalized to universal impossibility | `P3_5_NATIVE_ROTATION_FINDINGS.md` |
| Finite plane candidates | Two actual DAE surfaces, two separately canonicalized mesh Materials; authored source basis retained; worst serialized corner deviation2.04e−12m versus bounds-supported mathematical reference | `D:\NotSoJapanToge_Geodata\p35\planar01` |
| Integrated scene/forest | Complete source disposition;2,395 transformed spatial records,2,382 matrices,1,782 AI nodes,97 parking positions,all69,337forest items,4spawns; source mesh/collision fields retained | `D:\NotSoJapanToge_Geodata\p35\integrated03` |
| Dependency closure |2,358 shapes resolve;4generated DAE bindings typed;151unique material definitions/134MaterialmapTo identities;22valid scene files,oneForest/controller/world | integrated03 manifest / `dependency_verification` |
| Reproducibility | Actual repeat compilation files/manifests/ledgers/registry identical in memory; role repeat outputs byte-identical; planar actual disk artifacts reproduce | Automated tests and independent QA |
| Collector correction | Actual retained P34 branch completes9observations/4images/nativeexit0, independently rejects unretained yaw; collection completeness separated from diagnostic failure | `D:\NotSoJapanToge_Geodata\p35\collector01` |

The 3584m span is supported by actual native object dimensions; it is not a claim that P34 proved a collision/render domain. Maximum simulated float32 corner deviations are0.50426mm(Akina)/0.32410mm(Akagi); these are numerical simulations, not native mesh contact measurements. Candidate planes cannot support the selected generated road/landscape: actual serialized geometry independently confirms at least71.195022m conservative vertical separation.

The integrated manifest SHA-256 is `c54001f872b84da9e3637e1c2f9787f559eb42ac17af549922d5a02f5200f144`. Both original .ter binaries and canonical TerrainMaterial resources remain immutable in the accepted base library. No original stage ZIP is a runtime dependency of the composition recipe. There is no new approved playable ZIP.

## Automated checks

Executed with the approved isolated GIS Python:

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B -m unittest discover -s tests -p 'test_p35*.py' -v
```

**35 tests passed,0skips,22.682seconds** in this observed run:12collector,9planar,7role-audit,7world tests. Exact stdout/result are in `D:\NotSoJapanToge_Geodata\p35\verification01\tests.txt` and `tests.json`. Time is one run, not a benchmark. No broad historical suite was replayed: dematerialized duplicate trees remain governed by their retained restoration ledger, not silently recreated or removed from old verifier lists.

Tests cover actual source/XML geometry, finite footprints and negative counterexamples, complete scene/forest transforms and untouched fields, collision omission preservation, AI widths, parking scales, class-qualified missing defaults, wrong-type material references, invalid/missing group children, source/evidence pin rejection, unchanged registry identities and repeat compilation. Collector tests exercise the actual CLI and retained log branch, absent screenshots, marker failures, failed native yaw, bad collision controls, invalid camera read-back and native-exit/collection-error separation.

Development failures were corrected without weakening contracts: the initial world tests incorrectly used a v1 translation key, per-stage count expectations and an SFXEmitter-default expectation despite shared world ownership. Corrected assertions now match the actual v2 source data and independent review. A real verifier weakness accepted an existing geometry ID as a Material target; typed Material/Effect/Geometry reference checks and five wrong-type negative cases now reject it. The correct planar payloads were unchanged. Earlier independent finding/review files remain retained.

## Independent QA

- `D:\NotSoJapanToge_Geodata\p35\qa_planar01\actual_artifact_review.json` and `typed_binding_followup01.json`: separate original-ZIP/header/scene/XML calculations,finite triangle topology and wrong-type regression rerun; allcandidate files/sourcepins unchanged. Native render/contact/query acceptance remainsUnknown.
- `D:\NotSoJapanToge_Geodata\p35\qa_world01\FINAL_REVIEW03.json`: finalmanifest and compiler pinned;allscene/forest/AI transformations independently reproduced from original source data,maxnumericaldifference0;all1,969acceptedregistryentries unchanged.
- `qa_world01\plane_clearance01.json`: independently decoded fourserialized generatedDAEs, appliedactualscene transforms and confirmed source-plane/corridor separation.
- `qa_world01\collector_review01.json`: actual collector12tests and retainedP34branch reviewed; collectionComplete does not become nativePassed. `input_guards01.json` retains six independently injected input-mismatch rejection cases.

No reviewers concurrently edited the same files. Root integrated world/compiler files, the mesh/material reviewer corrected owned planar verifier files, and the role/collector reviewers wrote separate evidence.

## Integrity and storage

`verification01\integrity.local.json` records15/15original+accepted hash pins,14/14frozenP34toolchain pins,63watchedprotectedfiles and the current executable hash unchanged against retained references. Executable SHA-256: `e3d05c05332676aa0b90c869b61002e9ab0aaee020a93611715ae7871a4c929a`. This was read-only scope checking, not invocation of a consumed preflight or game session. All P34 budgets/evidence remain untouched.

Free-space snapshot: C:8,417,984,512bytes(approximately7.84GiB),D:63,418,761,216bytes(approximately59.06GiB). This is a point-in-time observation; later staging must recheck reserves. New generated artifacts/evidence are onD:,without base-library duplication. integrated03 isapproximately57.68MiB; no multi-gigabyte tree rehydration occurred. No additional deletion is authorized or performed. Historical4,415removedretentionpaths and theNovember26restorationledger remain unchanged.

## Exit decision

**Geometric/static engineering preparation: Passed in the stated bounds-supported scope.**

**Active source-representation adoption: awaiting explicit user decision.** Recommend B in `P3_5_SOURCE_DISPOSITION_PROPOSAL.md`: retain original binaries/provenance and permit the two proposed finite meshes in the next experimental candidate. This does not approve visual/material/contact/API equivalence or final layout.

**Native runtime readiness: not ready for a launch request.** The new collector and discriminating contract are tested, but an exact future fixture/helper/package with verified post-update camera read-back, useful visible markers and attributable positive/negative/inside/outside/rotation-only probes is not yet built. Do not request runtime authorization for a method document alone. After source-disposition approval, prepare one bounded reference/candidate comparison, recheck hashes/capacity/protected scope and obtain separate explicit staging/start approval. No P34 retry, new route search or landscape polish is required to make this narrow decision.

The larger valley remains proposed generated work described in `P3_5_LANDSCAPE_EXPANSION_PLAN.md`. One self-contained world and continuous driving remain the architecture; source mountain geometry stays rigid.
