# P2.5 complete Akagi forest and terrain implementation

Observed original Akagi: 25,313 placements in 15 forest partitions, 15 TSForestItemData definitions, one Forest record and one TerrainBlock. The existing P2.2 pair preparation is verified against every original Akagi placement at its recorded `[4760.9279,0,0]` translation. This is reused evidence, not a new general inventory.

`tools/p25_forest_terrain.py` emits deterministic bytes into the caller's unified authored level. It preserves all original Akina forest files byte-for-byte and its 20 managed type entries field-for-field, then appends all 15 Akagi types and 25,313 placements. The combined totals are 69,337 placements and 35 types/partitions. Shape-resource deduplication cannot remove or merge placements. Positions receive only the configured translation; rotationMatrix, scale, ctxid and unknown fields remain unchanged. Nonzero yaw is rejected because the accepted source rotation flattening convention is not independently verified for general rotations.

The caller owns the single Forest manager, scene names and registered canonical identities. No fallback type identities are invented. The compiler rejects missing canonical shape paths, name collisions, bad positions, invalid source hashes and unsupported terrain metadata.

## Terrain identity-only derivative

Original Akagi terrain is `.ter` v9, 256², all stored heights 16,384 and all layer indices zero. Its binary is byte-identical to original Akina terrain. Source position is `[-752.116699,3202.08301,-155]`, squareSize14, maxHeight0, and near-identity source rotation is preserved by the scene caller. The sample-grid horizontal extent is 3,570m, while 256 complete cells cover 3,584m; these numerical conventions are recorded separately from unmeasured native outer-edge collision.

Both source ASPHALT TerrainMaterial dictionary entries are retained as exact provenance. The local Akagi variant's shader/ground fields equal the directly observed Akina variant, and its 516-byte DDS payload has identical SHA-256 `e25371ff5c356eba09046e1646e2449c22051c7f4f449db6b4cac4efe4dd795c`. This supports an explicitly labelled project-owned equivalent for the technical coexistence fixture. It does not prove original Akagi's selected native pointer or universal obsolescence of the other definition.

An explicit policy is required to activate a generated TerrainMaterial. The registered canonical name becomes its unique internalName; its persistent identity is deterministically namespaced and groundmodelName remains `ASPHALT`. A separate registered terrain derivative path is mandatory. The original source binary is also retained unchanged.

`rename_terrain_material` parses and validates the original encountered v9 schema and edits only its one-byte string-length and UTF-8 material identity span. The first **196,617 bytes**, including version, dimensions, height array, layer array and material count, remain byte-identical. No height conversion, normalization, hole, collision or layer edits occur. Metadata `materials` and `datafile` references follow the new identities. The original optional exported-heightmap pointer stays in exact source provenance; it is not fabricated.

The new `art/terrain/akagi.materials.json` bridge contains exactly one namespaced definition. It does not overwrite accepted Akina's ASPHALT definition or terrain files. Native registration, material attachment and collision acceptance remain Unknown until separately authorized runtime testing.

## Multiple TerrainBlocks and global ownership

Installed `lua/ge/extensions/editor/terrainEditor.lua:1047–1060` enumerates TerrainBlock objects and attaches a selected one. `:769` demonstrates TerrainMaterial internal-name renaming; `:1294` updates terrain material names through `getMaterialName`. These are format/reference evidence; this compiler does not execute editor APIs.

Installed `core/terrain.lua:9–18` caches the **first** TerrainBlock for its convenience height/normal queries. This is a concrete helper-routing limitation, not proof that native render/collision cannot support another block. The authored world controller must not assume those helpers select the correct stage; later code needs an explicit TerrainBlock context. The first coexistence runtime should inspect both blocks' material lists and relevant terrain contact. The second terrain is retained, never removed to bypass this uncertainty.

The [official TerrainBlock documentation](https://documentation.beamng.com/modding/levels/level_classes/terrainblock/) describes preserved terrain size/position fields; the [terrain-format documentation](https://documentation.beamng.com/modding/levels/level_formats/terrain/) describes material lookup names and optional metadata. Neither is treated here as native multi-terrain collision acceptance.

Every Akagi LevelInfo, ScatterSky, TimeOfDay, CloudLayer and Forest source record is returned to the caller in an explicit global-ownership ledger. Stage-local SFXEmitter, precipitation and wind records remain separately listed for scene compilation. One accepted Akina-owned world environment is a documented technical policy; original Akagi environment records must be retained as provenance/adapted contracts, not silently discarded or executed as competing managers. The compiler never runs either source CK controller.

## Verification

```powershell
python -m unittest discover -s tests -p test_p25_forest_terrain.py -v
```

Eight actual-source tests pass. They compare all 25,313 Akagi placements and 20 accepted Akina forest partition payloads, all 35 type relationships, terrain protected-prefix preservation, namespaced material lookup/ground identity, retained duplicate provenance, deterministic guarded policy and negative malformed/ambiguous inputs. This is static verification, not rendering or physical-contact proof.
