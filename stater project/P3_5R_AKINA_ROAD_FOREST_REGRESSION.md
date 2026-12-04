# P3.5R — Akina Parking road / forest regression

Status: **Verified by independent static source/native-equivalent geometry; corrected native appearance and driving remain Unknown.** No original vegetation was removed or independently repositioned.

The verifier compares three conditions using the same source-qualified Akina road consumers and forest records:

1. Original source scene with its native column-triplet orientation convention.
2. Failed P3.5 release01 road geometry reconstructed from the **actual captured native object bases**, with the preserved intended forest positions.
3. Corrected road geometry derived independently from original source data and one mathematical stage yaw/translation.

The exact inspection area matches the retained failure review: original Akina Parking spawn transformed to `[-7634.167536534955, 2028.547123957046, 665.180603]`; forest origins within 60 m XY; road triangles selected with the failed native triangle-centroid distance below 100 m; projected origins counted only when within 3 m vertically of a road triangle. The 3 m filter is an analysis discriminator, not a permitted drivable clearance.

## Observed and measured results

| Measure | Original | Failed native-equivalent | Corrected intended native |
| --- | ---: | ---: | ---: |
| Forest origins examined | 865 | Same 865 | Same 865 |
| Selected road triangles | 301 | Same 301 | Same 301 |
| Origins vertically projecting onto road within 3 m | 0 | 17 | 0 |
| Actual all-detail Forest-shape/road contact item-hypotheses | 0 | 6 | 0 |
| Actual shape triangle contact pairs | 0 | 334 | 0 |

The six failed contact item-hypotheses correspond to **three distinct source forest placements**, each tested under both admitted source rotation interpretations. The original and corrected cases have 29 conservative shape-bound nominations; exact triangle refinement discharges all of them. Bound overlap alone therefore was not treated as a verified tree/road collision.

The three inspected original road consumers are:

| Source `exported/items.level.json` line | Original shape | Maximum failed vertex displacement |
| --- | --- | ---: |
| 728 | `sm_akina_dry_road_55_0a4b6e19_01ad46b0.dae` | 20.463091798 m |
| 729 | `sm_akina_dry_road_56_0a4b6e1a_01ad46b0.dae` | 20.515698391 m |
| 730 | `sm_akina_dry_road_57_0a4b6e1b_01ad46b0.dae` | 21.161718707 m |

Applying the inverse rigid stage placement to the corrected vertices reproduces the original source world vertices with maximum component residual **6.821210263296962e-13 m** in this inspected data. The selected source road meshes, geometry, scales and original forest positions remain unchanged.

## Actual shape evidence and uncertainty

The supplementary test reads the original forest mesh triangles, including authored detail geometry, leaf cards and grass. It separately computes source orientation as each of the two admitted Forest serialization hypotheses and preserves source scale. It tests actual tree/grass shape triangles against the actual selected road triangles. This is stronger than an origin projection or AABB overlap, but it is **not** native Forest rotation, native collision/detail selection, trunk identity or screenshot-object attribution.

The findings establish that the introduced road-frame error creates both origin projections and all-detail shape intersections that are absent from the original and intended corrected scene under the stated hypotheses. They do not establish that all original roadside foliage is clear throughout the full stage, or that the photographed trunk is a particular source item. Per-item native Forest orientation still requires its separate supported witness contract.

## Artifacts and reproduction

Detailed source/failed/corrected triangle and identity evidence:

`D:\NotSoJapanToge_Geodata\p35r\parking_details01`

Key files: `parking_regression.json`, `parking_road_triangles.npz`, `forest_shape_contact_summary.json`, `source_forest_shape_contacts.json`, `failed_forest_shape_contacts.json`, `corrected_forest_shape_contacts.json`.

![Original, failed and corrected road / forest relationships](D:/NotSoJapanToge_Geodata/p35r/parking_details01/parking_before_after.png)

The preview was visually inspected. Gray shows the selected road triangles; green marks preserved vegetation origins; red marks the failed-only vertically projected origins; the blue star is the spawn reference. The original and corrected panels are nearly identical up to the authorized small rigid stage yaw.

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B tools/p35r_geometry.py --parking-details --output 'D:\NotSoJapanToge_Geodata\p35r\parking_details_REBUILD'
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B -m unittest discover -s tests -p test_p35r_geometry.py -v
```

No game session was started, staged or retried by this analysis. The original failed native session and package remain unchanged.
