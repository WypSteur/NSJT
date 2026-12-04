# P2.1B — shared car material investigation and prepared fixtures

Client date: 2026-11-07. **Current result: the authorized order_ab characterization completed; a shared hybrid material state is observed.** Allfourconsumers report Akagi base/normal/roughness paths plus retained Akina opacity, while getFileName still points to010_akina. See **`P2_1B_CHARACTERIZATION_RESULT.md`** for six screenshots,32evidence checks, exit0,6shutdown allocator errors/8warnings and limitations. Isolation is not established; skin and full-stage runtime remain untested. Both approved starts are consumed/disabled. The preparation below is retained context and authorizes no additional session. The accepted P2.1 road-pair result remains unchanged.

## Observed — the actual reachable consumer chains

Both original scene records reference a carG shape that binds exactly one DAE material slot, **`MI_Comn_car_A_00`**, through `instance_material`. Each parsed active scene has **486 triangles**, metre units and Z-up. Their numeric triangle arrays and local bounds match, but the DAE byte payloads differ. Equality of triangle coordinates does not establish identical UVs, metadata, caching or all mesh attributes.

| Evidence | Akina | Akagi |
|---|---|---|
| Original ZIP | `gameproject_akina_day_dry.zip` | `gameproject_akagi.zip` |
| ZIP SHA-256 | `77c4c49f70443f873c80d9c72af1a91ca44df4eca89817fd18d6e6d4d27d4b4e` | `8573b3f93ac05dd3aab333a59218518917544c6f3f0ec4fbcf1661bd207ff63f` |
| DAE under stage root | `art/gameproject/shapes/sm_comn_carg_00_47539089_31c6f84c.dae` | `art/gameproject/content/ind/assets/course/akagi/sm_comn_carg_00_47539089_31c6f84c.dae` |
| DAE SHA-256 | `fdad7aa0945b1f4d1faa442a1b185baa03dbb66178746b565dcff1b2c07216cc` | `9f18fd23e13dcff00258ad47c60bf81192802b554c68d78b4d1c2dc494037ce9` |
| Source scene | `main/missiongroup/exported/items.level.json:998` | `main/missiongroup/exported/items.level.json:1347` |
| Original position, m | `[951.70813,2270.22876,766.462524]` | `[1783.43945,1551.84265,437.471527]` |
| Original rotation | Nonidentity 3-D rotation including tilt | Nonidentity 3-D rotation including tilt |
| Original collision / decal | `None` / `None` | `None` / `None` |
| Original rendering / ambient | `isRenderEnabled:false`, `playAmbient:false` | Same; also `locked:true` |
| Instance data | `useInstanceRenderData:true` | `useInstanceRenderData:true` |

Source paths above are relative to `/levels/gameproject_akina_day_dry/` and `/levels/gameproject_akagi/`. Actual scene shape references retain original mixed case. Lookup is explicitly case-folded for ZIP inspection; no source path is silently rewritten. Exact records and every rotation value are retained in each private variant's `manifest.json`.

The complete consumer chain is: original exported TSStatic → original DAE active scene/material target → stage's `art/gameproject/unrealengine.materials.json#MI_Comn_car_A_00` → original mixed-case texture references → same-stem packaged DDS candidates. Both definitions use identical **object name and mapTo** `MI_Comn_car_A_00`, class `Material`, version `1.5`, tags `unrealEngine/car_killer/unrealConv`, and `translucentBlendOp:"None"`. Neither declares `groundType`; these props are noncolliding. They are not a road or friction test.

**Akina alone declares `Stages[0].opacityMap`:**

`/levels/GameProject_akina_day_dry/art/GameProject/Content/IND/Assets/COURSE/comn/Texture/T_car_A_00_D_o.data.png`

Akagi omits the opacity field. After normalizing only the stage-root component, removing this one Akina field makes the entire definitions equal. The shared base-color, normal and roughness DDS payload hashes match across stages. Akina has four nonempty map fields and Akagi three. The opacity candidate is actually present in Akina's ZIP and its hash is recorded, rather than inferred from its filename. No claim follows that this channel is visually active under the source shader settings; it is a precise **definition/provenance discriminator**, not a guaranteed visible A/B effect.

## Observed — loading scope and supported candidate mechanism

Installed 0.40.5 `lua/ge/server/server.lua:199–214` finds current-level material/script files, sorts them, then invokes `loadJsonMaterialsFile` before loading scene objects. This is the same active-level bridge mechanism already demonstrated for the seven road materials. Foreign ZIP mounting alone was not proven to register their definitions. The new fixture therefore emits only the two selected source material dictionaries in explicit active-level files, plus one separately labelled installed support material.

Two different definitions cannot simultaneously occupy the same material-object identity in a single global lookup. Both source targets also request the same `mapTo`. That establishes the namespace ambiguity; whether 0.40.5 overwrites, merges, warns, retains stale omitted fields or binds differently in native instance caches is **Unknown until this fixture runs**. The proposed A/B order fixtures characterize those behaviors. File order is deliberately controlled as evidence and is not offered as permanent isolation.

The current official [TSStatic reference](https://documentation.beamng.com/modding/levels/level_classes/tsstatic/#skin) documents `skin` prefix substitutions, including explicit `old=new` syntax, and `getTargetCount` / `getTargetName` inspection. This supports a narrow candidate for this TSStatic consumer while retaining DAE slots. The [materials format reference](https://documentation.beamng.com/modding/file_formats/materials/) connects shape targets through `mapTo` and requires unique loaded material identities. Documentation was examined on 2026-11-07; it is not a test of this installed native renderer.

Read-only scanning of installed `content/levels/*.zip` NDJSON scene members found **no nonempty TSStatic skin example**. Existing installed Material Editor call sites support `getMaterialNames`, `scenetree.findObject`, `getFileName`, `getField` and `isAutoGenerated`; no installed Lua call site was found for the two target-inspection methods. Those documented native methods are guarded with `pcall`, and failure is emitted explicitly. No undocumented registration, `remapMaterial`, console mutation or native API signature is invented.

## Implemented — deterministic private fixtures

Source code: `tools/p21b_material.py`; versioned config: `configs/p21b_material.json`, seed **2102**. Output: ignored **`build/p21b/release02/`**. Earlier `release01` is retained preparation history and is not the candidate. No original DAE, texture, ZIP, profile or game installation is written. Only derived material/scene metadata and project-authored Lua/card art enter generated packages. Third-party derived metadata stays outside Git.

All variants use new level **`japan_p21b_material`** with unique generated names/UUID5 IDs and the same four prop instances:

| Instance | Generated position, m | Change to source flags |
|---|---|---|
| `p21b_akina_original_flags` | `[-4,0,2]` | None |
| `p21b_akagi_original_flags` | `[4,0,2]` | None |
| `p21b_akina_visibility_diagnostic` | `[-4,8,2]` | **Test-only `isRenderEnabled:true`** |
| `p21b_akagi_visibility_diagnostic` | `[4,8,2]` | **Test-only `isRenderEnabled:true`** |

All four retain the complete original rotation (including tilt), implicit scale 1, original shape reference, collision/decal `None` and other source settings. Added yaw is zero; scene translation is explicitly target minus original position. The second row of props is a labelled visibility diagnostic, not an unchanged reproduction. Rendering of false-flag originals is not assumed from the accepted road result.

One **`p21b_DIAGNOSTIC_SUPPORT_ONLY` GroundPlane** at `[0,0,0]` stabilizes the entry vehicle. Its fields and exact `sg_grid_original` definition derive from observed installed `smallgrid.zip` records, with its texture dependency verified by an archived member hash in installed `content/assets/materials/baked_props.zip`. It is an explicit test substitution, not original stage terrain or collision. Its support says nothing about source-road contact. Spawn is `[0,-8,4]`; F8 free camera is appropriate for inspecting both prop rows. One template LevelInfo/ScatterSky pair owns lighting. No roads, source controllers, forests or source terrain are included in this two-prop fixture.

| Variant | Explicit material files | Purpose / status |
|---|---|---|
| `order_ab` | `010_akina.materials.json`, `020_akagi.materials.json` | Exact two original definitions, original names/mapTo; characterize duplicate identity |
| `order_ba` | `010_akagi.materials.json`, `020_akina.materials.json` | Reverse definition order with identical scene to characterize order/omitted-field effects |
| `skin` | Namespaced Akina and Akagi material names/mapTo | Proposed isolated binding; every other definition field remains exact |

The support material is `000_diagnostic_floor.materials.json`, separate from the two conflict files. Its name does not collide with either pilot material.

In `skin`, generated names and mapTo become `p21b_akina_MI_Comn_car_A_00` / `p21b_akagi_MI_Comn_car_A_00`. Each corresponding instance sets:

```text
skin = MI_Comn_car_A_00=p21b_akina_MI_Comn_car_A_00
skin = MI_Comn_car_A_00=p21b_akagi_MI_Comn_car_A_00
```

This uses an explicit match for the existing full target as a prefix, with no DAE-slot edit and original texture/ground fields intact. It is a prepared **candidate**, not a verified isolation solution. Applicability to ForestItemData, other collisions, materials referenced directly by controllers, or global environment materials is not established by this TSStatic experiment.

Each variant has a dependency/transform/material provenance `manifest.json` and `files.sha256.json`. `source_comparison.json` records the actual source comparison. `reports/p21b/packages.local.json`, `static_verification.local.json`, and `installed_skin_examples.local.json` retain derived review evidence. Packages contain only the `levels/japan_p21b_material/` subtree; manifests are kept outside the package for coordinator verification.

## Proposed — minimum runtime gates and evidence criteria

The exact frozen package, profile, executable, historical native commands, guard results and two-start authorization scope are in **`P2_1B_RUNTIME_PREPARATION.md`**. The runtime plan is `reports/p21b_runtime01/plan.local.json`. Both approved starts have now occurred and are consumed/disabled: Bootstrap22checks, order_ab32checks. Later gate descriptions below remain the proposed sequence, not permission for extra starts. Overall static verification is108passing tests plus independent QA; the focused material tests below are part of that total.

**No runtime start or staging is authorized by this report.** The new guarded native procedure is prepared separately by the coordinator. Existing completed profiles are not reused. Reuse the proven 0.40.5 executable, Bin64 working directory, default D3D12 selection and suppression flags; add no renderer, map-loading or console arguments. Request an explicit, bounded approval before creating/staging the new profile or starting the game.

1. **Fresh isolated bootstrap**, once: confirm actual effective `current` userpath, D3D12, exit 0, empty mods and protected/source integrity. This bootstraps a new material-test profile rather than repeating the completed road-pair experiment.
2. **`order_ab` only**, once after review: stage the two original hash-pinned ZIP dependencies and only the `order_ab` fixture. Open `P2.1B material - order_ab`, inspect both original-flag and labelled diagnostic rows, capture close screenshots and quit. This first start should characterize the real conflict, not promise two distinct material bindings.
3. **Separate later approval:** reverse order only if its result would resolve merge/order uncertainty. After reviewing the characterization, test the prepared `skin` candidate in a clean bounded session if warranted. No automatic advance, multiple active fixture packages, or source-material hot reload.

The generated read-only Lua emits one small `P21B_PROP` record per instance and `P21B_DEFINITION` records for the shared and candidate names, on first update and one callback-target-3s observation. It records actual shape reference, flags, skin field, `getMaterialNames`, each found Material's definition file, mapTo, auto-generated status, groundType and four texture channels across all layers, including actual VFS/compiled-DDS availability. Documented target reads are separate, with explicit `targetInspectionError` on unsupported behavior. Compact separate records avoid unnecessarily large single-line evidence. Callback labels are not precise wall-clock or settling measurements.

**Characterization success:** exactly one new mission load/normal exit; all four intended source shapes resolve; each actual returned material is accounted for, with winning definition provenance and opacity value recorded; at least the labelled diagnostic pair can be meaningfully inspected; missing maps, warnings and conflicting behavior are retained. It is legitimate for this gate to expose one shared winner or retained Akina opacity despite Akagi provenance. That would be evidence of the conflict, not a passed isolation result. If source originals are invisible but labelled diagnostic replicas render, record that distinction. If no props are visible, any required source is missing, or the game fails, quit and preserve evidence; no retry.

**Skin isolation success requires per-consumer evidence:** both stage-specific definitions loaded, each instance actually resolved to its intended material/provenance with the expected opacity distinction, correct visual appearance, no fallback or auto-generated substitute and normal exit/integrity. Merely observing a `skin` string, two globally registered Material objects, original target names or correct mesh-slot names is insufficient. `getTargetName` may report authored rather than remapped targets; runtime interpretation remains Unknown. If the read-only results cannot distinguish effective bindings, use an explicitly approved Material Editor inspection of each selected generated instance, or prepare a separately labelled diagnostic visual discriminator. Do not call a globally present definition a proven draw-call binding. Any later color-channel diagnostic must be labelled as changed generated material metadata and needs its own concrete scope.

**Failure/unknown criteria:** skin ignored/partial, same effective binding on both consumers, incorrect field provenance, missing textures, ambiguity between raw/actual targets, invisible labelled replicas, runtime errors/crash or protected-file mismatch. Stop without repair, blind retry or slot rewriting. A failed skin test would establish a native/per-instance constraint; folder-only Option B still would not solve identical material targets. Preserve that precise blocker before proposing another supported method.

## Verified by static tests — commands and limits

```powershell
python -m unittest discover -s tests -p test_p21b_material.py -v
python tools/p21b_material.py verify build/p21b/release02
```

**16 tests passed** in the focused run. Tests exercise actual source parsing/reachability, numeric-geometry comparison without equating DAE bytes, exact opacity difference and DDS candidate hashes, deterministic repeat builds/packages, source archive hash preservation, original rotations/collision/render flags, labelled diagnostic changes, namespaced metadata-only candidates, installed support provenance, unexpected-file/field/tamper rejection and refusal to overwrite outputs. They do not simulate renderer success, collisions, skin behavior or appearance.

Rebuild into a **fresh** ignored directory:

```powershell
python tools/p21b_material.py build --sources '..\Initial D The Arcade Map Ports' --template 'D:\SteamLibrary\steamapps\common\BeamNG.drive\content\levels\template.zip' --output build/p21b/rebuild01
python tools/p21b_material.py package build/p21b/rebuild01 order_ab build/p21b/rebuild01/japan_p21b_material_order_ab.zip
```

The verifier reopens the pinned source ZIPs, re-parses the complete chosen geometry, checks exact original definitions/relationships and every candidate texture hash, validates installed lighting/support evidence and checks generated ledgers. Same seed/config/source inputs give byte-identical metadata and fixed-timestamp package members. It does not stage mods, register engine materials or launch a process. Independent QA and the coordinator's final verification are recorded alongside the full-stage assembly deliverable.

## Recommendation / unknowns

The earliest useful engine experiment is **one fresh bootstrap followed by `order_ab` characterization only**, with mandatory review between starts. This tests a real reachable conflict absent from the accepted road subset. Review its evidence before authorizing reverse-order or skin work. Full-stage build preparation can proceed independently, but full-stage acceptance must not assume this unresolved material namespace works.

No permanent load-order policy is accepted. No skin isolation, forest material isolation, full-stage rendering/physics, performance, source-controller equivalence or 12-stage compatibility is claimed. Rights remain Unknown/private-local only. The final architecture remains **one level containing all 12 stages and generated connectors in one world coordinate system**; isolated fixtures are temporary evidence tools, never a multi-map solution.
