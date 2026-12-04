> **Current policy clarification — 2026-11-20:** The user now permits rigid XYZ translation plus yaw. Original source-local geometry, relative elevations, grades and banking remain immutable. Literal GSI altitudes are reference data, not a mandatory stage/world height. The fixed-absolute-Z/~977m release blocker below is superseded; the v1 results remain historical. Current implementation/reassessment: [P3_2_GAMEPLAY_SCALE_RELIEF.md](P3_2_GAMEPLAY_SCALE_RELIEF.md). Old JSON evidence, APIs and tests are retained under their v1 contract.

# P3.2 implemented world-builder architecture

**Implemented:** versioned JSON config `configs/p32_world.json` connects immutable stage source aliases, accepted canonical library, geographic frame, proposed placements, real route evidence, compression candidates and generated rural component. Contract schema: `schemas/p32_world.v1.schema.json`. No GUI or manual3D work is required.

| Layer | Implementation / output contract |
|---|---|
| Source identity | `p32_sources.py`: exact hash/size matching at relocated D: paths, reject ambiguous aliases, preserve historical C: evidence |
| Geographic acquisition | `p32_geodata.py`: bounded source cache, processing, source-mask raster, provenance audit |
| Coordinate frame | `p32_geo_frame.py`: PROJ-backed geographic/projected/local separation; no vertical conversion |
| Stage proposals | `p32_stage.py`: rigid XY/yaw-only class dispatch and blocked unsupported defaults; immutable source-Z |
| Actual road graph | `p32_routes.py`: directed OSM topology, alternatives, observed DEM/zoning and rejected compression records |
| Design comparison | `p32_compare.py`: subjective preference proxies subordinate to hard failures, actual resampling loss |
| Layout proposals | `p32_layout.py`: unapplied compression-derived stage XY proposals with fixed source heights |
| Geometry/scenery | `p32_corridor.py`: closed deck, DEM sides outside lane, zoning and deterministic forest patch |
| Incremental compiler | `p32_world.py`: layered fingerprints, baseline checks, separate non-runtime overlay and static previews |

The accepted asset-library key depends only on the accepted package identity. Proposed stage-scene keys depend on placements; generated geographic corridor keys depend on raster/route/frame/profile/seed/type/scenery inputs. An attached connection depends on both, so a future stage move invalidates affected connections without reconverting canonical DAE. Actual partial metadata also records all proposal input hashes. Existing output is reused only for the same generated key and a verified package; changed inputs require a fresh directory.

The local overlay appends5 registry resources (4meshes + material bundle) to a copy of the1,969-entry accepted registry; every original entry remains exact. It does not rematerialize the578MB accepted library. Scene/forest patches have explicit incomplete-merge contracts. The package has no `main.level.json`, active scene group, new Forest manager, new controller or separate playable level. It is not intended for direct staging.

One final level remains `not_so_japan_toge`, one unified world controller/Forest/environment. The current complete runnable P3.1S package is preserved. No geographic layout is silently applied, no third stage is imported, and no portal/map/mission transition is introduced.

Core CLI examples from repository root:

```powershell
$py = 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe'
$env:MPLCONFIGDIR = 'D:\NotSoJapanToge_Tools\p32_mpl_cache'
& $py -B tools/p32_world.py build --config configs/p32_world.json --output D:\NotSoJapanToge_Geodata\p32\build\partial02
& $py -B tools/p32_world.py verify --output D:\NotSoJapanToge_Geodata\p32\build\partial02
& $py -B tools/p32_compare.py --routes reports/p32_routes01/final02/real_routes.json --output reports/p32_routes01/comparison01.json
& $py -B tools/p32_layout.py --matching reports/p32_stages01/road_matching.local.json --compression reports/p32_routes01/final02/compression_candidates.json --output reports/p32_routes01/layout_proposals01.json
```

`build` at partial02 verifies/reuses the frozen same-input result. To generate changed settings choose a new ignored output directory. `p32_routes.py discover --osm <raw> --start <lon lat> --end <lon lat> --output <fresh.json>` and `analyze --input <bundle> --output-dir <fresh-dir> --dem <raster> --landuse <raster>` expose graph discovery/enrichment. `p32_stage.py audit|match|invariants` emits separate read-only analyses. Do not refresh live data under existing evidence paths.

**Release gate:** full-world assembly blocked, partial geometry implemented. See `P3_2_BLOCKERS.md` and `P3_2_VERIFICATION.md`. No new runtime plan or approval request is issued for an incomplete component.
