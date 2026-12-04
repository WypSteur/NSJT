# Asset conversion pipeline — bounded carG implementation

**P2.2R follow-up:** new `p22_dae.py` preserves the source serialization outside seven approved attribute-value spans, and `p22r_import.py` prepares a raw-source/derivative comparison fixture. See `P2_2R_COLLADA_IMPORT_FIX.md`. The prior full-serialization implementation is archived as `p22_dae_v1.py` and explicitly selected by historical `p22_import.py` so failed packages remain reproducible. Canonical registry/material/DDS identities and the single-world architecture are unchanged. Native acceptance of the revised candidate remains pending new approval/test; the v1 pipeline description below is retained history.

2026-11-08. **Preparation record — implemented / static verification only at build completion.** No game launch or runtime staging had occurred at that point; the subsequent approved failed test is recorded below. Source ZIPs are read in memory; generated private resources are written only under a new ignored `build/p22_canonical/<build>` directory. Existing outputs are never overwritten. No external exporter, Blender re-export or mesh optimization is used.

**Subsequent native test failed:** the generated prefixed-namespace DAEs were rejected at XML import; static parsed-tree preservation did not establish native serialization compatibility. See `P2_2_CARG_RUNTIME_RESULT.md`. The implementation below is the preserved failed candidate, not a production-ready importer. No converter/build edit or retry was performed during failure review.

## Processing and dependency closure

1. Check original archive SHA pins; reject ambiguous member/case aliases and unsafe paths.
2. Reuse the existing actual-consumer reader to locate the single carG scene, complete DAE, exact Material JSON definition and resolved DDS payloads per pilot.
3. Parse material JSON with duplicate-key/nonfinite rejection; enumerate typed stage texture references. Preserve every other property. Unknown symbolic/path dependencies fail closed.
4. Register DDS payloads with exact bytes and interpretation suffix. Copy unchanged payload bytes once per compatible canonical resource.
5. Register complete materials using canonical texture IDs; emit unique dictionary/name/mapTo identities and relocated texture paths. Preserve Akina opacity and Akagi omission.
6. Register distinct mesh derivatives with canonical material dependencies; apply only explicit typed COLLADA identity/reference rewrites.
7. Emit four separate scene instances: original flags and labelled visibility instance for each source. Keep original rotations, scale, collisionType None, decalType None, instance-render data and other source attributes. Add translation only; preserve source-to-generated placement history.
8. Generate a new level hierarchy/spawn, template environment and labelled diagnostic support floor. No original level controller, source terrain, road or forest is claimed to be imported by this tiny fixture. Those classes are outside prototype scope, not silently discarded from a full-stage import.
9. Validate actual DAE → material → cooked texture and scene → shape/name/ID/parent/spawn references. Inspect accepted base-game definitions and declared transitive files. Reject source-stage VFS paths in runtime content.
10. Seal registry, mapping, comparisons, graph, resource counts, package entries and file hashes. Package sorted entries with fixed ZIP metadata/compression settings. Rebuild from original source bytes and the persisted registry during verification.

Source materials reference `.color.png`, `.normal.png` and `.data.png` logical names; archives supply their cooked DDS counterparts. Relocation retains those suffixes and the PNG logical reference while packaging byte-identical DDS. No conversion/recompression of texture payloads occurs. This follows the official [Texture Cooker usage-in-mods convention](https://docs.beamng.com/modding/materials/texture_cooker/); native resolution of the new paths remains a runtime gate. [Material mapTo documentation](https://documentation.beamng.com/modding/file_formats/materials/) defines its relation to mesh material names and requires preservation of unrecognized fields. Documentation checked 2026-11-08; installed target is 0.40.5.

## COLLADA preservation guarantee

`p22_dae.py` accepts only the observed bounded static COLLADA 1.4.1, meter/Z_UP dialect. For each original single-material chain it changes exactly seven attributes: material name/id, effect ID, matching instance_effect URL, primitive material symbol, instance_material symbol and target. The verifier reconstructs that exact change set and compares every element, attribute, text and tail. All float-array lexical payloads, indices, accessors, UV0/UV1, normals, colors, matrices, node names/order, primitive topology and LOD/billboard relationships must remain identical. Even numerically equal reformatting of a protected array is rejected.

XML declaration/namespace/empty-element serialization may normalize; source bytes therefore differ by more than a binary string substitution. Preservation is based on exhaustive parsed values and exact allowed typed deltas, not triangle counts. Both source DAEs have empty image libraries and embedded color-only Lambert effects; BeamNG appearance comes from their external runtime Material definitions. The converter explicitly rejects unfamiliar libraries/attrs, images/samplers, external URIs, extras, controllers, animation, malformed numeric/index/reference structures, comments/DTD/entities/processing instructions and unsafe identity maps. It does not remove or simplify them. Support for another feature requires a parser/verifier extension plus actual-source tests first.

Source carG instances are collision-free props. No physical-contact equivalence is claimed by their conversion or support floor. Future road conversion must preserve collision geometry/configuration and ground-type assignments, then repeat actual contact tests. Full-stage source skin data or specialized COLLADA cannot be fed through this bounded converter without explicit support.

## Reference adapter coverage

| Resource/reference class | Current status |
|---|---|
| carG DAE identities, Material JSON stages, DDS refs | Implemented, source-to-generated verified |
| carG TSStatic shape, scene identities/parents, spawn metadata | Implemented; translation-only, original rotations/settings |
| Template environment/floor/base-game declarations | Installed byte/definition inspection; native registration Unknown |
| Full-stage scene remapping, AI nodes and forest placements | Prior deterministic preparation reused; not self-contained import yet |
| Forest managed definitions/type references/material consumers | Designed typed registry adapters; not converted in this prototype |
| Terrain binary/material associations | Preserve actual source representation; conversion/ownership outstanding |
| Checkpoint/gameplay/controller/global material references | Analyze behavior contracts, then supported adapters; no lexical bulk replacement |
| Nonzero yaw and arbitrary unsupported DAE features | Rejected until independently verified support exists |

The scene compiler must never merge placed instances when resources deduplicate. Existing full-stage tests retain forest counts/type relationships, AI widths, source collision flags and deterministic names/IDs; these remain evidence for future adapters, not proof of native full-stage behavior.

## Outputs and reproducibility

The ignored build contains `registry.json`, `manifest.json` (complete sources, typed rewrites and placements), `mesh_verification.json`, `dependency_report.json`, `deduplication_report.json`, `base_game_dependencies.json`, `files.sha256.json`, the `levels/japan_p22_canonical/` tree and `japan_p22_canonical.zip`. The runtime ZIP contains only that new level; mapping/source reports remain outside it. No original stage ZIP is a runtime dependency. Base-game engine/shaders/vehicles and explicitly inspected environment/floor/spawn resources are accepted dependencies; this does not mean a standalone game executable is packaged.

```powershell
python tools/p22_base_game.py --template 'D:\SteamLibrary\steamapps\common\BeamNG.drive\content\levels\template.zip' --output reports/p22_canonical_preparation/base_game.local.json
python tools/p22_import.py build --sources '..\Initial D The Arcade Map Ports' --template 'D:\SteamLibrary\steamapps\common\BeamNG.drive\content\levels\template.zip' --base-game reports/p22_canonical_preparation/base_game.local.json --output build/p22_canonical/reproduction01
python tools/p22_import.py verify build/p22_canonical/reproduction01
```

Use a new output name when reproducing; never delete evidence to rerun. The reviewed candidate is `prototype02`, followed by `prototype03` with `--registry-in build/p22_canonical/prototype02/registry.json`. To make another comparison, use that registry and a new output such as `reproduction02`. Exact command/results and independent comparisons are recorded in `reports/p22_canonical_preparation/verification.local.json` and QA. `prototype01` is preserved failed dependency-report ordering history, not the runtime candidate.

Deterministic package bytes are verified on this Python/zlib environment. Compression implementation versions can affect ZIP bytes across environments; payload/registry identities remain independently hashed. RAM, VRAM, FPS, load times and native LOD/precision behavior are Unknown. Measured byte savings concern uncompressed stored DDS only, not GPU memory.
