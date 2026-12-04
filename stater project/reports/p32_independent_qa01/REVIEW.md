# Independent P3.2-GEO static QA — 20 November 2026

**Verdict: Passed within the bounded static data/component scope. A complete rotated geographic world is BLOCKED.** No BeamNG launch, staging, native rendering, tire contact, full-stage geography placement or whole-route feasibility is verified by this review.

The reviewer edited only this report directory. Production code, original ZIPs, accepted builds, profiles and runtime evidence were read-only. The small QA repeat build contains generated component metadata/meshes only; no accepted library was duplicated.

## Executed evidence

- 55 P3.2 automated tests passed in the authorized isolated GIS environment, with no skipped tests. See `tests_output.txt`.
- `verify_actual.py` independently checks actual payloads and writes `actual_qa.local.json`, including file SHA-256 pins and explicit remaining limitations.
- 614 raw download payloads (232,953,981 bytes) matched their provenance SHA-256 and sizes. The actual processed DEM, MLIT road and land-use hashes matched retained normalization records. The QA report separately pins metadata, code and reports; that larger pin count is not a count of downloaded datasets.
- All 13 relocated original archives matched retained hashes and sizes at `D:\Initial D The Arcade Map Ports`. The accepted P3.1S package and registry were unchanged.
- EPSG:6677 native Northing/Easting axis order was confirmed. Separate GRS80 geodesic probes confirmed true east/north at the local origin; all four AOI corners round-tripped within 1e-10 degrees.
- All three actual OSM routes had exact directed source graph edges, preserved node sequences, and reproduced the planner's deterministic results. Their approximate lengths are 30.19, 38.13 and 32.64 km; no straight-line invented network edge was used. This does not verify turn restrictions, current legal access, road-surface geometry or bridge/tunnel deck elevations.
- The actual comparison report reproduces its explicitly subjective context preference order (3, 1, 2), retains measured 25 m resampling loss, and selects no complete engineered route because hard geometry failures override every soft score.
- Twelve actual proposed compressed layouts reproduce deterministically, retain source endpoint Z and yaw/XY-only placement, and preserve every original geometry rejection. None is applied or runtime-ready; planar anchoring alone does not establish a junction.
- Source-versus-analysis comparison covered all 2,448 scene records, all 1,355 source DAE payload hashes and all 69,337 forest placements. Independent yaw/XY formula reconstruction matched the forest hashes exactly. The analyzed spatial derivatives preserve Z, matrix vertical rows, source scale and collision fields. Unsupported records remain explicitly blocked rather than dropped.
- Both original TerrainBlocks remain blocked for proposed nonzero yaw. No terrain resampling, replacement or source Z adjustment was introduced.
- Actual partial02 exported road geometry has 264 vertices and 524 triangles. Every undirected edge has valence two. All 688 exported side-terrain triangles have zero area inside the generated road-lane footprint, so terrain cannot serve as a hidden road-support floor in that footprint.
- The partial component has four generated meshes, four explicit project-authored materials, 51 generated example vegetation placements, no second playable level, no original stage ZIP dependency and no added global Forest manager.
- All 1,969 accepted registry resource records remain exact; five generated records were appended.
- An independent clean rebuild under this QA directory produced the exact same 97,115-byte ZIP as partial02: `7554b24d7a1c2dbfabedc7eebd4c9270d12f30a340edc5be824a51788a9dd04e`.

## Scope limits and findings

1. **Required release blocker:** both nonzero-yaw TerrainBlock transforms lack accepted native preservation semantics. The current release gate correctly refuses to produce a runnable combined rotated world.
2. **Orientation remains Proposed:** multi-curve rigid-fit agreement is useful evidence, but equal normalized arc length and same-sign turning maxima are not independently named landmark matches. The source AI line remains supporting evidence. Do not present the fitted yaw as final geographic artistic approval or survey precision.
3. **Whole-route generation remains blocked:** all full raw GIS alignments/compression candidates that violate declared grade/radius constraints must remain rejected. The 1.073 km partial does not establish a complete Akina–Akagi connection, source-edge seams, source-stage altitude calibration, protected-object clearance or full-width road feasibility.
4. **Vegetation root contact Unknown:** generated tree Z follows unadapted DEM while shoulder terrain may be adapted. Root placement/visual contact is not established for a native candidate and must be checked before staging. No individual tree/species ground-truth claim is supported.
5. **Native status Unknown:** solid material colors and static closed topology do not prove engine material binding or physical contact. The package deliberately has no `main.level.json` and is labelled `NOT_RUNTIME`.
6. **Preview review:** the three diagnostic PNGs were visually inspected. Their labels clearly identify proposed fitting and partial/native limits. The partial 3D panel is small and some Z tick labels overlap; the plan/elevation panels remain readable. This is a report presentation limitation, not geometry evidence.

## Reproduction

Run from the repository root, using ordinary PowerShell. These commands do not launch BeamNG:

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -m unittest discover -s tests -p 'test_p32*.py' -v
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' reports/p32_independent_qa01/verify_actual.py
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' tools/p32_world.py verify --output 'D:\NotSoJapanToge_Geodata\p32\build\partial02'
```

`repeat_build_output.txt` records the actual clean-build command result. Its output directory is retained evidence: do not overwrite or delete it. Use a new QA output path if a future implementation changes.
