# P3.5R — Native Forest orientation resolved

2026-11-27. **Verified: the tested Forest JSON loader uses consecutive native column triplets.** The six source-reference orientations and their correct rigid candidates passed numeric native comparison on BeamNG0.40.6.0.312033/D3D12. The competing row interpretation failed as intended. This result closes the Forest orientation prerequisite; it does not accept complete-world rendering, collision or driving.

## Frozen native evidence

- Session: `D:\NotSoJapanToge_RuntimeEvidence\p35r_forest02\session_witness01`.
- Native exit0 at `2026-11-27T16:28:30.8493439Z`; closure records no test failures or collection errors. Both authorized starts are consumed.
- Native log SHA-256: `9dd16f3c65b869021579aff857da33de836edb1028898a28dc0ede5abd92cf4e`.
- Witness package: `D:\NotSoJapanToge_Geodata\p35r\forest05\nsjt_p35r_forest.zip`; SHA-256 `8a175a97c226eedc30cd1a301ddac22334ab83556458c2fab51c2f15a2ec6e9c`.
- Executable: `D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe`; SHA-256 `e3d05c05332676aa0b90c869b61002e9ab0aaee020a93611715ae7871a4c929a`.
- Original helper, fixture, runtime wrapper, profile and all session files remain unchanged. Existing `forest_result.local.json` remains the original collector result.

## Independent source-versus-native review

`tools/p35r_forest_native.py` independently reparses the actual log and pinned fixture. It does **not** import the earlier Forest collector, trust a caller-authored Passed flag, or derive the reference basis from the generated candidate.

For each of six source-qualified witnesses, it reads the original ZIP member and original one-based row, checks source row/member hashes, and recovers the authored source matrix and metadata. It checks all18 actual packaged Forest rows and native readbacks: source and candidate positions, raw bases, scale, native data-block identity, canonical type and actual shape path. Nonidentity Forest definition fields are checked against the original managed definition. All35 source type declarations—20Akina and15Akagi—are confirmed `TSForestItemData` and mapped to their accepted canonical aliases.

| Measurement | Maximum observed discrepancy |
|---|---:|
| Native basis versus independently derived source-native basis | 2.91447e-8 component |
| Native position versus source-derived XYZ position | 0.000245471m component |
| Native scale versus original uniform scale | 2.87380e-9 |

The minimum separation between a wrong row-candidate basis and the intended rigid basis was0.00577748component. Thus all six witnesses discriminate the two conventions under the declared2e-5basis tolerance. They include upright trees, tilted bushes, nonzero positions and original scales1,1.19220531,1.11120331,1.14829564and0.720108628.

For the four nonunit-scale witnesses, native `getTransform()` bases match the authored rotation without incorporating the separate uniform scale. Unit-scale cases cannot independently distinguish scale embedding, and are not claimed to do so. The production API preserves authored scale verbatim instead of normalizing or baking it.

If `S=reshape(source.rotationMatrix,3,3)`, the measured source mathematical basis is `S.T`. A mathematical stage yaw `R` must produce `R @ S.T`; correct Forest serialization is therefore **`S @ R.T`**. The wrong candidates represented `R @ S`, yielding a different native basis.

## Fail-closed production API

Fresh final result:

`D:\NotSoJapanToge_Geodata\p35r\forest_verified02\verified_contract.json`

SHA-256: `8d9a31656bfa54cdc5259b988e15f4d5c936061727451673a418a8ec613963c8`.

The earlier `forest_verified01` is retained as an intermediate independent review. It is not the current receipt because the final verifier explicitly checks all35 original consumer classes.

```python
from p35r_forest_native import CONTRACT_PATH, load_verified_contract, transform_record

verified = load_verified_contract(CONTRACT_PATH)
generated = transform_record(original_row, canonical_type, rigid_placement, verified)
```

`load_verified_contract()` rehashes twelve exact evidence/input anchors and independently recomputes the entire native source comparison. It also requires the recorded verifier-code hash to match the executing implementation. Modified observations, source archives, executable, reports, frozen placements, package, session exit/closure, or a changed contract are rejected. A dictionary containing `status: Passed` cannot authorize the converter.

The returned receipt binds the measured format/version and35source-to-canonical type aliases. The caller loads it once before a complete deterministic compile. `transform_record()` requires that validated receipt and an exact accepted source-type alias; it validates the existing rigid XYZ/yaw schema, rejects pitch/roll/scaling and unsupported source values, preserves every other source field, and emits:

- position: `R @ (source.pos - [anchorX,anchorY,0]) + translationXYZ`;
- serialized orientation: `S @ R.T`;
- type: the accepted canonical alias;
- scale,ctxidandallothermetadata: unchanged.

Neither source matrices nor scales are orthogonalized, normalized, rounded or independently repositioned. The converter does not modify any original source archive or accepted canonical resource.

## Automated verification

Eight tests pass, including all69,337original placements and metadata, actual six-witness native candidate reconstruction, nonzero anchors, positive/negative yaw, tilted local vertex transformations, identity yaw, malformed/forged receipt rejection, changed anchor hashes, invalid aliases/scales/rotations/placements, STOP/extra/incomplete logs and explicit rejection of the old row composition.

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B -m unittest discover -s tests -p test_p35r_forest_native.py -v
```

Actual result:8passed in3.639seconds, retained in `D:\NotSoJapanToge_Geodata\p35r\forest_verified02\tests.txt`.

Verifier-code SHA-256: `29fad0fddb52965e0db890ced6dac2fed5ea5043bf819f5b91ef9e5ff752524e`.

## Scope and remaining acceptance

**Verified:** source-reference Forest column serialization; correct rigid orientation composition; separately reported uniform scale; six observed native type/shape identities; all35source aliases/classes and all69,337offline transformations under that measured class contract.

**Unknown/not tested here:** complete native Forest count in the corrected integrated world, per-tree rendering/collision, material appearance, all stage/connector clearance under native contact, finite-plane footprints/wheel support, and the7.5km continuous crossing. The class result must not be transferred to unrelated formats, classes, or an unreviewed engine build. Executable pin changes fail the loader rather than silently broadening compatibility.

No game launch or staging is performed by the verifier or production API. Continue the corrected integrated offline build and its independent scene/clearance/package checks. Any further native session needs its own concrete approval; the witness authorization cannot be reused.
