# P3.2 implemented GIS pipeline

**Verified by test:** `tools/p32_geodata.py` implements bounded cached acquisition, RGB elevation decoding, fallback with source mask, streaming MLIT ZIP/GML parsing, clipping, land-use rasterization and raw hash audit. `tools/p32_geo_frame.py` wraps established PROJ operations; Rasterio/GDAL handles rasters, Shapely handles polygons, NetworkX handles graph searches. No custom projection or GIS raster codec replaces those libraries.

The user-approved isolated interpreter is `D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe`. Its exact freeze is retained beside the environment and in `configs/p32_gis_requirements.lock.txt`. Python global configuration and BeamNG are untouched. Store raw and processed bytes on D:, retain immutable downloaded payloads, and choose a fresh versioned store for changed acquisitions. Normalization functions rebuild processed products in the chosen store; do not use them to overwrite the frozen `p32` dataset after changing inputs.

Processing contract:

1. Bounded requests record URL, response metadata, acquisition time, bytes and SHA-256. Cached differing payloads are rejected. Failed/no-data tiles are evidence.
2. Decode signed centimetre PNG values, preserving missing data as NaN. Encoding precision is not terrain accuracy. Mosaic DEM5A then documented fallback; band 2 identifies contributing source.
3. Retain OSM way/node identities and tags. Reconstruct topology before any geographic clipping. Do not join merely crossing lines.
4. Parse the two required MLIT mesh packages, retain source feature categories and rasterize the actual geographic land-use lattice. No nationwide download.
5. Transform horizontal coordinates with EPSG:6677, `always_xy=True`, then rotate into a local true-east/north-at-origin frame. Origin is `[139.0,36.48]`. Native EPSG axis order is Northing/Easting; API order is explicitly Easting/Northing. Pointwise meridian convergence remains available; north is not globally parallel across the study area.
6. Sample original GSI pixel centers through the nearest containing raster cell, without fabricating gap values or bridge heights. No vertical transformation accompanies horizontal projection.
7. Emit parent hashes, CRS/axis metadata and diagnostic plots. Raw, source-stage, proposed placement and generated-design coordinates remain distinct.

Reproducible commands from the repository in native PowerShell (offline audit/verification use the cache):

```powershell
$py = 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe'
$env:MPLCONFIGDIR = 'D:\NotSoJapanToge_Tools\p32_mpl_cache'
& $py -B tools/p32_geodata.py audit --store D:\NotSoJapanToge_Geodata\p32
& $py -B tools/p32_world.py verify --output D:\NotSoJapanToge_Geodata\p32\build\partial02
& $py -B -m unittest discover -s tests -p 'test_p32*.py' -v
```

For a **new** bounded store, `p32_geodata.py acquire`, `coverage`, then `normalize` perform acquisition/probes/processing. Existing request limits and bbox apply. Do not regenerate completed native sessions or silently refresh current OSM data under an old hash. Full test/QA scope and exclusions are in `P3_2_VERIFICATION.md`.
