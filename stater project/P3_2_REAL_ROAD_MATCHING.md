# P3.2 real-road matching

**Proposed geometric correspondence:** Akina is matched against connected OSM prefectural road ref 33 and Akagi against ref 4. These are actual retained OSM ways and ordered nodes, not stage-name/summit placement guesses. Original road/terminal geometry remains the accepted P3.0 evidence; original AI nodes are supporting alignment samples only.

`tools/p32_stage.py match` searches ordered road windows and fits unit-scale planar rotations/translations. Same-sign turning maxima provide additional shape correspondences. Reflections, stage scaling, vertical fitting and source deformation are excluded. Equal-arclength correspondence is an approximation: arcade bends, road lengths and source geometry can differ from modern centerlines.

| Pilot | Proposed yaw | Shape-fit RMS / maximum | Same-sign curve pairs | Reversed-route competing RMS |
|---|---:|---:|---:|---:|
| Akina | −0.214714° | 28.29 / 66.29 m | 16 | 321.65 m |
| Akagi | −0.720932° | 31.28 / 69.89 m | 18 | 325.72 m |

**Unknown:** independent named-landmark correspondence count is zero. These residuals are fit diagnostics, not survey accuracy or proof of exact absolute stage orientation. Reversed competitors remain recorded instead of being silently discarded.

`reports/p32_stages01/road_matching.local.json` is the pinned proposal used by the current builder. `road_matching02.local.json` retains the same transforms and residuals and adds source road-surface evidence near curve features; this strengthens the source association without claiming independently named landmarks. Original materials, geometry and roads are not rewritten.

Proposed lower terminal to selected actual OSM access-node residuals are ~14.74 m Akina and ~16.37 m Akagi. The three routes use exact graph node IDs 5735557768 and 1759782159. Their graph snapping distance is zero because those actual nodes are selected; **this does not mean either original road seam is matched exactly**.

The original stage coordinate Z is a separate system. Selected lower terminal heights remain Akina 668.01685 m and Akagi 0.008499975 m. GSI samples at the route access locations are ~715.41 m and ~976.65 m. The ~977 m Akagi discrepancy is not assigned to a datum error or corrected by moving the stage vertically.

Reproduction uses `p32_stage.py match --source-dir 'D:\Initial D The Arcade Map Ports' --output <fresh-report.json>`. Supporting preview: `reports/p32_stages01/road_match_diagnostic.png`. Next matching work should independently identify several road features before accepting geographic placement; no final artistic placement has been made.
