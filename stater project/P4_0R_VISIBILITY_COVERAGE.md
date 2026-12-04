# P4.0R — Actual driver-view coverage

Status, 2026-12-02: **offline model implemented and independently checked; coverage Blocked**.

## Model and evidence

`tools/p40r_visibility.py` intersects actual source, frozen road, finite Option B plane and generated terrain triangles using a BVH. The superseded foundation is excluded. It uses 64 declared cockpit/chase cameras, both travel directions, forward/lateral bearings and eight pitch angles: 3,584 ordered rays. Cockpit height is 1.25 m; chase height is 3 m with a 6 m setback. These are configurable assumptions, not recovered native camera poses.

Expected-land probes use the saved positive geographic mapping and the exact generated design function. They do not fill normal sky rays. A remote surface or an XY footprint alone cannot pass a target: actual same-XY geometry must match the declared height tolerance and have line of sight. A deeply buried plane regression test remains Unknown.

## Actual seed05 results

| Observation | Count |
|---|---:|
| Sampled generated underside hits | 0 |
| Expected-land probes occluded by actual geometry | 4,113 |
| Realized by qualified actual surface and line of sight | 377 |
| Visible expected land outside actual coverage | 9 |
| Remote actual surface; compatibility Unknown | 191 |
| Expected skyline unrealized inside a footprint | 125 |
| Verified geographic mapping/DEM coverage unavailable | 561 |

The six underside hits in the previous actual P4.0 model are absent with identical camera/ray parameters. Other count differences are not a controlled quality benchmark: the expected relief function changed, including explicit DEM design smoothing.

The nine visible uncovered targets cluster north around X −6,576…−6,471 / Y 4,862…5,857 m and south around X −2,845…−2,738 / Y −3,121…−4,116 m. Six additional 512 m cells are nominated, not automatically accepted as a completed valley.

Of the 191 remote observations, 160 project onto source ownership and 31 onto generated ownership. Many generated cases have sufficiently close actual elevations but different occlusion of a slightly lower actual point; they remain conservatively Unknown. Of the 125 unrealized observations, 65 project onto Option B planes, 57 onto source geometry and three onto generated geometry. These are attributed observations, not 125 proven voids.

292 distinct finite-boundary samples are visible among 810 tested samples. Visibility of a boundary is not itself a defect: ownership/continuity must be classified. The source layer may contain multiple detail levels and has no alpha/shader/foliage model. Native visual acceptance remains Unknown.

## Verification and previews

15 tests pass. Independent checks reproduce 24 actual BVH rays by brute-force geometry within 9.09×10⁻¹³ m; 1,024 saved-field vertex replays match exactly. The supplementary helper-code receipt is explicitly a **during-build** record, not mislabeled preflight evidence.

Actual outputs under `D:/NotSoJapanToge_Geodata/p40r`:

- `visibility_successor05`: probes, rays, boundary observations, report and proposed envelope.
- `visibility_review_seed05_01`: comparison, exact input/code hashes, tests and independent replay.
- `visibility_preview05`: two inspected diagnostic PNGs and ownership attribution.

No native visual claim, extra geographic download, shader adjustment or source visibility change follows from this offline model.
