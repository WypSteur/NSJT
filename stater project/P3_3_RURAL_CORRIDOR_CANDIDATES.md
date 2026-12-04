# P3.3 — Rural corridor candidates

2026-11-22. **Planning result:** 24 reproducible alignments, 20 XY/Z/full-surface planning passes. **Complete rotated-world release: BLOCKED.** Planning success does not establish native collision, scenery acceptance or hydrology.

Three genuinely different source itineraries were retained, with two initial seeds and 5/6/7.5/10 km target bands. The complete comparison and all failed alternatives remain in `D:\NotSoJapanToge_Geodata\p33\engineering02\manifest.json`. Three selected roads were materialized with a corrected source-only lateral lattice in fresh `engineering03`; no unchanged accepted source assets or GIS tiles were rebuilt.

| Actual generated road | Horizontal chainage | Minimum inside radius | Max full-strip grade | Source clearance |
|---|---:|---:|---:|---|
| Reference 1, 5 km | 4,999.300 m | 220.035 m | 6.1534% | Rejected: actual Akina mountain scenery intersection |
| Reference 2, 5 km | 4,999.518 m | 168.516 m | 5.5380% | Rejected: actual Akina mountain scenery intersection |
| Reference 3, 7.5 km | 7,500.523 m | 237.787 m | 6.4584% | Passed bounded static source-envelope and exact deck checks |

The reference-3 5 km design reaches 9.7427% full-strip grade and the 6 km design about 8.1004%, exceeding the unchanged 8% foothill limit. Its 10 km option lowers maximum grade to about 4.817% with inside radius about 283.354 m, but is not automatically preferred. The 7.5 km option supplies a shorter passing tested design. The search does not prove a globally shortest feasible length; no claim that 5 km is universally impossible is made.

The selected technical comparison uses generated drop60/rise80 m design controls, not literal real-world mountain altitude differences. Its actual C2 profile reaches approximately610.267 m minimum; the polynomial shape need not have exactly the knot-control drop. Context lengths, grade distributions and geometry coefficients are machine-readable in each candidate. `reports/p33_verification02/driving_geometry.local.json` adds actual sampled3D length, ascent/descent, finite radius distribution, total heading change, per-context grade percentiles and bank-rate/normal-continuity measurements. Travel times, field-of-view scenic quality and user driving enjoyment are Unknown; no speed-derived times are invented. Bridge/tunnel source tags are traceable but no necessary structure or water clearance is established from tags alone.

`engineering03/haruna_akagi_3_7500_3301/road.dae` has 90,044 triangles; SHA-256 `1ef3702a2222bcd6f8c0e79ea4226308059ff7edeb78b4691f128f57def469ca`. Its two-end source vertex gaps are zero within numerical precision, closed deck edges have valence2 and the conditional float32-local-coordinate test has zero collapsed triangles. Positive `a300` detail naming is retained. The road is a real generated mesh, not a visual spline. Its import, material draw binding and wheel contact remain Unknown until a separately authorized native test.

![XY and generated elevation comparison](D:/NotSoJapanToge_Geodata/p33/engineering03/candidate_comparison.png)

The corresponding `landscape03` generated side corridor also passes bounded source-clearance checks after a measured generated-only footprint refinement. It shares the exact new road edges, excludes the lane, records every DEM query and preserves all original stage resources. Original-stage landscape blending beyond the road, drainage and native terrain yaw remain open. The proposal is an engineering alternative, not final art direction. See the junction and verification reports for constraints that remain before world packaging.
