# P2.4R — Akina terrain resolution

2026-11-13 — **Updated after the approved original reference:** native TerrainBlock attachment and the independent material vector agree on id18282, the existing Akina diffuse texture, internalName/groundmodelName ASPHALT and source persistentId. The foreign-texture id18283 is registered but not attached. Source variant selection is now Observed; canonical terrain registration/contact remain Unknown. See `P2_4R_ORIGINAL_REFERENCE_RESULT.md` and `P2_4R_CANONICAL_IMPLEMENTATION.md`. A fresh self-contained candidate is built with one active canonical terrain definition; no canonical staging/launch is authorized.

The following static investigation is retained as history. Its pre-observation Unknown conclusion led to the now-completed reference, not a second requested experiment. The unchanged earlier document is saved in `reports/p24r_reference_review/pre_result_documents/`.

**Historical static conclusion:** effective original terrain material remained Unknown; targeted native observation was necessary. No asset rebuild, registry migration, source modification, runtime staging or game start had been performed at that point.

## Proven evidence and limits

Both source entries are in `levels/gameproject_akina_day_dry/art/terrain/main.materials.json`:

| Property | `ASPHALT` entry | `ASPHALT-51011c0e-adbb-44f0-8f9e-6d4592296b43` entry |
|---|---|---|
|class|TerrainMaterial|TerrainMaterial|
|internalName|ASPHALT|ASPHALT|
|persistentId|51011c0e-adbb-44f0-8f9e-6d4592296b43|Same|
|groundmodelName|ASPHALT|ASPHALT|
|diffuseMap|`/levels/gameproject_akina_day_dry/art/terrain/LookImTerrainLOL.dds`|`levels/st_kamuro_judge/art/terrain/LookImTerrainLOL.dds`|
|Payload availability|Akina source516-byte DDS exists|No member at that external path in Akina|

The exact source definitions, member hashes, binary/scene evidence and installed excerpts are preserved in `reports/p24r_terrain/terrain_evidence.json`. The source `.ter` contains a single `ASPHALT` lookup; its heights/layers/dimensions and TerrainBlock placement are unchanged. It is the original flat terrain, not mountain relief.

**Observed:** the preserved P2.0 original-Akina log, SHA-256 `add4dddf5aaf2f40e21b5225b619a069a20155bb033845de15d8b3771c145323`, reports `TerrainMaterial::onAdd` internal-name collision at line479, before the TerrainBlock load at481. That is native0.40.4 evidence of attempted duplicate registration, not merely an untouched authoring file. It does not identify the material pointer/fields finally used. The installed target is now0.40.5; no version equivalence is assumed.

**Verified statically:** installed `lua/ge/server/server.lua:199–224` sorts material file paths and calls native `loadJsonMaterialsFile`. It does not reveal intra-file native JSON registration order. Installed editor unique-name/UUID-key handling explains how duplicate dictionary entries can be saved, but does not prove the ordinary loader's effective selection. Both definitions share filename and persistentId, so either of those alone is an inadequate discriminator. Existing texture availability, JSON key order and two registered objects are also insufficient.

The [official terrain format](https://documentation.beamng.com/modding/levels/level_formats/terrain/) confirms that `.ter` stores internal material names while TerrainMaterial definitions are separate. Its descriptive metadata and optional heightmap image do not select between these conflicting definitions.

## Direct native observation prepared

`tools/nsjtP24rTerrainReference.lua` is a manual, one-shot read-only GE extension. It guards the original mission/terrain path and exactly one TerrainBlock, then reads the material **attached to that TerrainBlock**:

- `getMaterialCount()`, zero-based `getMaterial(i)` and `getMaterialName(i)` — installed `editor/rallyEditor/drivelineTab.lua:631–640`.
- `getMaterials()` as a second read-only vector view — installed `editor/terrainEditor.lua:912–915`.
- Bound material `getInternalName()`, `getGroundmodelName()`, `getDiffuseMap()`, `getFileName()` and supported legacy texture/size getters — installed terrain code and hashed excerpts.
- Object IDs/class/name and existing persistentId through read-only `getField`; no identity creation.

Global TerrainMaterial records are supporting provenance only. The selected material's diffuse path is the discriminating source field. `tools/p24r_contracts.py` rejects observations that contain only global definitions, missing/wrong mission, wrong binding count/class, unexpected diffuse paths or changed ground associations. Its tests are interpretation tests, not fabricated runtime observations.

The logger also records bounded cloud reflection and the exact Airplanes event lookup; it never opens an editor, creates a material, calls `findOrCreate`/`getOrCreatePersistentID`, writes fields, plays sounds or saves anything. Unsupported getter results are Unknown. No standalone Lua interpreter is installed, so native Lua parsing/execution is explicitly unverified; this is part of the targeted gate, with no retry on failure.

## Canonical implementation decision after evidence

No accepted P2.4 canonical identity has been changed. The registry remains SHA-256 `305513c988f3e6ef21943f78f1f4fdf08c9c8caa596b6c02239f5ac8b114edd9`, and its existing typed terrain reservations/dependencies are retained.

| Observed native result | Supported next implementation |
|---|---|
|Direct terrain material fields match the available Akina variant and source ground association|Activate that source-equivalent canonical TerrainMaterial through a typed native material-discovery bridge; retain `.ter` lookup `ASPHALT` and binary bytes if sufficient. Retain the duplicate's full provenance and describe it as not selected by the observed TerrainBlock, not universally obsolete. Verify no controller path requires the excluded active duplicate.|
|Direct binding uses the unavailable foreign texture|Keep the exact missing required payload as a blocker. Do not replace it with the existing Akina DDS merely because its filename resembles it. A documented/approved equivalent or original payload would be needed.|
|A hybrid/unexpected material or unsupported getters prevent discrimination|Record Unknown. Compare the same capture's direct pointer and `getMaterials()` vector. If both fail, prepare a separately reviewed minimal controlled terrain-binding discriminator in generated data; do not mutate the original map or infer the winner from global registration. No extra start is authorized.|
|Future stages need different terrain definitions under the same internal name|Either share only proven-equivalent typed resources, or separately verify an identity-only binary material-name rewrite preserving every height/layer byte and spatial parameter. No such migration is implemented preemptively.|

A successful material-field observation establishes a source binding contract, not terrain contact, shader correctness, friction or full behavior. Once mandatory closure is established, the existing full-stage compiler will be updated and a fresh ignored release verified against all744 DAE/1047 scenes/44024 placements before a new self-contained Akina ZIP is pinned. No original ZIP would be a production runtime dependency.

## Verification and safety

P2.4R targeted tests:11/11 Passed. Independent QA:30/30 checks Passed; supported API evidence hashes, PowerShell syntax, unapproved-run refusal and read-only `-ValidateOnly` checked. Original P2.4 assets/builds remain unchanged; no costly conversion rerun was needed. Full P2.4's253 tests/27 source comparisons remain accepted historical static evidence, not newly claimed native results.

New current protected baseline: `reports/p24r_preparation/protected_reference.local.json` (66 files), based on fresh read-only installation/userpath discovery. The historical November9/13 drift evidence is retained; no restoration or attribution was performed. Future approved sessions compare against this new reviewed reference and their per-session snapshots.

The exact two-start approval scope is in `P2_4R_ORIGINAL_REFERENCE_PROPOSAL.md`. Stop here before staging/launch. The complete self-contained Akina runtime package remains blocked pending the targeted observation.
