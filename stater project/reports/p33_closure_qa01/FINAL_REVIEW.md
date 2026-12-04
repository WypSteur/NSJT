# P3.3 independent closure QA

2026-11-25. **Passed within the bounded offline canonical terrain resource-layer scope.** No blocking finding remains in this closure review. Complete rotated-world native release remains **Blocked**; native material binding, collision, friction and driving remain **Unknown**.

This review covers the existing `D:\NotSoJapanToge_Geodata\p33\resources_landscape01` layer, built on 2026-11-22 from `resources01` and `landscape03`, and the current guard fix in `tools/p33_resources.py`. It supplements, and does not replace, `reports/p33_independent_qa02/FINAL_REVIEW.md`. The earlier road/terrain source-clearance audits and 96-test result were not repeated or relabeled as new evidence.

## Verified by independent checks

- Actual canonical DAE: 37,520 vertices and 60,016 triangles. All three numeric array texts and the full interleaved triangle-index text exactly match `landscape03/terrain_PROVISIONAL.dae`. Position values and vertex triangle indices also exactly match the actual NPZ after the recorded origin translation.
- Registry: all 1,973 existing road-layer records remain structurally exact; exactly the intended earth Material and generated landscape mesh are appended. Their typed dependency resolves.
- Material and scene: canonical Material name/mapTo, DAE material target and triangle slot agree; groundType is DIRT. All 14 XML IDs are unique and all 11 internal XML references resolve. The TSStatic shapeName resolves to the canonical DAE, its position equals the recorded origin, scale is [1,1,1], and its declared collision/render fields are preserved. These are static declarations, not native proof.
- Existing manifest input and payload hashes match. No base resource assets are copied; the layer contains only its two payloads, registry, scene patch and manifest.
- Current builder repeat: all five files are byte-identical to the existing layer in fresh `D:\NotSoJapanToge_Geodata\p33\p33_closure_qa_e8vhbo3p\resources_landscape_repeat`. No accepted library was materialized. Full before/after hashes of `resources01`, `resources_landscape01` and `landscape03` are unchanged.
- Current guard source review: frozen NPZ, raw plan, exact serialized profile and qualified evidence hashes are checked; evidence geometry/placements bindings and both unqualified-contact fields are checked. The origin must equal the verified first mesh vertex. These gates precede output-directory creation.
- Ten independent in-memory perturbations were each rejected before any output was written: stale geometry, plan, profile, qualified-evidence hash, evidence geometry binding, placements, review unqualified count, evidence unqualified list, excessive boundary distance, and shifted origin. Source artifacts were not changed for these checks.
- The four current resource tests passed independently in 0.764 seconds, with no skips.

Reviewed generator SHA-256: `254a24f363d17dbb166d881fea8c91a6934cbecbf2bfa7502b11b20d64ddc964`.

## Commands and retained evidence

All Python commands used approved `D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe -B` from the project root:

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B reports/p33_closure_qa01/independent_checks.py
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B reports/p33_closure_qa01/independent_checks.py --repeat
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B reports/p33_closure_qa01/guard_checks.py
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B -m unittest discover -s tests -p test_p33_resources.py -v
```

`artifact_checks.json` records actual geometry, registry, material/scene checks and protected-tree file hashes. `repeat.json` records the five-file repeat and original/repeat manifests. `guard_checks.json` records all ten rejection messages and no-output assertions. `resources_tests.txt` retains the four-test output. The two independent scripts are retained beside this report.

## Limits and preservation

This review wrote only this new report directory and isolated temporary D: QA directories. It did not edit project implementation/tests, source stages, accepted resources, historical reports, profiles or game installation; it did not stage, package or launch BeamNG. Temporary repeat evidence is retained.

The fixed builder preserves the original layer byte-for-byte; it does not retrospectively claim new native compatibility. Source-stage landscape blending beyond exact nominated road boundaries, hydrology, TerrainBlock yaw/render/query/collision/material/bounds behavior, omitted class defaults, transformed-stage compilation, performance and human acceptance remain unresolved under the existing policy. No final layout, new playable ZIP or native authorization follows from this bounded closure pass.
