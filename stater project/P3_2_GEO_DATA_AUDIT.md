# P3.2 geographic data audit — 2026-11-20

**Verified by test:** actual bounded acquisition and processing exist under `D:\NotSoJapanToge_Geodata\p32`; this is not a source-discovery-only proposal. Study bbox is `[138.80,36.35,139.25,36.60]` in longitude/latitude. The payload-qualified audit verifies 614 cached payloads, 232,953,981 bytes. Coverage probes and their failed HTTP requests are retained separately in `raw/coverage_probes/manifest.json`; these four point-adjacent probes do not establish complete 1 m coverage.

| Acquired source | Actual retained product | Reference, resolution and limitation |
|---|---|---|
| GSI PNG elevation, 352 z14 tile locations | `processed/dem_gsi_mercator.tif`, 4096×5632, 23,068,672 valid pixels, no gaps | 22,941,413 pixels DEM5A, 127,259 DEM10B fallback; actual ground pixel ~7.683 m at 36.48°, not a 1 m DEM. Source-band mask retained. |
| OpenStreetMap via bounded Overpass query | 68,477 road ways, 456,144 referenced nodes; raw response/query/HTTP metadata retained | Snapshot base `2026-11-20T11:08:21Z`; volunteer positioning/tags, no survey precision claim. Complete touching ways retained before topology reconstruction. |
| MLIT N13 roads 2024, mesh 5438/5439 | 184,683 clipped line features | JGD2011 geographic; provider horizontal standard deviation 25 m, categorical widths, no node-link topology. Not wheel-contact geometry. |
| MLIT L03-b land use 2021, mesh 5438/5439 | 108,000 cells; 300×360 raster, no gaps | Nominal 100 m classification; actual geographic cells 1/800° longitude × 1/1200° latitude. No individual-tree, parcel or current-building precision. |

**Observed primary documentation:** [GSI elevation construction](https://maps.gsi.go.jp/development/hyokochi.html) distinguishes DEM spacing, accuracy and lower-zoom averaging, and excludes structure deck heights. [GSI catalog](https://maps.gsi.go.jp/development/ichiran.html) supplies actual PNG layer conventions. DEM1A probes were partly successful, DEM5A all four, DEM5B absent at the four probes, DEM10B all four; this justifies bounded fallback, not a universal coverage claim.

**Observed:** [MLIT N13](https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-N13-2024.html) supplies centerlines, road/state/width categories and explicitly lacks topology. [MLIT L03-b](https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-L03-b-2021.html) supplies broad 2021 land-use classification. OSM supplies the pilot's actual directed connectivity. N13 remains an independent official alignment/classification reference; its geometry is not substituted for OSM nodes.

**Rights:** [GSI terms](https://www.gsi.go.jp/kikakuchousei/kikakuchousei40182.html) apply PDL1.0 by default with source/processing credit and applicable Survey Act conditions. The MLIT selected dataset pages label open CC BY 4.0; retain dataset-specific license links in `audit.json`. [OSM copyright](https://www.openstreetmap.org/copyright) requires OpenStreetMap contributor attribution and ODbL treatment for covered database products. Processing does not remove those obligations. No public release is authorized; arcade resources retain unknown/private-local rights independently.

**Unknown:** exact tile survey epochs and cell-level vertical revision lineage; contemporary width/surface/access completeness; legal turn restrictions; actual bridge deck elevations; a complete watercourse/building-clearance overlay. No missing river or settlement geometry has been invented. GSI published heights are retained separately from uncalibrated immutable stage Z; no guessed datum offset is applied.

Authoritative hashes/URLs/HTTP records: `D:\NotSoJapanToge_Geodata\p32\audit.json`, raw sidecars and `processed/*_report.json`. Portable summary: `data/geodata_manifests/p32_bundle_v1.json`. The accepted P3.1S package and all 13 relocated original archives retain their prior hashes; relocation evidence is `reports/p32_foundation01/source_relocation.local.json`.
