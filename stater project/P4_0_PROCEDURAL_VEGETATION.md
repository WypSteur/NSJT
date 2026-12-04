# P4.0 procedural vegetation

2026-12-01 — Deterministic placements implemented; native new-alias rendering Unknown.

The actual 35-type accepted canonical vegetation catalog is `D:/NotSoJapanToge_Geodata/p40/catalog01/vegetation.json`. It records shapes, source names, material references, all-declared-LOD local bounds and original physical/wind properties. Generation selects two tree, two bush and two low-vegetation types, reusing existing canonical shapes and textures.

`environment02` adds **4,579 placements: 2,588 trees, 1,463 bushes and 528 grass/low-vegetation instances**. Clustered candidates vary with land use, slope, elevation, road proximity and local density; generation is seeded 4001. It is not uniform random scattering. Of 7,826 candidates, 2,553 were rejected by generated spacing, 303 by field interiors, 205 by road/protected/water masks, 93 by missing generated surface, 69 by slope and 24 by domain.

Original stage-ground protection receives a 20 m vegetation margin; the actual road lane receives additional clearance. Existing original Forest exclusion uses transformed full bounds, not only root positions. Relevant small source-prop AABBs are excluded. Larger/nonselected scenery still requires complete 3D clearance before readiness.

Rotations retain the native verified column convention `[cos(yaw),sin(yaw),0,−sin(yaw),cos(yaw),0,0,0,1]`, with scale kept separate. Generated records retain supported metadata and exact source shape/type associations. New type aliases preserve original physical/wind fields; they receive independent names and, if present, independent persistent IDs. This does not establish new Forest material behavior merely from earlier TSStatic tests.

The current canonical overlay has six separately registered generated types and six corresponding complete NDJSON `.forest4.json` files. Filename/type correspondence is checked. One inherited Forest manager remains; original 35 definition values and every original forest member are preserved. Expected counts are **41 types and 73,916 placements**, comprising 69,337 unchanged originals plus 4,579 generated placements. Source plants are never merged or thinned.

The complete generated placement ledger, alias mappings and member hashes make the layer independently removable by rebuilding without it. No deletion of old outputs was performed.

Nine environment tests and 13/13 byte-identical repeat files support the static implementation. New Forest registration, native plant appearance, actual collision and performance remain unverified. Full source canopy/scenery contact is a mandatory remaining gate.
