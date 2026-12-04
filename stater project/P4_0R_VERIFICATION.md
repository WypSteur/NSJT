# P4.0R — Verification and reproducibility

Status, 2026-12-02: **engineering preservation and repeat construction Passed; landscape/native readiness Blocked**.

## Verified actual artifacts

- Independent overlay review: 10,510 checks, `independent_overlay_qualified06_01/review.json`.
- All original/accepted 15 hash pins and frozen functional-world SHA-256 retained. Original P4.0 code/reports and prior successful/failed evidence are not rewritten.
- Terrain NPZ → generated DAE: all 532,837 facets checked, maximum world-coordinate error 5.684×10⁻¹⁴ m.
- All 101 reused road visual instances retain 404 exact numeric/index XML elements, UVs, normals, topology, transforms and `collisionType: None`.
- Original Forest: all 69,337 rows and 35 definitions unchanged; 4,351 additional records are independently proved ordered subsets after 13 generated-only rejections.
- Scene names, persistent IDs, canonical Material names/mapTo and active/new dependency closure checked; one authored level/Forest/controller retained.
- Eleven inherited catalog paths are absent from the accepted package itself. Some are historical terrain metadata; others have bundled runtime providers. They are retained provenance, not silently deleted or blanket-described as missing active dependencies. New resource outputs and dependencies remain strict.

## Tests and independent geometry checks

Run from the project directory with the existing isolated Python; no installation required:

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B -m unittest discover -s tests -p 'test_p40*.py' -v
```

All 105 tests pass; the final log is `D:/NotSoJapanToge_Geodata/p40r/tests_final_20261202.txt`. Tests cover boundary ambiguity/rejection, actual native-basis transforms, conforming refinement, real geometry references, low-plane visibility false positives, mesh/receipt pin mismatches, upstream payload tampering and strict readiness failures. Actual-artifact QA supplements these tests; test counts do not prove native physics.

Separate independent checks include 24 BVH rays matched by brute force within 9.09×10⁻¹³ m, 1,024 exact saved-field vertex replays and full source/Forest/plane checks of local collars. Final local collar geometry is identical to independently reviewed bundle09.

## Repeat construction without redundant asset trees

```powershell
# Use fresh output receipt paths; existing reports are never overwritten.
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B tools/p40r_repeat.py --reference 'D:\NotSoJapanToge_Geodata\p40r\terrain_seed05' --output '<fresh D: receipt directory>'
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B tools/p40r_repeat_overlay.py --reference 'D:\NotSoJapanToge_Geodata\p40r\canonical_overlay_qualified06' --terrain 'D:\NotSoJapanToge_Geodata\p40r\terrain_seed05' --environment 'D:\NotSoJapanToge_Geodata\p40r\environment_qualified06' --output '<fresh D: receipt directory>'
```

Actual repeat results: all eight deterministic terrain outputs and 886 overlay/metadata files match byte-for-byte. Numerical generation and compression really execute; only writes become hash comparisons. No duplicate geometry/asset tree is materialized. Runtime durations are measured separately, not required to match.

The first terrain repeat wrapper reported `Failed` solely because it expected nine deterministic files instead of eight plus the excluded timing file. Its original receipt remains intact. `independent_repeat_review02/review.json` binds that receipt and proves all eight exact matches, no generation exception and the counting mistake. The corrected wrapper compares exact file sets. This does not alter any failed geometry gate.

The first root registry-path assertion also rejected inherited metadata absent from the accepted base; its failure is retained. The verifier now separates inherited canonical paths from active providers while requiring every new output/dependency. No missing texture is fabricated or dependency error suppressed.

## Readiness limits

`engineering preservation: Passed` is separate from interpolation, boundary closure, original scenery clearance and driver-view coverage. These remain **Blocked**. See the other seven P4.0R reports for quantified witnesses and previews.

No complete integrated ZIP, native observation, friction coefficient, frame time, VRAM value or full visual/behavior equivalence is claimed. No protected-profile or installation writes were performed, and no new native integrity acceptance is inferred from that fact. Sources, accepted releases, consumed runtime history and the historical normal-profile drift remain preserved.
