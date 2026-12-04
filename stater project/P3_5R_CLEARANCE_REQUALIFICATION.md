# P3.5R — Independent geometric clearance requalification

Status: **Verified by static calculation within the stated Forest hypotheses; native acceptance remains Unknown.** No staging or game launch was performed.

The independent verifier is `tools/p35r_geometry.py`. It reads the two pinned original ZIPs, retained source catalogs and unchanged P3.3 geometry. It does **not** import the corrected compiler transform adapter or reuse the invalidated P3.3 instance-transform cache. Source scene rotation matrices are decoded directly as three consecutive native columns. Authored scale is applied to local vertices before the source basis, then one stage yaw and translation are applied.

## Source coverage and actual geometry

| Retained scope | Count / result |
| --- | --- |
| Source scene records accounted for | 2,448 |
| Original TSStatic records accounted for | 2,362 |
| Forest placement records accounted for | 69,337 |
| Approved distant shells excluded from active clearance | 8; source disposition unchanged |
| Original hidden noncolliding objects excluded from active clearance | 4; source omission unchanged |
| Original terrains represented by approved finite planes | 2 |
| Correctly transformed collision-bearing TSStatic bounds | 701 |
| Other retained source scenery bounds | 1,649 |
| Asymmetric source scene bases explicitly decoded | 1,080 |
| Missing source bounds | 0 |

Bounds derive from actual retained instantiated DAE bounds, preserving all authored detail geometry. Forest source orientation is **not** inferred from TSStatic. Both row-triplet and column-triplet Forest interpretations are separately enclosed and, where nominated near the corridor, separately tested with actual geometry. Successful separation under both is a conservative result for those two admitted dialects; it does not establish the native Forest contract or exclude an unrelated unsupported dialect.

## Recomputed corridor and stage separation

Fresh results are at `D:\NotSoJapanToge_Geodata\p35r\geometry03`, `geometry_qualification01`, and `geometry_supplement02`.

* The full crowned road swept envelope, with 0.4 m depth, 2.5 m vehicle height and the previously declared ramped 0–0.5 m lateral margin, has no unqualified intersection after independently recomputed source transformations. Existing named, numerically bounded junction contacts remain explicit.
* All **90,044 actual road triangles** were checked against source geometry. Raw SAT reports three contacted source consumers. New contact localization places all of them on the named original road/roadside boundaries; there are **zero unqualified contacts**, not an assertion of zero raw intersections.
* All **60,016 actual landscape triangles** were checked. Their three contacted source consumers are likewise exact named boundary contacts; there are **zero unqualified contacts**. No original or generated geometry was altered to obtain this result.
* Whole-stage conservative bounds nominate 26,661 cross-stage pairs because the retained Akina skybox has exceptionally large bounds. Actual transformed sky-triangle bounds discharge all 26,661; **zero cross-stage bound candidates remain**. This is geometric separation, not source object deletion or source sky rescaling.
* Both unchanged two-triangle Option B DAE payloads, combined with their corrected mathematical yaw, yield exactly four expected finite corners, zero reported corner residual and upward normals. Each nominates one enormous noncolliding skybox bound, but actual source-surface refinement finds no triangle intersection. Neither plane has an intersecting generated road or landscape triangle AABB. Thus the planes do not form a hidden connector-support floor.

The raw `Blocked` status in `road_surface_raw.json` and `landscape_surface_raw.json` is retained. Separate `*_surface_qualified.json` reports accept only the actual measured named boundary contacts. No verifier was weakened and no raw record was overwritten.

## Remaining limits

* **Unknown:** native Forest item orientation, active detail selection, material rendering and collision selection. The native Forest witness gate is separate.
* **Unknown:** native corrected finite-plane collision, material appearance and tire contact. Their geometry remains an open two-triangle surface; no thick slab or support floor was added.
* **Unknown:** native corrected source/connector tire contact, friction and continuous traversal. Static SAT does not measure these.
* **Unknown:** landscape blending away from the exact original-road junctions, watercourse treatment and source-equivalent visual acceptance.
* Full source scenery bounds and all authored shape details are conservative spatial protection, not a claim that every decorative triangle has native collision.

## Reproduction

Run from the project root using the approved isolated GIS Python. Every output must be a fresh directory; earlier reports remain immutable:

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B tools/p35r_geometry.py --output 'D:\NotSoJapanToge_Geodata\p35r\geometry_REBUILD'
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B tools/p35r_geometry.py --qualify 'D:\NotSoJapanToge_Geodata\p35r\geometry_REBUILD' --output 'D:\NotSoJapanToge_Geodata\p35r\qualification_REBUILD'
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B tools/p35r_geometry.py --supplement --output 'D:\NotSoJapanToge_Geodata\p35r\supplement_REBUILD'
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B -m unittest discover -s tests -p test_p35r_geometry.py -v
```

The eight tests pass, covering actual captured negative orientation evidence, authored asymmetric orientation/nonuniform scale, omission/default behavior, vertical projection discrimination, both Forest bound hypotheses, the actual Parking geometry result and the newly localized corridor contacts. Initial offline attempts `geometry01` and `geometry02` stopped after a NumPy member-name mistake (`faces` versus the actual `triangles` key); their partial files remain preserved. The complete geometry03 run uses the actual key. These are offline analysis attempts, not native runtime retries.
