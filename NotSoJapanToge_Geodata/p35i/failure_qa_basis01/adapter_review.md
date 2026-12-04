# Independent review: P35R bounded scene transform adapter

2026-11-27. **Passed within the scene-adapter scope.** Reviewed `tools/p35r_transform.py` and `tests/test_p35r_transform.py` without modifying either file. No build, staging or native operation performed.

The adapter correctly decodes serialized native column triplets into a mathematical basis, left-composes the requested mathematical world yaw, and emits native column triplets again. For original serialized rows S this is S @ R.T. It composes from the original source/default basis rather than transposing the already incorrect transformed record. It does not normalize source bases or introduce scale, pitch, roll, material or geometry changes.

Six provided tests pass, including the actual 2,384 frozen native matrix observations, all 2,354 active original TSStatic records, asymmetric source matrices, source-omission policies, invalid/nonfinite inputs, prohibited stage scaling and authored near-identity preservation at zero yaw.

An additional independent comparison exercised **all 2,395 transformed source spatial records** through the adapter: 2,354 TSStatic, 11 DecalRoad, two PointLight, 16 SpotLight, four SpawnSphere, six SFXSpace and two SFXEmitter. For each applicable object, the resulting decoded basis equals direct mathematical R acting on each original native source column; maximum component error0. All fields other than serialized orientation equal the frozen dispatcher's output, including canonical shape/material relationships, positions, collision flags/omissions, scales and AI-node widths. Inputs remain unchanged. Actual source defaults used in this pass are1,270 TSStatic rotation omissions,1,264 TSStatic position omissions and three SFXSpace rotation omissions. DecalRoad/PointLight omitted orientations remain omitted under the frozen dispatcher policy.

Hash checks confirm all frozen source, runtime, accepted-code and contract inputs from the independent failure analysis remain unchanged. Adapter/test hashes and exact per-class counts are recorded in `adapter_review.json`.

## Limits and remaining integration work

- This is a correct bounded adapter, not a repaired integrated package or proof of runtime compatibility. The integrated compiler and contract builder must deliberately adopt it in a fresh version.
- The new contract must derive source-preserving expected native columns independently from original S and R. Accepting observed chunks of the old emitted R @ S would conceal the defect.
- Forest JSON serialization is a different consumer format and has not been established by these tests. All69,337 instances must retain their source identities and receive a separately supported native-format composition.
- Spatial bounds/obstacle/clearance caches involving asymmetric original source matrices require requalification using native source bases. Updating the adapter alone does not validate them.
- Exact planar terrain mesh scene transforms, source-authored matrix baking and physical footprint need consistent treatment under the corrected convention.
- Material fields are untouched; diagnostic material API fixes remain independent. No native rendering, terrain-contact, wheel support or connector-junction acceptance is established here.
- Tests intentionally depend on retained local third-party archives and frozen native evidence; they are not portable without those private fixtures. No test-count target substitutes for native verification.

Frozen consumed scripts and evidence were not patched. Source/canonical assets and accepted P3.1S remain untouched.
