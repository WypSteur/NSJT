# P4.0R — Regenerated rural environment

Status, 2026-12-02: **actual deterministic environment generated; full visual/contact acceptance Unknown**.

The original P4.0 zoning/parcels/vegetation generator is reused unchanged. Every new height, normal and slope is sampled from actual successor mesh triangles, not from the intended analytical terrain function or obsolete foundation.

| Actual output | Earlier P4.0 | P4.0R qualified06 |
|---|---:|---:|
| Procedural parcels | 722 | 2,265 |
| Parcel area | 2.57629 km² | 8.805545 km² |
| Generated vegetation | 4,579 | 4,351 |
| Generated Forest aliases | 6 | 6 |
| Original Forest placements | 69,337 | 69,337 |

These parcel boundaries and plant distributions are generated design data. MLIT land use guides broad zoning; geographic mapping residuals preclude claiming precise observed farms, drainage or individual tree locations. Unknown land-use coverage is not assigned invented properties.

The base regeneration produced 4,364 placements from 7,896 candidates. Recorded rejections include separation, fields, missing mesh surface, protected/road/water areas and slope. Six source-qualified aliases retain original shape, material, wind and physical definitions. Original instances are never merged by shared mesh identity.

## Targeted generated-only correction

Independent actual geometry review found small BushA cards intersecting terrain at their upper geometry. `tools/p40r_environment.py` samples actual source highest-one-percent vertices and upper-edge midpoints after node/instance transforms. It rejects a new placement when actual terrain is more than 0.03 m above those samples.

This finite suitability rule rejects 13 plants with independently reproduced burial of 0.0500–0.2992 m. It does not declare all remaining terrain/card contacts acceptable. Original alpha textures, geometry and placements remain unchanged.

`environment_qualified06` preserves every retained Forest row byte-for-byte, with explicit previous/current ledger indices. Parcels, zoning, type definitions and configuration remain identical to `environment_seed05`. Independent subset proof permits reuse of its zero newplant-to-source/road intersection result; no displaced or rescaled replacement plants are introduced.

## Provenance and limits

Actual files are under `D:/NotSoJapanToge_Geodata/p40r/environment_qualified06`; original regeneration remains in `environment_seed05`. Manifests pin all payloads and the terrain input. Builder checks those pins before compilation.

Remaining unknowns include lower/middle card contacts, 34 earlier upper-bin contacts, alpha/LOD/wind appearance and generated alias native registration. Root height alone is not full vegetation acceptance.

The independent visual road layer remains unchanged numerically: 101 noncolliding asphalt/marking instances, 39,820 vertices and 53,972 triangles; 6 mm asphalt and 10 mm paint offsets remain experimental native appearance parameters. No groundmodel or physical road modification occurs.
