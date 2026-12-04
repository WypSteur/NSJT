# P3.5 integrated native result — stopped on transform failure

2026-11-27. **Failed precheck; traversal not started or accepted.** Both approved starts are consumed. Do not replay the old wrapper, stage another package, or launch again under this approval.

The game closed normally with native exit code 0. The evidence collector completed and returned failure because the native world did not satisfy the transform contract. This is a generated-world defect, not evidence of a game crash or a reason to remove source trees.

## Frozen inputs and evidence

- Profile: `D:\NotSoJapanToge_Runtime\rural_integrated01`.
- Session: `D:\NotSoJapanToge_RuntimeEvidence\p35i_runtime01\session_integrated01`.
- Tested package: `D:\NotSoJapanToge_Geodata\p35i\release01\not_so_japan_toge.zip`; SHA-256 `978115181dff3dc3ce8587fab612113d4641341f30e19b1028a6dc1c8e1b9660`.
- Native log: session `runtime/beamng.log`. Parsed evidence: `diagnostic_collection/result.json`. Native closure: `closure.local.json`.
- Separate failure interpretation and session hash inventory: `D:\NotSoJapanToge_Geodata\p35i\failure_review01`.
- User screenshot copied there as `user_report.png`, with separate `user_image_provenance.json`. It is human-supplied evidence, not a successfully collected native Ctrl+P capture.
- Independent matrix review: `D:\NotSoJapanToge_Geodata\p35i\failure_qa_basis01\REVIEW.md` and `result.json`.
- Independent forest/road review: `D:\NotSoJapanToge_Geodata\p35i\failure_qa_forest01\QA_FINDINGS.md` and `analysis.json`.

## Observed and verified

| Result | Status / scope |
|---|---|
| Native exit | Verified: 0; collection completed |
| Mission/context | Verified: intended single level, one Forest, zero active TerrainBlocks under approved Option B |
| Read-only capture | 2,410 objects, 134 material observations, 35 forest types, 12 probes, one context |
| Serialized scene matrix interpretation | Verified for all 2,384 captured matrices: each consecutive triplet becomes a native column, maximum component discrepancy 2.98e-8 |
| Positions/scales | Captured values within 0.489 mm / 5e-9 of submitted contracts |
| Precheck | Refused at frame 0; `P35I_STOP` |
| Finite-plane footprint probes | Four expectations failed; independent positive and negative controls returned the expected distances |
| Driving, connector seams, full crossing | Not tested/accepted in this session |
| User visual evidence | Vegetation visibly intrudes into road; exact screenshot tree identity unknown |
| Integrity | Existing scope verification passed: source/accepted inputs, pinned code, frozen P34 evidence, staged bytes, 66-file protected before/after comparison |

The collector lists 2,398 failed assertions. These are not 2,398 independent runtime defects: 2,380 refer to its incorrect expected scene bases; four refer to finite-footprint probes. Absent vehicle/camera/checkpoint/finish evidence follows from the precheck stop. It does not establish that the user selected a wrong car, that camera controls failed, or that a crossing was attempted.

## Confirmed cause

The compiler and its static tests treated the nine scene `rotationMatrix` numbers as matrix rows. Native readback establishes that they are column triplets for the captured scene classes.

Let `S = reshape(source.rotationMatrix, 3, 3)` and `R` be the mathematical stage yaw. The source-native basis is `S.T`; its rigidly placed basis must be `R @ S.T`. Correct serialized output is therefore **`S @ R.T`**. The failed compiler emitted `R @ S`, which the engine interpreted as `S.T @ R.T`.

The collector also used the wrong source interpretation. Its maximum component error near 2 is not an appropriate measure of physical world displacement. Against the independently reconstructed, source-preserving reference, 1,000 of 1,004 active Akina source TSStatics and all 1,350 active Akagi source TSStatics differ. Four Akina cases do not discriminate the conventions. There are 303/776 asymmetric original matrices, so simply transposing the previously emitted output is also unsafe.

Independent geometric analysis of three roads near Akina Parking finds vertex displacements of 20.46, 20.52 and 21.16 m between native-observed and intended placement. All 69,337 serialized forest positions satisfy the intended rigid placement exactly, with scale/ctxid preserved. Within the declared 60 m area, 17 vegetation origins project onto the observed road triangles under a 3 m elevation filter, versus zero onto the intended road triangles under the same filter. This supports an introduced alignment defect. Origin projection is not a full tree collision test and does not identify the screenshot tree.

**Do not delete, move or thin the trees.** Preserve original roads and correct generated scene transformation instead.

## Bounded offline correction

`tools/p35r_transform.py` is a new successor adapter. It composes from original source bases, preserves non-normalized authored precision, retains the existing witnessed omission policy, and changes only generated scene orientation. The consumed compiler, logger, collector, package and session are unchanged.

Six new tests pass, including all 2,384 captured native matrices, all 2,354 active source TSStatic bases, an asymmetric +90-degree counterexample, unsupported input rejection, omission preservation and zero-yaw precision. The previous 56 static tests remain historical results: their matrix checks did not prove native nonzero-yaw correctness.

Reproduce from the repository:

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B -m unittest discover -s tests -p test_p35r_transform.py -v
```

This is a tested scene-adapter correction, **not a newly accepted complete world or runtime-ready replacement package**.

Independent adapter QA also compared all 2,395 transformed spatial source records (2,354 TSStatic, 11 DecalRoad, 2 PointLight, 16 SpotLight, four SpawnSphere, six SFXSpace and two SFXEmitter). Corrected scene bases match direct rotation of original native columns, with nonorientation fields unchanged. Review: `failure_qa_basis01/adapter_review.md` and `adapter_review.json`. This review does not close the forest/planar/cache/native gates below.

## Remaining gates before a new package/proposal

1. Separately establish Forest JSON rotation serialization. Native per-item bases were not recorded. The installed editor demonstrates read-only `core_forest.getForestObject():getData():getItems()` and item `getTransform()/getPosition()/getScale()/getData()` consumers, but those getters alone do not establish on-disk ordering. Do not transfer TSStatic semantics by assumption. A future bounded integrated precheck can record selected per-item bases before driving; no editor mutation is needed.
2. Regenerate source-qualified scene matrices and both planar scene orientations using the verified column encoding. Derive expected native bases independently from original source data, not from emitted output.
3. Requalify asymmetric-source scenery/obstacle bounds and forest bounds. Old row-major clearance caches cannot prove the corrected world's clearance. All 701 original collision-bearing TSStatic matrices examined are symmetric within 1e-6, so that source transpose ambiguity does not alter their current local bases; it does not remove the need for corrected stage yaw and renewed native contact tests.
4. Preserve the frozen P33 road/landscape geometry and selected source seams: both selected road consumers omit transforms and have the witnessed TSStatic identity default. No route replanning or road reconversion is justified by this failure alone.
5. Build a fresh version and independently verify source/registry/scene/forest retention and actual contract discrimination. Request a new exact native scope only once concrete. No new launch/staging is currently authorized.

The two finite planes have not passed native footprint/contact or source-equivalent visual acceptance. The 7.5 km crossing remains unverified. The accepted P3.1S baseline remains intact.
