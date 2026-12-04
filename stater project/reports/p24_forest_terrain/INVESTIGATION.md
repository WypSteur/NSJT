# P2.4 Akina forest and terrain compiler

2026-11-09. Observed and verified by static tests only. No game launch, profile,
staging directory, installed file, historical tool or source archive was edited.

The implementation owns `tools/p24_forest_terrain.py` and
`tests/test_p24_forest_terrain.py`. The caller owns the canonical asset registry,
material registration, exactly one `theForest` scene manager and the preserved
TerrainBlock scene record. The compiler returns deterministic in-memory bytes.

## Source preservation

The pinned Akina archive remains SHA-256
`77c4c49f70443f873c80d9c72af1a91ca44df4eca89817fd18d6e6d4d27d4b4e`.
The compiler compares every original placement/type against the existing P2.2
control preparation and checks its source-file ranges/hashes. It retains all
44,024 placements, 20 definitions and 20 file partitions in original file/line
order. It replaces only each placement's `type` string token, preserving the
remaining line text, exact numeric attributes, `ctxid` and unknown fields.
Newline separators are LF. All definition fields except the explicit
`name`/`internalName`/`shapeFile` identity rewrites are preserved, including wind,
mass, radius, rigidity and omitted fields. A per-instance ledger records source
member/line, output member/line and stable index 0–44,023 with a protected-field
hash. Resource sharing never coalesces placements or source type identities.

Current-level discovery uses `art/forest/managedItemData.json` and
`forest/*.forest4.json`, with each file stem matching its canonical type. The
[official forest format](https://documentation.beamng.com/modding/levels/level_formats/forest/)
documents these paths and the `type` to `internalName` relationship. Installed
`core/forest.lua` lines 9–16 finds/caches the first Forest class instance, so the
caller retains one manager. The installed resource checker also associates
forest file stems with internal names. The evidence fingerprint file records
the exact read-only installed files/line spans inspected.

## Terrain facts and supported limits

The original 196,625-byte v9 `.ter` is returned byte-identically at the caller's
canonical path. SHA-256 remains
`cec7446f08428f7dd5fb1bb06ccbfe4d0630c104f7e757ab3b519cef80a11104`.
The parsed grid is 256², all 65,536 stored u16 heights are 16384, all layer
indices are 0 and the one length-prefixed material string is `ASPHALT`.
The scene owner must preserve position `[-752.116699,3202.08301,0]`, squareSize
14, maxHeight 0 and the original near-identity rotation matrix without rounding.
The nominal footprint is 3,584 metres square. No terrain was generated or used
as a substitute for source road/collision geometry.

The [official terrain format](https://documentation.beamng.com/modding/levels/level_formats/terrain/)
describes native binary material lookup and a maxHeight/65536 height model.
Under that documented model maxHeight 0 yields zero local height. **Unknown:**
the installed 0.40.5 native engine's zero-height validation/clamping, actual
collision, alignment and full-stage interaction. Installed Lua exposes user
height-scale editing/import wrappers; it does not establish the underlying
native clamp behavior. The source TerrainBlock is therefore preserved exactly.

`TerrainMaterial` is handled separately from mesh `Material`. Its internalName
must remain `ASPHALT` while the original binary remains immutable; namespacing
only the object/dictionary name is possible. Changing `.terrain.json.materials`
alone cannot redirect the binary lookup. No TerrainMaterialTextureSet is
present in the actual source, and no modern PBR upgrade is performed.

## Explicit unresolved terrain registration

The source terrain material dictionary contains two entries with the same
`internalName: ASPHALT` and persistentId. The first references the present Akina
`art/terrain/LookImTerrainLOL.dds`; the second references the missing foreign
`levels/st_kamuro_judge/art/terrain/LookImTerrainLOL.dds`. Their native duplicate
resolution behavior is **Unknown**. This is not evidence that the latter is
inactive, optional, safely merged or replaceable with the first texture.

Default compilation fails on unresolved required paths and duplicate binary
lookup identities. `defer_terrain_registration=True` produces the forest and
exact terrain engineering artifacts while returning no active terrain material
definition, retaining both source definitions verbatim as blocked provenance,
setting `report.ready=false` and reporting a required typed-registration
blocker. That output cannot establish complete acceptance or runtime readiness.
The explicit provenance-only API requires caller-supplied reason/evidence and
exists to represent a supported future disposition; tests use a clearly marked
test-only disposition solely to exercise the success branch.

The missing `heightmapImage` pointer in `.terrain.json` is different: official
documentation explicitly identifies it as an optional/exported image and the
JSON as descriptive tool/debug metadata. Its original source field/value is
retained in the report with that evidence and explicit disposition, while the
active metadata omits this stale pointer and rewrites only `datafile`. Unknown
path-bearing fields are rejected. Source satview material/image closure belongs
to the root resource builder; this authoring-image evidence does not waive a
retained TSStatic's material texture reference.

## Validation

`python -m unittest discover -s tests -p test_p24_forest_terrain.py -v`

Verified by test: 12 tests passed in 26.384 seconds. These cover every actual
placement and type, protected line-text complement, byte-identical terrain,
typed binary material lookup, deliberate blocked engineering output,
determinism/source immutability, resource sharing without placement loss,
missing runtime references, source count/transform/type mutations, duplicate
resource identities and unhandled path-bearing metadata. Tests do not establish
native forest rendering, contact, wind, performance or TerrainMaterial behavior.

Generated source-derived artifacts and reports remain private/local and ignored;
rights and redistribution status remain unchanged.
