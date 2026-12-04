# P3.5R — Integrated geometry QA after native Forest witness

Status: **Verified by independent static source-to-package comparison.** Native Forest witness Passed; the corrected complete world has not been launched and native integrated driving/contact remain **Unknown**.

This is a new addendum. Prior P3.5/P3.5R reports, failed release01, native evidence and both-dialect geometric reports remain unchanged.

## Exact candidate and native contract

| Artifact | SHA-256 |
| --- | --- |
| `D:\NotSoJapanToge_Geodata\p35r\integrated01\not_so_japan_toge.zip` | `73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d` |
| `integrated01\diagnostic_contract.json` | `6defe13efcdd07bbc6451a94530b13fd770c62b10c4ca618b086ac8caf0f1b69` |
| Native `session_witness01\forest_result.local.json` | `adf57e0f485b34a2dc39913479b3e6516a13da6bafc4873b285c69e9a9e27a3c` |
| Native `session_witness01\exit.local.json` | `f2c7a0c3fc72808d0506d5b76496d2c2879a2dc525a6ede7476e5b56f4bd0651` |

Native witness folder: `D:\NotSoJapanToge_RuntimeEvidence\p35r_forest02`. All six discriminating source-reference/correct/wrong cases select the column convention, accept correct candidates and reject wrong candidates. The common scale interpretation across the six cases is an unscaled transform basis with separate item scale; native exit code is 0. This establishes the bounded Forest serialization contract. It does not establish native registration of every production placement or its active material/LOD/collision selection.

## Independent packaged-world checks

`tools/p35ri_geometry_qa.py` reads original source ZIPs, source catalogs, immutable accepted canonical Forest type relationships, the exact new ZIP and its contract. It does not import the compiler transform adapter or use the invalidated instance-transform cache.

* All **69,337 Forest placements** are compared individually against the original source records. Maximum source-derived position error is **0.0 m** and maximum effective basis component error is **0.0**. Each original scale, ctxid, optional field and other metadata is retained. Canonical type identities match the accepted baseline. All original placement files are covered; no extra placement file is present.
* The accepted complete Forest type-definition payload is byte-identical, preserving type-to-mesh, physical and wind fields.
* All **2,354 retained original TSStatic consumers** independently match source-derived native bases, stage-rigid positions, authored scale and collision fields/omissions. The detailed bounds and source identities are recorded in `source_scene_geometry.json`.
* Both original road junction consumers are recomputed from the original DAE triangles and the actual packaged canonical DAE triangles. Their effective world vertices have **0.0 m maximum component difference**. Each of the six generated P3.3 cross-section points at each end lies on the actual original-road exterior boundary, with **0.0 m residual**. Interior shared mesh edges are excluded from the boundary test.
* Both actual packaged Option B DAE payloads are combined with the actual scene basis decoded as native columns. They retain exactly four finite corners, upward normals and zero expected-corner residual. No thick slab or road-support floor was introduced.
* All **12 short-ray controls** have the intended unique static candidate, or no candidate for a negative control, within the declared 2 cm swept-volume margin. This is recomputed using **701 corrected original collider bounds**, **69,337 measured-column Forest bounds**, actual generated road/landscape/control geometry and exact finite planar polygons. It does not inherit a row-major spatial cache.

The positive diagnostic deck is isolated from both stages and the connector. Static exclusion does not turn a future distance-only native ray into consumer or ground-model identification.

## Relationship to prior corridor clearance

The retained `geometry03`, `geometry_qualification01` and `geometry_supplement02` checks explicitly tested both possible source Forest orientation conventions. The native witness selects the column member of that previously tested set. The actual new ZIP now matches that member for every Forest placement and the independently computed scene transforms for all source TSStatic consumers. This binds the existing bounded clearance results to the measured convention; it is not acceptance inherited from the rejected row-major cache.

The P3.3 road and landscape payloads are unchanged. Earlier full-width envelope and actual-triangle reports retain all raw contacts and separately qualify only the exact named junction contacts. Zero unqualified contacts, stage separation and the Parking recovery remain within those same geometric limits. Native friction, tire contact, landscape blending and continuous traversal are still unverified for this candidate.

## Reproduction and artifacts

Actual results: `D:\NotSoJapanToge_Geodata\p35r\integrated_geometry_qa01`:

* `result.json`: exact ZIP/contract/native-witness binding and bounded verdict.
* `forest_source_comparison.json`: exhaustive file coverage, individual-comparison maxima and preserved metadata/type contracts.
* `source_scene_geometry.json`: 2,354 source-qualified actual scene bounds and dispositions relevant to this verifier.
* `actual_original_road_seams.json`: actual source/canonical vertex and exterior-edge measurements.
* `actual_plane_geometry.json`: actual packaged planar geometry under native basis decoding.
* `corrected_short_ray_clearance.json`: all 12 independently isolated controls and attribution limits.

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B tools/p35ri_geometry_qa.py --package 'D:\NotSoJapanToge_Geodata\p35r\integrated01\not_so_japan_toge.zip' --contract 'D:\NotSoJapanToge_Geodata\p35r\integrated01\diagnostic_contract.json' --output 'D:\NotSoJapanToge_Geodata\p35r\integrated_geometry_qa_REBUILD'
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B -m unittest discover -s tests -p test_p35ri_geometry_qa.py -v
```

Five tests pass. They discriminate actual exterior versus interior mesh edges, source-asymmetric Forest orientation and correct multiplication order, unchanged item scale/ctxid/type/custom metadata, the old row-major failure, and the actual six-case native witness including its separate-scale interpretation. The complete actual ZIP inspection passes independently of those unit tests.

No staging, native launch, profile change, source modification or frozen-evidence rewrite was performed by this QA. A new separately reviewed integrated native scope remains required.
