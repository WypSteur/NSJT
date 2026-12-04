# P35I frozen native failure: independent transform review

2026-11-27. Read-only investigation. No source, release, registry, profile, installed code or frozen runtime evidence edited. This directory contains a reproducible analysis script, hashed input manifest, summary and 2,384 per-object comparisons. No launch or retry.

**Verified:** the native world does not implement one consistent rigid yaw of the preserved source stages. This is an actual generated-scene transform defect, independently of material API questions. Source meshes do not need modification.

The frozen session exited normally with code0. Its 2,410 object observations include 2,384 explicit native matrices: 2,356 TSStatic, 16 SpotLight, four SpawnSphere, six SFXSpace and two SFXEmitter. Every observed basis column matches the corresponding three-value chunk of serialized `rotationMatrix`, maximum component error 2.9795070077831554e-8. They do not match the collector's transposed interpretation in 2,380 cases. Maximum position error is 0.000488259542m; maximum authored-scale error is 4.993e-9. No position normalization, geometry scaling or tree deletion is justified by these data.

## Correct mathematical interpretation

Let S be the original nine source numbers reshaped as three rows, and R the desired mathematical world yaw acting on column-vector positions. Observed native matrix M has columns equal to the serialized chunks, therefore M_source = S.T. A rigidly transformed original consumer must have M_new = R @ S.T. The nine numbers emitted must consequently be `(R @ S.T).T`, equivalently **S @ R.T**. Object origin positions use the existing R @ p + t rule.

The failed compiler emitted R @ S. Native ingestion therefore produced S.T @ R.T, which is not R @ S.T. For identity source matrices, the mesh rotates opposite to the correctly transformed object/forest positions. Simply transposing the failed output is also wrong when S is not identity: it would preserve the compiler's mistaken interpretation of the source basis. There are 303 asymmetric source matrices among 1,004 active Akina TSStatic instances and 776 among 1,350 active Akagi TSStatic instances. Examples in result.json demonstrate component errors up to about1.997 for that naive repair.

The collector's maximum expected-basis component error (~1.99999) must **not** be reported as the physical rigid-world error: its reference also interprets original source matrices incorrectly. Against the source-preserving rigid reference R @ S.T, observed native source-TSStatic mismatches are **1,000/1,004 Akina** and **1,350/1,350 Akagi**, maximum component errors0.0074949245 and0.0251645971 respectively. Four symmetric/commuting Akina cases cannot discriminate the conventions. These are the appropriate source-preservation comparisons for a new regression verifier.

For identity road meshes centered near the original stage origin, the opposite-yaw displacement relative to correctly rotated tree/item positions is 2r|sin(yaw)|. That is7.4949244m per1,000m source radius for Akina and25.1645974m for Akagi. This is a concrete mechanism consistent with the screenshot's tree/road misalignment. The screenshot does not identify individual forest items, so no specific tree has been attributed and no removal is proposed.

## Selected P33 junctions and preservation scope

The selected Akina road consumer is source `exported/items.level.json:732`, canonical `p24_akina_7addbe3d38b4a39c1114`. Akagi is source `exported/items.level.json:1143`, canonical `p25_akagi_0ff40a8a8096f59cedfd`. Both source records omit position, rotation and scale. The retained P34 TSStatic constructor witnesses establish zero origin and identity rotation for that class; ordinary identity scale is also reflected by this session's native readback. Consequently the intended P33 source-port transformation is +R of identity-local geometry, and the selected deck does not need reconversion merely to repair scene serialization. Actual native joint/contact acceptance is still absent.

Nonidentity source consumers used in obstacle/clearance caches must be reinterpreted under S.T and requalified. Existing row-major bounds tests cannot establish their native spatial truth. Do not silently rewrite the frozen P33 clearance reports or claim their old results prove the revised world. Forest native item bases were not enumerated in this session; source forest file matrix serialization needs independent installed-engine support or a bounded native inspection before claiming it follows TSStatic serialization. The installed editor `forestTsstaticMover.lua` transfers native `getTransform()` matrices between ForestItem and TSStatic, but that alone does not prove the on-disk forest nine-number convention.

The accepted P25 and P31 helpers inspected positions, shape fields and other bounded properties, but do not use `getColumn` to inspect original source object matrices. Their successful zero-stage-yaw tests therefore did not establish nonzero-yaw composition. Retain those acceptances within their original scope.

## Minimum repair and new acceptance gate

1. New versioned transform helper distinguishes mathematical matrices from each supported serialized dialect. Scene source-preserving transformation uses S @ R.T, leaving original source values unchanged and composing from originals, never from the failed transformed records.
2. A new contract derives expected native columns from **R @ S.T**, independently of emitted numbers; tests include actual asymmetric source matrices and a nonzero-yaw negative case. Do not weaken the native basis assertion to accept the failed chunks.
3. Requalify source-world bounds/clearance for affected asymmetric consumers; separately establish forest serialization and terrain-plane authored-basis conventions.
4. Preserve all69,337 forest placements and source/canonical payloads. Build a fresh experimental version and request a fresh bounded native authorization. Both frozen starts remain consumed.
5. Native full traversal and wheel support remain untested in this failed session; effective source-equivalent rendering and finite planar collision are not passed by object registration.

Reproduce with `D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe -B D:\NotSoJapanToge_Geodata\p35i\failure_qa_basis01\analyze.py`. The script hashes every input before and after analysis and reports no changes. Its outputs are independent QA metadata, not a replacement for frozen diagnostics.
