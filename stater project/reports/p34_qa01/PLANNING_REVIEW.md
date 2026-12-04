# P3.4 independent fixture planning

2026-11-25. **Observed read-only planning evidence; native contracts remain Unknown.** This is a temporary diagnostic proposal, not a new complete-world release. No staging, launch, source/archive modification, profile/install change, original controller execution or audio playback occurred.

## Minimum self-contained scene

The accepted P3.1 ZIP has no physical `main.level.json` member. Its actual hierarchy starts with `main/items.level.json` containing `MissionGroup`, then `main/MissionGroup/items.level.json` and a `PlayerDropPoints/items.level.json`. Write fresh tiny project-owned info/controller/environment records rather than copying accepted info (which references four source spawns/previews) or the huge accepted environment/controller tree.

Use one source TerrainBlock reference and one exactly composed XYZ/yaw instance, separated footprints, original squareSize/maxHeight and small near-identity matrix deviations preserved. If both stages are tested concurrently, disclose the original terrain material-name collision: both original terrain binaries request `ASPHALT`, while the accepted active Akagi terrain uses a derivative with its canonical material name. Original-byte Akagi terrain is retained separately in the accepted ZIP. Concurrent original-byte terrain loading must explicitly document the chosen registration and actual bound material; it cannot silently claim both stage-specific diffuse maps survived a shared lookup.

The source terrains are flat, single-layer 256-square data. Interior heights cannot discriminate yaw. Include points in the rotated-only and unrotated-only footprints, outside both, inside both, plus boundary pairs offset from edges. Query named objects directly and retain native outside-domain results. The installed global terrain helper selects the first TerrainBlock. Compare world static collision rays, rendered footprint, direct material bindings and world bounds independently. Source material/height orientation remains Unknown if no asymmetric signal is observable; a separate labeled project-authored asymmetric control could test that signal but cannot replace source acceptance.

## Small source-qualified transform witnesses

Narrow ranking of TSStatic records omitting both position and rotation, already declaring collisionType None, against actual accepted transitive resource sizes found:

- Akina `exported/items.level.json:672`, `Mountain_tettou_2144af56_6e98f3d9`: canonical mesh `814eaa6bba8ccca44dabff07b19b43e67144ca55bd61130a5d37cecff5917a49`, four resources totaling 19,159 bytes.
- Akagi `exported/items.level.json:1080`, `net_53_2d379637_4a92bf2f`: canonical mesh `0faafe5e5b2b3cc2931d21ab0085a86e1f28e593a1162356d29dbd604040fc76`, four resources totaling 272,951 bytes.

Both retain source omissions, noncollision and `isRenderEnabled:false`. Fresh unique names/IDs/parent plus canonical shape reference are sufficient. Copy only the accepted mesh/material/texture closure; preserve those canonical payload bytes. Report position and all transform columns, scale, actual class and source omission side-by-side. An inferred identity expectation must remain separate from native observation.

For SFXEmitter, each source `level_objects/items.level.json:9` thndr_rain omits position and rotation; :6 Rain_Sound has explicit position and omitted rotation. Both are source is3D false, volume0 and scale100. For SFXSpace, Akagi `sound/items.level.json:1` (or2/3) has position `[1971.37964,1048.81726,194.596344]`, nonsquare scale `[4000,5000,1000]`, and omitted rotation. Use dry transform-only diagnostic derivatives: no source sound files/tracks/ambience, no source controllers, explicitly disabled playback with installed-supported fields, and a disposition ledger for removed resource fields. This only tests constructor-effective transform semantics, not source audio behavior.

`fixture_planning.local.json` retains exact selected source records, accepted terrain member hashes/material definitions, and exact accepted witness resource closure hashes. The package builder, final ZIP, manual logger, tests and runtime guards are not reviewed by this planning report; they require the subsequent independent artifact review.

## Preservation and future gate

This review wrote only `reports/p34_qa01`. It did not repeat broad source inventory or historical runtime audits. Future native approval must pin the new fixture/hash and recheck the installed executable, use a fresh D: profile in nonadministrator native PowerShell, and budget exactly the separately reviewed bootstrap and conditional diagnostic starts. Stop before staging or launching pending explicit approval. Failures or unresolved subsystem disagreements keep rotated-world release blocked.
