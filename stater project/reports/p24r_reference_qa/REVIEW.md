# Independent P2.4R original-reference review

2026-11-13. Read-only source/session review; no staging, launch, profile change or accepted-build edit. `python reports/p24r_reference_qa/review.py`: **34/34 checks Passed**. Raw log SHA-256 `a8231d791226568cec491e1a49ac1e9f9d4174d463a8f704313c4c8c3d597ae5`.

## Actual selected terrain material

**Observed / independently verified from raw log:** One TerrainBlock `theTerrain` (id18320), source `terrain.ter`, squareSize14, maxHeight0, materialCount1. Its actual `getMaterial(0)` record is id18282, internalName `ASPHALT`, groundmodelName `ASPHALT`, source persistentId `51011c0e-adbb-44f0-8f9e-6d4592296b43`, diffuseMap `/levels/gameproject_akina_day_dry/art/terrain/LookImTerrainLOL.dds`. `getMaterials()` independently returns the same object and fields. The native file provenance is the original Akina terrain `main.materials.json`; the diffuse payload exists in the source ZIP.

The foreign `levels/st_kamuro_judge/art/terrain/LookImTerrainLOL.dds` variant is globally registered as a distinct native object id18283, but is absent from the direct terrain material vector. Both original JSON definitions share internalName and persistentId; native registration emits the internal-name collision warning and the foreign native object's persistentId is empty. Thus **the actual source selection is established for this session**, rather than inferred from global registration or texture existence.

**Supported canonical disposition:** Keep the source terrain binary and its `ASPHALT` reference; register exactly one source-equivalent canonical TerrainMaterial using the selected Akina fields and canonicalized existing diffuse payload. Retain the foreign definition as provenance, excluding it from active registration for this dry-freeroam candidate. This avoids reproducing the actual source identity conflict. Future multi-terrain isolation remains a separate requirement; the observation does not endorse load-order coincidence.

## Environment observations and limits

Three source CloudLayers are present. `testclouds1` exposes `cubemap0` and `cloneOrigin` in dynamic metadata, absent from its reflected native static field list; both values are empty at capture. This supports classifying them as dynamic source metadata rather than demonstrated native CloudLayer resource slots. It does **not** prove arbitrary Lua code could never consume them, or establish effective cloud rendering.

The bounded SFX track-set enumeration observes3307 objects, no exact named Airplanes match. Source SFXEmitter exists but its observed `track` is empty. Audible playback, precise event availability and emitter binding remain **Unknown**; they are not verified dependencies merely because enumeration was callable. No unsupported introspection or playback was attempted.

## Diagnostics and integrity

The raw1675-line log has29 E and18 W records. All29 E records partition into25 D3D12 allocation diagnostics at shutdown and4 source-controller deprecation/trace records (two deprecated `TorqueScriptLua.getVar` calls plus two trace headers). The18 W records include the one terrain identity collision, ten transient-pool diagnostics, four swap-chain extent warnings, one inactive-achievement platform warning, one freeroam spawn-signature warning and one cloud-noise-cache procedural fallback. No logger refusal or native logger/import error was found. These are actual source-reference observations, not claims that every warning is harmless or caused by the map.

Exit0, expected `terrain01/current` isolation, D3D12 device, disabled command listener and inactive Steam backend are observed. The only active package is the exact hash-pinned original Akina ZIP; the staged logger matches its pin. Both authorization flags are false and both launch budgets are0.

Recomputed all13 source archive hashes/sizes/timestamps,6514 retained prior evidence hashes,49 frozen toolchain/reference hashes and27 installed file/member records: Passed. Protected before/after content and file sets match; timestamp changes are confined to the permitted identical-byte global INI. Current protected contents still match the session closure. Historical November9/13 drift is neither restored nor attributed.

**Unknown:** Terrain physical contact/friction, correctness of the future generated canonical TerrainBlock, full behavior equivalence, audio playback and effective cloud rendering. This reference had no new driving acceptance criterion. A future self-contained stage test needs its own pinned package/profile and renewed approval.

Machine-readable checks and diagnostics: `review.local.json`. The coordinator's parsed observation was independently reconstructed from the frozen raw log and compared exactly.
