# P3.3 — Coupled XY and generated relief

2026-11-22. `tools/p33_pipeline.py` couples each optimized XY chainage with measured source grades and a bounded relief search. It never forces the real DEM's absolute altitude onto a compressed world.

For each XY candidate, 4 valley-drop choices (60/100/160/220 m) × 3 destination-climb choices (80/140/220 m) are evaluated on its actual generated chainage. The lowest-relief passing design is preferred; failures remain in `vertical_alternatives`. This is a declared technical preference, not an artistic selection. The destination stage's complete Z offset is then solved from its immutable local port height. Its XY offset is solved from the optimized destination, with the geographic-fit yaw held fixed.

`tools/p33_vertical.py` reuses the P3.2 design knots/heights/slopes but constructs quintic Hermite pieces with shared zero second derivatives at internal knots. C0/C1/C2 jumps and piecewise polynomial grade/vertical-curvature extrema are checked against closed context intervals. Both sides of a context or polynomial boundary are included. Source departure grade is about −0.05267%; destination travel grade is +3.81188%. The source second derivative remains Unknown: generated C2 does not prove exact original-to-generated C2.

| Context | Maximum absolute grade | Minimum vertical radius |
|---|---:|---:|
| Mountain exit | 10% | 250 m |
| Descending foothills | 8% | 350 m |
| Rural valley | 3.5% | 600 m |
| Hilly approach | 8% | 350 m |
| Mountain entry | 12% | 250 m |

These unchanged design constraints come from `configs/p32_gameplay_relief.json`. Full physical cross-section strips are also checked; centerline grade alone is insufficient. The complete road has source-compatible width/banking, generated 2% crown, maximum 4% transverse slope, maximum bank rate 0.002 rad/m and a 0.35 m closed deck. Normal discontinuity at each source boundary must remain below 3°; exact original vertices are retained.

**Verified static result:** 20/24 XY/Z/surface designs pass planning geometry. Four route-3 designs at 5/6 km fail the descending-foothill grade screen. This is a bounded-search rejection, not a proof that every possible 5 km design is impossible. Route 3 at 7.5 km passes; no longer design is required to obtain a planning pass. Source/environment and native gates remain separate.
