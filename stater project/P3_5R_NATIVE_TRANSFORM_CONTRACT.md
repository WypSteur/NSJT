# P3.5R — Versioned native scene transform contract

2026-11-27. **Verified by retained native evidence and independent offline source comparisons. Forest JSON remains a separate Unknown contract.** No staging or game launch.

The reusable implementation is `tools/p35r_native.py`, contract `nsjt-native-scene-transform/2`. The initial `p35r_transform.py`, consumed P35I compiler/helper/collector and failed package remain unchanged as historical evidence. New scene compilation uses the new contract, never an in-place repair of failed output.

For original scene array `S=reshape(rotationMatrix,3,3)`, the native mathematical basis is `S.T`. For mathematical stage yaw `R`, intended world basis is `R @ S.T`; output column-triplet serialization is **`S @ R.T`**. Neither `R @ S` nor transposing that failed output preserves a general asymmetric source basis.

This convention is measured in all 2,384 retained native matrix observations. The maximum discrepancy between submitted triplets and native columns is 2.98e-8. The independent new source comparison rejects 2,378 failed source-object bases plus the two failed planar consumers. Among original TSStatics, 2,350 fail the corrected reference; the few accidental commuting cases are not evidence for the old convention.

## Typed operations

| API | Contract |
|---|---|
| `decode_scene_basis` / `encode_scene_basis` | Native column triplets ↔ mathematical 3×3 basis; no normalization |
| `transform_position` | `R @ (point - source_anchor) + XYZ_translation` |
| `transform_direction` | `R @ vector`; no translation |
| `compose_scene_orientation` | Compose from original native basis once |
| `transform_normal` | Rigid yaw only; retain authored magnitude |
| `apply_tsstatic_local_geometry` | Original local scale → source native basis → source position → whole-stage rigid placement |
| `transform_local_normal` | Inverse transpose of authored local scale/basis, then rigid yaw; reject singular scale/basis |
| `transform_source_quaternion_xyzw` | Site parking `q_yaw * q_source`; preserve authored quaternion magnitude |
| `transform_world_spline_node` | Explicit `DecalRoad/4` or `MeshRoad/8`; width/depth preserved, MeshRoad normal rotated |
| `spatial_record` | Explicit class dispatch, witnessed omissions, canonical nontransform fields retained |

The installed `lua/ge/extensions/gameplay/sites/parkingSpot.lua` loads `quat(data.rot)` and serializes `{rot.x,rot.y,rot.z,rot.w}`. Quaternion math therefore has a separate typed path, not a nine-number array guess. Source parking behavior still needs future native acceptance.

No implementation is supplied that silently applies the scene convention to Forest JSON. No stage pitch, roll, scaling, deformation, source geometry editing or per-object compensating movement is introduced. Authored local pitch/roll and nonuniform object scales are preserved.

## Independent verification

`tools/p35r_verify.py` intentionally does not import compiler transformation functions. It rotates each original native column using scalar trigonometry and calculates source-local vertices independently. `source_native_expectations.json` is derived from original records/default witnesses, not from emitted output.

`tests/test_p35r_native.py` passes 11 tests: positive/negative yaw, anchors, asymmetric authored pitch/roll, nonuniform local scales, actual local geometry, inverse-transpose normals, quaternion order/magnitude, separate spline dialects, source omissions, zero-yaw precision, old matrix order rejection and double-yaw rejection. Repeated scene composition is byte-deterministic without copying the asset library. The original six evidence-backed adapter regressions remain valid separately.

Independent QA covers all **2,395** source spatial records: 2,354 TSStatic, 11 DecalRoad, two PointLight, 16 SpotLight, four SpawnSphere, six SFXSpace and two SFXEmitter. The 13 class-specific orientation omissions remain omitted. Scene matrix maximum component discrepancy is 1.11e-16 against independently calculated expectations. Materials, collision omissions, scales and other nontransform canonical fields remain unchanged.

Artifacts: `D:\NotSoJapanToge_Geodata\p35r\scene02`, independent review `p35r\qa01\scene_review02.json`. Old `scene01` and its review remain history. This closes the bounded scene convention; it does not establish native corrected rendering, Forest orientation, tire contact or traversal.
