# Independent P2.1B / P2.2 conventions and risk review

Status: read-only research, 2026-11-07. No launch/staging or source modification. This report is an independent review, not runtime acceptance.

## Observed material evidence

Official TSStatic documentation identifies skin as material-target prefix remapping, including an advanced old=new list. It retains mesh geometry and needs a registered replacement target. A namespaced MI_Comn_car_A_00 skin fixture is therefore a supported proposal to test; its behavior on these assets remains Unknown. The installed editor uses obj:getMaterialNames(), but static named-Material existence alone does not establish per-instance draw binding after remapping. Do not substitute slot agreement for effective resolution or a human visual check. No globalMapTo occurrence was found by an exact read-only search through the installed Lua tree; that is not proof of absence from native code. No undocumented globalMapTo mechanism should be introduced.

Sources: https://documentation.beamng.com/modding/levels/level_classes/tsstatic/ ; https://documentation.beamng.com/modding/file_formats/materials/ ; installed lua/ge/extensions/editor/materialEditor.lua:1004 and lua/ge/server/server.lua:199-228.

The active-level server loader sorts material files then calls loadJsonMaterialsFile before scene creation. Immutable dependency ZIPs keep shapes/textures reachable, but registration remains explicit, as the accepted road-pair bridge established. Load-order alternatives can demonstrate global collision but must not become the permanent isolation policy.

## Observed scene and transformation evidence

Direct read-only JSONL parsing independently confirms 1008 Akina and 1354 Akagi TSStatic records. Each stage has one TerrainBlock, one Forest, two SpawnSpheres, one ScatterSky, one TimeOfDay and one LevelInfo. Both SpawnSpheres within each stage share the SAME persistentId. An old-ID-only dictionary cannot provide unique generated identities: remap by source ZIP/member/line/class identity, and record ambiguous references rather than silently choosing one.

Each stage has 3 SFXSpaces: Akina scales are [10000,10000,1000], Akagi [4000,5000,1000]. Non-road bounds, sound regions and global sky coverage can overlap despite separated road AABBs. Pair-gap placement must not be reused without full bounds evidence.

Official Forest documentation states that placements are searched under the active level; the Forest object transform does not move items. Remap every placement type together with its managedItemData internalName, and apply rigid placement to pos and rotationMatrix while preserving scale and all item properties. A single generated manager plus explicit merged data is a proposal requiring full-stage runtime checks, not automatic behavior inherited from the source ZIPs.

Sources: https://documentation.beamng.com/modding/levels/level_classes/forest/ ; https://documentation.beamng.com/modding/levels/level_formats/forest/ .

Both original TerrainBlocks use squareSize14, maxHeight0 and a version9 size256 terrain resource. Their positions differ only in Z (Akina0, Akagi-155) before placement. The absent authoring heightmap is not proof of absent runtime terrain. Preserve .ter resources and material linkage; do not assume TerrainBlock yaw/scale behaves like TSStatic or remove terrain to make imports load. Official terrain guidance distinguishes object position from squareSize/maxHeight and normal scaling.

Source: https://documentation.beamng.com/modding/levels/level_classes/terrainblock/ .

## Observed controller hazards

Original mainlevel.lua derives levelfolder from the currently loaded mission, scans that location, writes /temp data and manipulates global names including lights, tod, theLevelInfo, Level_objects, thndr and thndr_rain. Akagi weather hooks additionally reference rainroad. Global traversal and material wet/dry edits are not isolated by namespacing scene JSON. Copying both controllers verbatim would not preserve their original scope. Any adapter or quarantine must be explicit in the manifest; source controllers must be retained as evidence and listed as unresolved functionality if not safely activated. No checkpoint files were found by the earlier P1 audit; absence is not proof of absent original arcade gameplay semantics.

## Proposed acceptance requirements and hard blockers

- One final level for all 12 stages. No region mission switching, teleportation or loading transitions. Temporary isolated fixtures are permitted only as development gates.
- For geometry/forest/road nodes/spawns: per-record provenance, original relative relationships, scale preservation and mathematically consistent translation+yaw. Test nonzero yaw even if first runtime placement uses yaw0.
- Every original source record must have an explicit disposition: active preserved, deterministic merge, manager ownership, substitution or blocked dependency. Do not label a controller-disabled/environment-substituted package an unchanged complete-stage reproduction.
- Remap scene symbols and persistent IDs using unambiguous identities; retain all references or fail closed on unresolved/ambiguous ones. Audit material/cubemap/type references separately from scene-object names.
- Runtime material, contact, forest, terrain and controller behavior stay Unknown until the targeted approved sessions run. No static FPS/RAM/VRAM estimates as measurements.

Independent engineering-output and wrapper review will follow when those artifacts exist.
