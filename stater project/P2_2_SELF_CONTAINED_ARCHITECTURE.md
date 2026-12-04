# P2.2 — One authored world, self-contained imported assets

2026-11-08. **Decision:** original stages are immutable source repositories. The production target is one independently authored BeamNG level with all 12 stages and all connecting environments in one coordinate system, physically connected for uninterrupted bidirectional driving. No region missions, map switching, portals, teleportation or loading transitions. Internal resource packages/culling/LOD do not create additional playable levels.

**Subsequent runtime result:** the approved self-contained carG session exited0 but **failed** at native generated-DAE XML import; four NoMesh fallbacks replaced the intended props. Independent material definitions registered correctly, while effective intended binding remains Unknown/unexercised. See `P2_2_CARG_RUNTIME_RESULT.md`. Both starts are consumed; the static architecture/preparation evidence below is retained, not a native compatibility claim. No retry or full-stage progression is authorized.

**Preparation scope:** implement and statically verify only the Akina/Akagi carG conflict prototype. At preparation exit no runtime profile, staging or game start had occurred; the separately approved session and failure are recorded above. No connector or landscape generation occurred. Private imported/derived assets stay outside Git. Rights remain Unknown for modification and redistribution; the user's local experiment instruction is not a license grant.

## Evidence retained

P0/P1 archive inventory, complete pilot geometry and dependency graphs, endpoints, original-map runtime baselines, P2.1 road-pair result and P2 geographic foundation remain valid within their stated scopes. The seven-material road pair demonstrated basic contact on both disconnected patches in one level. It did not verify complete stages or seamless driving between them.

P2.1B observed a hybrid shared `MI_Comn_car_A_00`: Akagi common maps plus Akina opacity. P2.1C registered independent definitions but produced NO-MATERIAL/incorrect appearance before a Material Editor crash; effective skin isolation remains Unknown. Neither loading order nor unproven skin isolation is a production prerequisite for this architecture. These histories and all completed profiles are retained unchanged.

The prior full-stage preparation retains 2,448 scene records, 69,337 forest placements and 35 forest types. Reuse its source catalogs, reference analysis, translations, deterministic IDs and preservation tests. Its dependency-based metadata candidates remain historical, unstageable preparations, not new self-contained levels.

## Recommended architecture

1. Read pinned archives; inventory resources and source-qualified subresources without modifying them.
2. Resolve typed dependencies and compare payload plus complete applicable semantics. Keep uncertain equivalence separate.
3. Persist versioned canonical IDs and aliases. Share independently equivalent components, not placements.
4. Emit verified identity/reference-only derivatives into a project-controlled asset tree.
5. Compile a unified scene with independent instances, stage transforms and explicit reference remaps.
6. Own world systems centrally; preserve/adapt useful stage behavior through documented contracts.
7. Reject unresolved required references or unsupported conversions. Seal manifests and deterministic package bytes.
8. Validate in the target engine under an independently approved native test. Static verification never substitutes for rendering/contact evidence.

| Aspect | Previous Option A: mounted original stage ZIPs | New self-contained import |
|---|---|---|
| Runtime assets | Original virtual paths remain dependencies | Imported payloads resolve inside project package |
| Shared material identities | Conflict requires supported instance isolation or source cooperation | Generated slot/name/mapTo identities explicitly agree |
| Source preservation | ZIPs and original slots unchanged | ZIPs unchanged; derivative identities may change under verification |
| World behavior | Original current-level/controller assumptions need adaptation | One owned world coordinator; stage behavior contracts ported selectively |
| Storage | Avoids copying assets; repeats resources across mounted sources | Local derivatives cost disk; verified texture sharing recovers some duplication |
| Engineering risk | Native global registration and consumer-specific scoping | Strict conversion, typed closure, native derivative import and maintenance |
| Rights | Local dependencies do not establish permission | Self-contained technical success still confers no redistribution rights |

## Unified systems and full-stage requirements

Use one LevelInfo, time/sky/weather/lighting owner, coordinated environment/audio and spawn/gameplay systems. Do not concatenate mainlevel.lua. The source CK controllers derive current-level paths, enumerate materials globally and refer to reserved globals; preserve their useful wet/dry/ground and gameplay behavior as explicit outstanding contracts. Do not quietly discard checkpoints or unsupported behavior: P1 found no packaged checkpoint objects, while source controllers contain editor/save leads; semantics remain Unknown.

Forest resources and placements stay separate. The existing 69,337 placements retain source type identity, rotation, scale, wind/physical type attributes and transforms. A canonical type may share a mesh/material where verified, while every placement remains distinct. One Forest manager is proposed because installed core/forest.lua selects/caches the first manager; merged native count, appearance, contact and wind behavior still need testing. TSStatic material conversion does not prove forest, terrain or controller material conversion.

Both original terrain binaries are identical flat v9 grids (256, all heights 16384), not mountainous road relief. TerrainBlock squareSize/maxHeight/position and terrain material/ground assignments must be modeled separately. Do not remove either terrain silently or invent replacement relief. Global ownership, native maxHeight=0 and multiple-terrain behavior remain unresolved. Skybox/distant scenery bounds (including Akina's approximately ±2,048 km skybox) require explicit preservation versus documented technical substitution decisions; do not separate stages by thousands of kilometres to hide those bounds.

Scene identity is source archive + member + line, independent of duplicate source names/IDs. Reuse existing deterministic object/parent/spawn remapping. Do not infer spatial transformation from SimGroups. Translation-only stage placement is implemented in preparation; nonzero yaw remains rejected until serialized TSStatic/forest/AI/spawn composition is tested in BeamNG. No original stage mesh scaling is allowed. Expose P1 stage frames, core/background bounds, road endpoints and protected corridors to future GIS routing; do not distort stage geometry to fit geography.

## Prototype and outstanding risks

Implemented: `tools/p22_registry.py`, `p22_dae.py`, `p22_base_game.py`, `p22_import.py`; versioned config `configs/p22_canonical.json`. Source identities, dependency edges, transformations, all material fields, texture payload hashes, instances and geometry comparisons are recorded in the ignored build. See `CANONICAL_ASSET_REGISTRY_DESIGN.md`, `ASSET_CONVERSION_PIPELINE.md` and the final verification record in `reports/p22_canonical_preparation/`.

Native derivative loading, actual effective binding, appearance/LOD and any contact remain Unknown until runtime. The carG props have original collisionType None, so their support floor is explicitly diagnostic and proves no source road collision. Generated visibility instances differ only by labelled render visibility plus placement/identity/reference changes. No tint, extra diagnostic mesh or source LOD/opacity workaround is introduced.

The importer is intentionally bounded: unfamiliar DAE features/material dependencies fail rather than simplify. Full-stage scene, forest, terrain, controllers and gameplay conversion are designed but not activated. Automatic canonical splitting/migration is not implemented in schema 1; the versioned migration and dependent-rebuild procedure is specified in the registry design. No all-12 conversion is claimed.

## Observed scale and performance planning

P0's existing all-12 inventory records 7,883 DAE members, 2,752 texture files, 124 material dictionaries, 11,423 packaged files and 2,960,691,158 compressed archive bytes. These are original member counts, not canonical unique resources or residency. The Akina/Akagi preparation retains 2,362 TSStatics, 69,337 forest instances and 35 forest types. No new all-12 conversion or payload-equivalence census was run.

In the selected carG closure, seven texture occurrences total 30,759,412 bytes; four unique copied DDS payloads total 16,777,888 bytes, saving **13,981,524 uncompressed bytes**. Two meshes and two source materials remain independent; a third material is explicitly the generated diagnostic floor. The 16-file runtime ZIP is **2,897,591 bytes**, SHA-256 `7e3f996d550e11464442b6435253f247f9cdf61068ea0eb55ae15222bed02964`. Two fresh builds (the second reusing the persisted registry) reproduce it exactly. Do not extrapolate this local texture saving to all stages or GPU memory. Derivative meshes and retained source ZIPs consume additional local disk space.

Full-stage loading risks include large texture/mesh sets, unique material registrations, forest draw/placement scale, original collision triangles, huge distant scenery bounds, global environments and controller enumeration. Measure cold/warm level loads, working set, VRAM and frame times only after a runnable full-stage control exists; record game version/hardware/settings/cache state. Investigate existing LODs/culling and asset residency before proposing modifications, using repeatable viewpoints. Keep original detail and collision until a measured issue and explicit optimization scope justify a change. RAM/VRAM requirements, FPS, all-12 unique resource count and seamless-world performance remain **Unknown**.

## Verified by static test — preparation exit gate

`python -m unittest discover -s tests -v` passed **153 tests, zero skipped**, in **58.883 s**. This includes the retained scene/forest preservation tests and new registry, material/texture equivalence, DAE preservation/rejection, dependency closure, persisted-registry determinism and runtime guard tests. The independent checker imports no generator code and directly reopens source/generated ZIP/XML/JSON; its report is `reports/p22_canonical_qa/prototype_review.local.json` and review is `reports/p22_canonical_qa/QA.md`.

Final verification `reports/p22_canonical_preparation/verification.local.json` records **16 checks passed**: all 13 source archive hashes/sizes/mtimes unchanged, 992 retained history/profile file hashes unchanged, 21 installed fingerprints unchanged, 35 protected-file contents/sizes/timestamps and registry unchanged, no game process/new runtime root/session, 82 toolchain/build fingerprints unchanged, exact package/registry reproduction, no original ZIP runtime dependency and all authorization false. Installed base-game dependency member hashes are additionally checked during build verification. Snapshot coverage is the recorded protected set, not a whole-OS audit. Native PowerShell parse and read-only `-ValidateOnly` passed; neither executed a launch/staging action. `git diff --check` passed; generated third-party payloads and reports are ignored.

```powershell
python -m unittest discover -s tests -v
python tools/p22_import.py verify build/p22_canonical/prototype02
python reports/p22_canonical_qa/verify_prototype.py build/p22_canonical/prototype02 --repeat build/p22_canonical/prototype03
python tools/p22_canonical_runtime.py preflight reports/p22_canonical_runtime01/plan.local.json Bootstrap
```

## Next milestone

First run the approved-in-advance self-contained carG test with no original stage ZIPs mounted. If the level renders but effective bindings cannot be demonstrated, report Unknown and design one separate renderer-facing diagnostic, not a success claim. Once accepted, convert the already-tested road/marking chains through the same registry and prove source collision/ground behavior before the complete-Akina importer control. Then investigate forest and global ownership before a complete pair. Connectors and artistic layout follow full-stage technical evidence.
