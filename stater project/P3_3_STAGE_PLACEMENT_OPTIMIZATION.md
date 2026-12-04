# P3.3 — Rigid stage placement

2026-11-22. **Hard invariants:** original stage-local geometry, relative heights, scale1, banking, collisions and forest instance relationships remain unchanged. The allowed map is p_world = Rz(yaw) × (p_source − anchor) + translationXYZ. Directions receive Rz only; normals receive the same rigid rotation. No pitch, roll, rescaling or independent terrain adjustment is applied.

The coordinate gauge holds Akina at its proposed geographic-fit XY and Z offset0. A common world translation is not scored as improved fit. Akina's yaw is −0.2147142705823267° and Akagi's −0.7209316360563326°. These are P3.2 fit proposals with RMS residuals 28.29/31.28 m and zero independently named control landmarks. No arbitrary yaw interval was invented to make roads fit. Each candidate reports zero deviation from these proposals; final heading/layout remains unapproved.

For the source-clearance-qualified route `haruna_akagi_3_7500_3301`, proposed translationXYZ is:

| Stage | Translation XYZ (m) | Scale |
|---|---|---:|
| Akina | [−9440.535050117756, 49.0582584380536, 0] | 1 |
| Akagi | [−1937.9754357450165, 2682.166562877188, 688.008350025001] | 1 |

These are generated design coordinates, not measured absolute geographic altitudes. Both stage-local port cross-sections are transformed independently and compared against the actual generated DAE; independent gaps are at most 4.55e−13 m. This verifies transform mathematics for the inspected source ports, not native terrain yaw or every omitted class default.

`tools/p32_placement.py` schema2 preserves source fields/omissions and applies the rigid rules. Nonzero-yaw terrain and unresolved class-specific omitted transform defaults remain explicitly blocked for active world compilation. `tools/p33_clearance.py` evaluates proposed source positions mathematically using retained source evidence; this does not resolve those native contracts. Existing source terrain matrices have small authored deviations from identity and must not be normalized away. See `P3_3_ENGINE_TRANSFORM_COMPATIBILITY.md`.

No accepted stage assets, source archives, scene placements, canonical registry or completed runtime profile were changed. These are offline alternative placements only.
