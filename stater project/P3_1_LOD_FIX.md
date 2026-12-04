# P3.1 — Bounded generated-LOD repair

**Observed:** native invalid-detail rejection of both shapes. **Strong inference:** their sole `*_a0` detail is the immediate defect. The internal rejection rule is unavailable; the repair remains unverified in BeamNG.

The [official export documentation](https://docs.beamng.com/modding/levels/export_dae/) describes letter-plus-number pixel LOD thresholds. Installed 0.40.5 `content/levels/gridmap_v2.zip` contains `levels/gridmap_v2/art/shapes/grid/s_gm_groundmodel_testsquare.dae` with sole positive `s_gm_groundmodel_testsquare_a20` and no nulldetail. A new cutoff is unnecessary for this isolated repair. The correction uses the documented positive `a300` convention.

`tools/p30_backend.py` now emits `*_a300`. `tools/p31_lod_repair.py` produces fresh ignored `build/p31_lod_fix/release01` from the frozen failed package.

Only the generated mesh node's `id` and `name` change in each of two DAE members. A real XML parser identifies the unique consumer; the exact validated serialized attribute span is patched. Unsupported serialization, ambiguous nodes, duplicate IDs and broken references are rejected. Reversing the values restores the original XML and bytes. Geometry, numeric text, topology, normals, UVs, transforms, materials, collision flags and scene records remain unchanged.

The registry appends two version-qualified resources/aliases while preserving every old record. The ZIP is streamed without another materialized canonical library. Source archives, accepted canonical assets, forests, terrains, stage placements and old releases remain unchanged.

New package: `build/p31_lod_fix/release01/not_so_japan_toge.zip`.

- SHA-256: `77fd6c91836803652e8bdb70140bb14896c12e0c1f79af3785c39beeac1d5de3`
- Size: 578,086,629 bytes.
- Two changed members; 2,028 byte-identical members.
- No original ZIP runtime dependency.
- Corrected native rendering/collision/traversal: **Unknown**.

Build-time QA status remains Pending in its frozen record. Subsequent independent QA **Passed**, recorded separately in `reports/p31_visibility_qa01/independent_repair_qa.local.json`. Every ZIP member was compared, all manifest hashes checked, and all historical registry entries preserved. Old geometric clearance pertains to unchanged numerical arrays; its old byte-level fingerprint is not claimed for revised DAE bytes.

## Verification

```powershell
python -m unittest discover -s tests -p 'test_p30*.py' -v
python -m unittest discover -s tests -p test_p31_lod_regression.py -v
python tools/p31_lod_repair.py --output build/p31_lod_fix/release01
```

60 existing tests and five actual failure/repair regressions pass. Logs: `reports/p31_lod_backend_tests_20261119.txt` and `reports/p31_lod_regression_tests_20261119.txt`. The build command already ran; use a fresh output directory for repeats. No complete second ZIP repeat is claimed.

`tools/p31_native_health.py` detects the actual native detail errors and prevents markers from overriding an unsuccessful drive. It is used by the derived review. The consumed runtime wrapper/helper remain frozen; any successor must integrate this stricter gate. Shutdown allocator diagnostics remain separate.

## Next boundary

Do not reuse `connector01` or rerun its wrapper. A fresh pinned procedure, empty bootstrap and conditional corrected-connector session require renewed approval. Check actual native details and visible roadway before continuous crossing. No forced-detail, editor, renderer change, teleportation or original geometry edit is justified.

This package has not been staged or launched. A guarded successor procedure must be prepared and approved before another launch command is supplied.
