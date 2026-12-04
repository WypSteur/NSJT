# P1 — pilot material conflicts and mitigation

**Observed:** complete material JSON and all DAE material bindings were inspected in memory for `gameproject_akina_day_dry.zip` and `gameproject_akagi.zip`. Source ZIPs were opened read-only. Detailed definition identities, canonical JSON hashes, texture paths and candidate payload SHA-256 values are in `dependencies.json`. No supplied material/mesh was edited. Rights remain **Unknown**, with restricted local handling.

**Unknown:** loaded scope, winning definitions, actual material appearance, engine version compatibility, collision contact and groundmodel behavior. All in-game verification flags remain false.

## Observed counts and method

| Measurement | Akina | Akagi |
|---|---:|---:|
| All material-file dictionary definitions | 81 | 77 |
| Class `Material` / lowercase `material` | 75 | 71 |
| `CubemapData` | 4 | 4 |
| `TerrainMaterial` | 2 | 2 |
| Complete DAE files inspected | 744 | 611 |
| `instance_material` bindings with same-package `mapTo` candidate | 1,148 | 1,153 |
| DAE internal `url="#id"` targets missing | 0 | 0 |

**Observed:** 17 material names repeat across the pilots; 13 have differing canonical definitions. After substituting only the `/levels/gameproject_<stage>/` root, 3 names still differ. There are 16 repeated `mapTo` values; 14 differ before root normalization and 4 differ afterward. These are pilot-only counts, not the 12-map P0 counts.

The comparison retains all definition fields, including IDs and scalar values, and preserves paths beyond the stage root. File ordering/JSON whitespace is excluded. The complete candidate texture files referenced by materials were read and SHA-256 hashed; raw texture payloads were not emitted. Candidate path resolution remains separate from engine resolution. Texture signatures compare field-to-payload assignments; no-texture definitions have an empty signature, not proof of visual equivalence.

| Repeated name | Raw definitions differ | Difference after stage-root normalization |
|---|---|---|
| `MI_Comn_car_A_00` | yes | `Stages`: Akina declares opacity map; Akagi omits it |
| `MI_mirror` | yes | `Stages`: Akagi adds normal map and negative normal strength |
| `cloudy-night` | no | none |
| `cloudy-original` | no | none |
| `godray_emitter` | yes | none |
| `godray_emitter_alt` | yes | none |
| `leaves_strong` | no | none |
| `leaves_thin` | no | none |
| `rastMat` | yes | `Stages`: different Akina/Akagi satellite image |
| `road_invisible` | yes | none |
| `thunderbolt` | yes | none |
| `waterdecal` | yes | none |
| `waterdecal2` | yes | none |
| `waterroad` | yes | none |
| `waterroad_large` | yes | none |
| `waterroad_single` | yes | none |
| `waterroad_single_alt` | yes | none |

**Observed:** candidate texture payload signatures for these names also differ for the same three names. The other 14 have equal signatures and definitions equal after root normalization. That provides a strong static lead for sharing only after preserving load semantics and rights; it is not a runtime equivalence test.

**Observed:** `mapTo="unmapped_mat"` occurs on four reflection/sky materials in each pilot. Their `name` and `cubemap` fields differ. It is the fourth residual `mapTo` conflict. It is a generic placeholder rather than proof that a road mesh uses that slot. The shared `cloudy-*` names are already byte-equivalent definitions; their common `mapTo` remains part of this multi-definition group.

**Observed:** asphalt road material identifiers carry stage prefixes (`MI_akina_dry_...`, `MI_akagi_dry_...`). This avoids direct equality of their names across these two pilots. It does not isolate common props, mirrors, weather, satellite maps or the shared invisible material.

## Observed bindings and ground relationships

The road DAE `library_materials/material@name` values resolve through `instance_material@target` to corresponding `mapTo` candidates. The exact definitions reside in `levels/<stage>/art/gameproject/unrealengine.materials.json`. `road_invisible` is separately defined under `art/road/main.materials.json`; its two candidate `invisible.dds` payloads match SHA-256 and its normalized definitions match.

**Observed:** the separate collision assets contain `colmesh-1` (Akina) and `Colmesh-1` (Akagi), preserving case. Both bind `road_invisible`, which has no explicit `groundType`. Render-disabled exported meshes have separate material-bound physical-surface declarations, including `ASPHALT_OLD`, `ASPHALT`, `CONCRETE` or `CONCRETE2`. Replacing these collisions with the separate invisible mesh alone cannot be assumed to preserve tire/surface behavior. No packaged groundmodel definition files were found in either pilot. Definitions and aliases provided by the target game version remain **Unknown**.

## Documentation evidence — observed 2026-11-05

Official documentation says that `mapTo` matches imported shape slots, direct road material fields typically use object names, and material names should be unique in loaded scope. It does not establish that loading a mesh in an inactive source-level folder automatically loads every material definition from that source level. [BeamNG material JSON format](https://documentation.beamng.com/modding/file_formats/materials/)

The cooker documentation explicitly supports material PNG paths backed by same-location cooked DDS. This explains why PNG references with packaged DDS are plausible dependencies. It does not independently establish that all capitalization differences are accepted in the user's untested installation. [BeamNG Texture Cooker](https://documentation.beamng.com/modding/materials/texture_cooker/)

`TSStatic.skin` is a documented material-target prefix remapping facility. This provides a candidate route to stage-specific runtime targets while retaining original DAE bytes. Forest items, shared collisions and controller-selected material names need their own verification; no such mapping was implemented here. [BeamNG TSStatic, Skin](https://documentation.beamng.com/modding/levels/level_classes/tsstatic/#skin)

## Proposed mitigations, in evidence order

1. **Keep Option A as a feasibility experiment.** In an explicitly authorized P2 probe, keep original ZIPs as dependencies and reference one complete road-bearing shape/its original scene collision configuration from each pilot. Establish the material load scope and log missing slots before any broad assembly. Do not rely on load order as isolation. Preserve source DAE slots, ground types and collision configuration.
2. **Investigate a controlled material manifest.** If engine loading permits it, load only necessary source definitions and intentionally select one equivalent definition for each proven-identical common material. The 14 equivalent groups above are inspection leads, not authorization to remove scenery/material data. Stage-specific road definitions remain distinct. Controllers must not silently rescan and overwrite the selected scope.
3. **Investigate instance target remapping for true conflicts.** The documented `TSStatic.skin` mechanism may allow a generated local scene to use namespaced material targets and definitions for `MI_Comn_car_A_00`, `MI_mirror` and `rastMat`, without editing source DAE material slots. A tiny target-game experiment must verify prefix behavior, per-instance isolation, collision/groundType retention and whether relevant forest items need a different approach. The exact source scene may not use every conflicting definition; prioritize graph reachability, not blanket renaming.
4. **Evaluate Option B only if evidence demands local isolation.** A separately authorized generated local asset assembly can make material-definition load scope explicit. Separate folders alone do not change `name`/`mapTo`; the same remapping problem remains. Any later proposal to rewrite mesh slots requires explicit approval and a stronger preservation analysis. No source ZIP, source mesh, texture, installation or cache was changed in P1.

**Unknown blocker:** if the target version cannot provide reliable per-instance material isolation for required true conflicts while preserving slots and ground relationships, neither plain Option A nor folder-only Option B meets the preservation contract. Report the specific failure before considering a different technique.

## Verified by test

`python -m unittest discover -s tests -p test_p1_dependencies.py -v` passes **6/6** tests. Coverage includes path-candidate distinctions, JSONL/comment parsing, DAE target validation, root-normalized comparisons, texture-payload evidence, deterministic archive analysis and non-extraction. These tests establish tool behavior, not BeamNG behavior.
