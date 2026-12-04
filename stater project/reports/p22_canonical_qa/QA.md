# P2.2 independent source and architecture QA

Client date: 2026-11-08. Read-only source analysis; no runtime, staging, game/profile modification or external upload. The new user brief authorizes private generated derivatives and supersedes the old Option A preference for this bounded experiment. All12 stages remain inside one final level. Original archive bytes must remain immutable.

## Verified by independent static test — final candidate

**Static review passed** for `build/p22_canonical/prototype02`, with a registry-reimport repeat in `prototype03`. Both actual runtime ZIPs are byte-identical SHA256`7e3f996d550e11464442b6435253f247f9cdf61068ea0eb55ae15222bed02964`,2897591bytes. They contain16runtime files,12scene objects,2source-derived meshes,2independent source-equivalent material variants plus1diagnostic-floor material, and4unchanged DDS payloads totaling16777888bytes. No source-stage ZIP or original level virtual path is needed by the generated fixture. The declared base-game dependencies remain explicitly external.

The independent stdlib checker imports no generator/converter/registry code: it reads the actual source and generated ZIPs, walks every XML value, allows precisely7material/effect reference identity changes per mesh, compares every other attribute/text/tail/hierarchy value exactly, restores generated material name/mapTo/typed texture paths and compares complete original definitions, compares exact DDS payload bytes, verifies original rotations/collision flags plus labelled visibility copies, checks parents/names/IDs/local URI references/spawns and rejects original stage VFS paths. Source archive hashes pass before and after. Detailed report: `prototype_review.local.json`.

```powershell
python reports/p22_canonical_qa/verify_prototype.py build/p22_canonical/prototype02 --repeat build/p22_canonical/prototype03
python -m unittest discover -s tests -p test_p22_import.py -v
```

Both commands passed. The focused importer suite ran12tests in4.396s. Relevant negative tests demonstrate rejection of missing required texture, mesh or material; duplicate mapTo identity; missing parent/spawn; unsupported scene class; unrecognized material path/symbol; duplicate JSON keys; forged base-game symbol declaration; unsafe output targets; nonfinite placement, nonzero yaw and scaling. Positive tests exercise actual source omission/fields, payload deduplication, complete consumer settings and persistent-registry repeat. These are static input/output and rejection guarantees, not native rendering or physical compatibility.

Historical `prototype01` contains the same content ZIP but its original self-verification failed on dependency-report edge ordering. It is retained as failed build history and is **not the runtime candidate**. The coordinator fixed deterministic edge sorting and built fresh02/03 rather than overwriting01. Earlier pending/preliminary sections below record review chronology; they are superseded by this final actual-candidate review.

**Runtime verdict remains Unknown.** In particular, raw mesh slots, global registration and ordinary source-equivalent pixels do not alone establish actual independent draw bindings. The constantwhite opacity payload finding below makes this limitation concrete. No staging/game launch, editor retry or material discriminator is authorized or performed by this review. No unresolved blocker was found for the bounded static carG prototype; forest, terrain, controllers, full-stage import and all12stage compatibility remain future work.

## Observed — independently reconstructed carG closure

`source_closure.local.json` was built directly with stdlib ZIP, XML and JSON parsers, independently of the conversion implementation. Both source archive hashes match existing pins after reading. Each carG DAE is124354bytes; exact DAE hashes differ. Each contains one geometry, one triangle primitive, five float_arrays, one geometry instance, four nodes/four matrices, one material, one embedded effect, and two bind_vertex_input elements. The five arrays include positions, normals, UV0, UV1 and vertex colors. Triangle topology, every array token/accessor/input relationship, both UV bindings, full node hierarchy/matrices, unit/up_axis and LOD-related node names must be compared. Equality of position triangles alone is inadequate.

Both library_images elements are empty. Embedded COLLADA effects contain numeric Lambert parameters, with no external image/init_from path dependencies. The external texture dependencies come from the selected Material JSON definitions, not a DAE image list. Typed material/effect IDs, their local URI references, geometry triangle material symbols and instance_material bindings form a coupled identity chain. Changing arbitrary text globally risks modifying geometry node IDs or unrelated authored text.

An independent complete source-to-source XML walk subsequently found only asset/created and asset/modified differ between the two source DAEs (2024-08-15 versus2024-08-16). Every other parsed value is equal, including normals, both UV sets, vertex colors, effects and transforms. See `source_dae_differences.local.json`. Separate generated meshes remain appropriate because their required canonical material bindings differ; no timestamp stripping or lower-level geometry sharing is needed for this first proof.

Material JSON has four Stages, version1.5, translucentBlendOp None and three materialTag fields. No explicit groundType is authored in either selected source definition. Preserve absence rather than inventing a road/ground model. Both source consumers have collisionType None and isRenderEnabled false; this prop fixture cannot validate source road contact. Label any additional visible copies and preserve original-flag copies separately.

Seven source texture occurrences resolve to four actual DDS payloads. All source fields reference mixed-case PNG aliases; no referenced PNG payload exists in the stage ZIPs. The compiled DDS members are2048×2048,12mips,DX10 headers. Shared bytes:

| Channel | SHA-256 | Payload bytes |
|---|---|---:|
| baseColor | 2aa7ab97616bfe80af908342906f6c076f75b9019fe9dd4670895d3f7e3df4c3 | 5592580 |
| normal | fda1e52cc003c7dd3882c79e279472327bf6f255a549e1c037b216b7ca8f129e | 5592580 |
| roughness | 832457ed355cf1ec479f00084b737bc703449d3429386b1263f1548001c18d4c | 2796364 |
| Akina-only opacity | de64bbd2e537cda1fdcb2f3a7e75fd9970129507442077007646b9fa6d87ad07 | 2796364 |

Source texture occurrence bytes total30759412; four unique payloads16777888; byte deduplication saves13981524 uncompressed bytes within this selected closure. Identical byte payloads and identical channel roles prove safe payload sharing for the three repeated channels. The two Material definitions remain behaviorally distinct because opacity exists only in Akina. Do not infer mesh equivalence merely from identical position triangles: their other arrays, bindings and scene semantics need independent comparison. Full DAE bytes differ and consumers must preserve independent source-qualified aliases even if some lower-level data agrees.

## Observed — base-game fixture dependencies

`basegame_closure.local.json` records exact installation archive/member/SHA256 evidence for five global definitions and19 declared direct file dependencies. It includes their transitive texture/marker source references. `basegame_symbols.local.json` preserves original definition text; `basegame_vfs_index.local.json` indexes24 root/core/assets ZIPs without mounting them.

All five definitions originate in `D:\SteamLibrary\steamapps\common\BeamNG.drive\gameengine.zip`:

| Definition | Member | Member SHA-256 |
|---|---|---|
| BNG_Sky_02_cubemap | art/cubemaps/BNG_Sky_02/materials.json | 11b36de9c60ff6c660a8219f8b49942a176e9f037db47f1dd68b78082b2a69cb |
| BNG_Sunflare_3 | art/datablocks/lights.datablocks.json | f607967baa1e7cd682e37511ae370e63827256914832c53b81eb8370dd125312 |
| Moon_Glow_Mat, NightCubemap | art/skies/night/materials.json | f1f0eb2546cc2ecf51357e91e68109dd7481eb1e1580bd2b23dea6d706c90264 |
| SpawnSphereMarker | core/art/datablocks/markers.datablocks.json | 2d5d904f6b0e3281c18d4648140c0de1ce5618158a70442c6539633dbc80316f |

BNG_Sky_02_cubemap has six actual DDS cubeFace paths. NightCubemap has six PNG aliases resolving to six DDS payloads. Moon_Glow_Mat's colorMap resolves to the installed assets/materials/sky ZIP. Sunflare texture requires an explicit installed link file: `art/special/BNG_sunFlare_3.png.link` contains `{path:'/art/special/BNG_sunFlare_3.color.png',type:'normal'}` and its target resolves to `art/special/BNG_sunFlare_3.color.dds`. A resolver limited to replacing png→dds misses this chain. SpawnSphereMarker points at `core/art/shapes/spawn_arrow.DAE`, with an embedded numeric effect/material and no external init_from texture. Its installed CDAE exists too; native engine cache selection is outside static closure claims.

Four default sky gradient PNG files exist directly, with hashes in the closure report. Template names BNG_SunFlare_3/nightCubemap differ in capitalization from installed definitions BNG_Sunflare_3/NightCubemap. Existing successful fixture conventions provide relevant runtime history, while actual registration/case resolution in the new level remains runtime evidence to collect. This is installed declared-content closure, not proof that every native shader/cache/default was traced or that global objects are registered successfully.

Installed `lua/ge/extensions/util/dependencyTree.lua` confirms typed ScatterSky moonMat/nightCubemap/gradient references and Material/Cubemap references. It is itself incomplete for newer material channel fields and cannot be used as a complete PBR dependency oracle.

## Proposed — fail-closed importer QA hazards

- DAE conversion must preserve every nonidentity subtree, including array text/counts, accessors, primitive indices/input offsets, node transforms/names and effect values. Only specifically permitted identity attributes should differ. Strip-and-compare after restoring exact identity changes is stronger than triangle counts and stronger than position-only geometry fingerprints.
- Reject unsupported XML features, dangling local URIs, duplicate IDs, duplicate normalized archive paths, external URI dependencies and unused/unrecognized material identities rather than repairing them implicitly. Check all approved reference occurrences, including triangle symbol and instance target.
- Source-qualified material keys must include archive/content identity and definition member/object key. Canonical variants must not inherit omitted fields from an earlier registered shared object. DAE bytes may be source-distinct while lower geometry arrays agree; conservatively retain separate derivatives.
- Texture semantics must include the applicable usage/color-space role, not only extension/name. Do not transcode or recompress original DDS payloads. Store exact source alias→compiled payload mapping and canonical output identity. Generated refs may use packaged actual DDS paths only as an explicit reference change; runtime must establish supported loading.
- Registry merge/addition must validate existing mapping provenance and output bytes; future imports must not silently rename established resources. Truncated hashes require explicit collision checks. No common identity without proof; unknown semantics remain separate.
- Validate every generated reference and ZIP member, detect duplicate runtime name/mapTo identities, verify all source hashes before/after build, reject path traversal and casefold collisions, and ensure actual ZIP content matches manifest/file ledger. Self-contained means no levels/gameproject_* source path remains in runtime fields or Lua diagnostics, not merely absence of ZIPs in the package list.
- Keep source materials, derivatives, DDS and detailed source metadata local/ignored. Git should contain reusable tools/tests/docs only. No runtime compatibility claim from static checks. The failed skin fixture's fallback and editor crash remain historical evidence; do not repeat Material Editor highlight as part of this prototype.

## Unknown / pending implementation review

Implementation, generated actual prototype and deterministic repeat package not yet supplied to this independent QA pass. The runtime binding result, exact pixels, stipple/LOD cause, editor crash cause, source-equivalent visual behavior, full-stage ground/collision/controller equivalence and RAM/VRAM/FPS remain Unknown. A clean diagnostic profile with only one generated self-contained package should be proposed separately; no game start or staging is authorized by static success.

## Preliminary implementation review

The new registry and DAE converter were read directly. The DAE converter's complete accepted-tree identity-only comparison protects much more than position triangles and preserves source text/numerical tokens exactly. Its unsupported-feature rejection is intentionally bounded. Registry source IDs are source-qualified, dependencies participate in semantic identity, full hash names avoid silent truncated collisions, and future import mappings can persist. Semantic material equivalence remains caller evidence; split migrations are reserved but not implemented. Engine acceptance of the resulting long material identifiers remains a runtime check.

Draft importer feedback sent to coordinator: role-to-resource dependency dictionaries and complete_semantics evidence must match the registry API; exact observed gradient field names need coverage, including sunScalegradientFile with its lowercase internal g. These are development findings pending the final actual build/review, not unresolved acceptance claims.

## Observed — effective-binding evidence limitation

Read-only Pillow decoding independently found the original Akina opacity DDS top mip is entirely255:4194304pixels, modeL,2048×2048, min=max255. DX10 format is80/BC4_UNORM. All349527compressed8byte blocks across the entire mip payload are exactly`ff00000000000000` (endpoint0=255, every index0). Thus the preserved Akina-only opacity map is uniformly white, whereas Akagi omits it. Exact metadata/material semantics differ and must remain separate, but the two definitions can render indistinguishable opacity. `opacity_discriminator_limit.local.json` records exact payload hash, header, decoded statistics and block evidence. Do not accept ordinary identical-looking cars or a white opacity debug view as proof of independent material binding.

Installed `util/materialDebugViz.lua` exports `.set(mode)` for renderer channel debug views including Material_BaseColor and Material_Opacity, without invoking Material Editor materialPreview/focus. Installed shader `postFx/materialdebug/materialDebug.h.hlsl` returns actual `material.opacity.xxx` for that flag. Its other modes include mip, roughness, normals, etc., but no exact per-draw Material object name/identity display was established. These are candidates for a separately scoped diagnostic; their compatibility/safety and actual useful discrimination are unverified. Here the source opacity is constantwhite, so that mode alone cannot settle identity anyway. Installed picker `getMeshMaterialNames()` reports mesh names, not proven shader draw bindings; replacing getMaterialNames with it would not close the evidence gap.

No suitable established non-editor renderer-facing exact Material-identity getter was found in this bounded installed-source investigation. Preserve the original source-equivalent acceptance test with no altered colors or extra mesh. If its natural rendering/log evidence cannot establish effective independence, classify isolation **Unknown**, then propose a separate explicitly labelled/approved material discriminator (or supported external GPU inspection if available) without substituting it for preservation acceptance. No such discriminator/debug code, profile or package has been implemented in this QA pass. `binding_inspection.local.json` holds file hashes and exact installed line excerpts.
