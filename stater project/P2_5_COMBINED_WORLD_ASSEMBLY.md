# P2.5 — one combined authored world

2026-11-13. Engineering assembly complete; combined native dry-freeroam acceptance Unknown.

## Placement and hierarchy

The existing level identifier remains `not_so_japan_toge`. The accepted folder-based loader entry is `main/items.level.json`; the engine exposes the loaded mission as `/levels/not_so_japan_toge/main.level.json`. No second playable level or artificial main.level.json wrapper is introduced.

| Region | Translation, metres | Yaw | Stage scale |
|---|---|---:|---:|
| Akina | `[0,0,0]` | 0° | 1 |
| Akagi, temporary technical fixture | `[4760.9279,0,0]` | 0° | 1 |

Akagi's source MissionGroup becomes a deterministic stage container beneath the existing MissionGroup. Both Akagi SpawnSpheres join the existing PlayerDropPoints owner and level selector; Akina's two definitions/default remain unchanged. Other organizational groups retain source-relative relationships. Source-qualified object names and source-member/line-derived UUIDs resolve duplicate original names and source spawn persistent IDs. No SimGroup transform inheritance is assumed. No stage scaling, nonzero yaw, road deformation or connector is applied.

Explicit source positions, AI route nodes and parking positions are translated individually. Node widths and remaining components are unchanged. Forest anchors receive the same translation. Object matrices/scales and forest rotation/scale/ctxid/unknown fields remain exact. Typed dependencies refer to the canonical library or inspected installed resources.

**Proposed native-default contract:** 571 source Akagi TSStatic entries omit position. Their generated region counterparts use the technical translation as proposed origin-plus-offset. This is not called a verified 0.40.5 default. A separate test-only instance retains an actual source TSStatic's position omission, original transform fields and same organizational parent. Its source collision is already None; diagnostic visibility is disabled, with unique name/ID. Native precheck must observe exact `[0,0,0]`, then the translated counterpart and one explicit-position object within the declared 0.002m float-coordinate tolerance. A mismatch stops the session; there is no runtime repair or transform loop. Unrelated classes' omitted positions are not justified using this TSStatic witness.

## Complete spatial validation

`reports/p25_spatial01/spatial.local.json` reuses retained complete mesh-instance bounds and independently includes all forest mesh extents in conservative orientation-independent envelopes, both terrain grids, and local sound scopes. These are static conditional calculations, not native culling boxes or physical contact measurements.

- Core scenery bounds excluding sky/distant-view families have a **1,000m X gap**.
- Primary road envelopes have a **2,683.613023m X gap**; this is an AABB separation, not travel distance or proposed connector length.
- Terrain extent conservatively uses 256×14m; the actual grid has 255 sample intervals. Source near-identity matrices and Z0/-155 are retained, not normalized.
- Forest bounds include canopy mesh extent, not just anchors. Frobenius-norm bounding spheres avoid pretending that unverified native culling/orientation details were measured.
- Local ambience/sound-distance envelopes can overlap. Extremely large backgrounds/effects also overlap. Akina's source sky geometry reaches approximately ±2,048km; it is not a justification to separate stages by that distance.

Source sky/distant-view instances, including their collision None and isRenderEnabled:false settings, remain unchanged. These flags and analytical bounds do not prove native culling, memory residency or harmless visual overlap. Preserve and inspect them rather than resize them. No artistic placement is approved.

![Conditional engineering placement](reports/p25_spatial01/placement_diagnostic.png)

## One forest strategy

One accepted `theForest` manager owns 35 canonical types and 35 current-level forest partitions. All twenty Akina partitions remain byte-identical; all 25,313 Akagi placements remain independent, bringing total coverage to 69,337. The managed type table appends fifteen source-qualified definitions while keeping the twenty existing definitions equal. Mesh/type references, wind/physical parameters, positions, rotations, scales, ctxid and supported extra metadata are preserved. No placements are deduplicated because meshes happen to match.

Static equality does not prove all native placements instantiate or that ForestItemData materials behave like TSStatic materials. The first native gate must verify all 35 type registrations/shape paths, one manager, and visible vegetation in both regions. Complete native placement enumeration and forest material draw identity remain distinct acceptance questions.

## Terrain ownership and physical surfaces

Both original flat terrain regions are retained as separate TerrainBlocks. Neither encodes the mountain road relief. No terrain substitute, support floor, generated landscape or collision simplification is introduced.

Their source terrain envelopes begin at Y3202.08301, beyond the retained primary-road maximum Y2325.154 for Akina and Y1972.03 for Akagi. Thus these flat source terrains do not geometrically sit beneath the primary road envelopes in this placement; they cannot serve as a hidden replacement support floor there. This is a static envelope check, not native collision acceptance.

The Akina block, binary, selected canonical TerrainMaterial, texture and IDs are unchanged. Akagi's terrain binary is byte-identical to the source Akina binary before transformation. Its local ASPHALT definition's nontexture fields equal the directly observed Akina source variant, and its 516-byte DDS has SHA-256 `e25371ff5c356eba09046e1646e2449c22051c7f4f449db6b4cac4efe4dd795c`.

**Verified static project-equivalent policy:** assign the new Akagi terrain a distinct canonical TerrainMaterial name/internalName and UUID. Change only its generated v9 terrain tail's length-prefixed `ASPHALT` identity. The first **196,617 bytes**, including header, complete height/layer arrays and material count, remain exact. The source binary is also retained unchanged; the active block references a separately registered derivative. The diffuse DDS remains exact and `groundmodelName: ASPHALT` is preserved. This is an explicit project-owned namespace equivalent, **not a claim that the original Akagi native registration winner was observed**. Both source definitions and the unavailable foreign-texture variant remain provenance; no universal obsolete-status claim or missing texture fabrication is made.

Installed terrain-editor code enumerates multiple blocks and renames material internal names; this supports the representation but does not establish two-block native rendering/contact. Installed `core/terrain.lua` caches the **first** TerrainBlock for its generic height/normal helpers. The world controller therefore never uses those helpers as a stage router. Native precheck selects both blocks by their explicit names and verifies each material pointer/name/texture. General base-game terrain-helper behavior, collision/contact and future stage-aware terrain queries remain Unknown. Do not infer a native prohibition on multiple blocks from this helper limitation.

## Global environment and behavior

The accepted Akina records remain the single owners for LevelInfo, global lighting/sky, TimeOfDay, three CloudLayers, precipitation, global rain audio, ForestWindEmitter, Forest and PlayerDropPoints. Twelve source Akagi owner records receive explicit source-to-actual-owner dispositions, class checked by the compiler. Their exact original metadata is retained. This is a documented unified-world environment substitution, not full source environmental equivalence. Stage-local geometry, lights, hidden effects, sound volumes and the second terrain remain translated source records.

One project-owned `mainLevel.lua` contains Akina/Akagi scene/material contexts and read-only registration diagnostics. Neither original CK controller runs. Dry freeroam is the technical target. Wet transitions, dynamic day/night/emission/weather, source bigmap/editor tools and optional source races/checkpoints retain explicit disabled/unverified ledgers. Source route/spawn geometry is preserved; original advertisements of gameplay features are not native acceptance. Source minimap imagery/metadata remains retained; no false combined geographic minimap is advertised in the selector. All selector image references retain the verified level-relative convention.

## Collision/material regression and readiness

Akina TSStatic collision counts remain 350 Visible Mesh Final, 657 None, one omitted. Akagi retains 349 Visible Mesh Final, 1,004 None, one omitted, including its dedicated collision chain and marking configuration. Omitted values are not filled with guessed collision defaults. No generic floor masks missing roads. ASPHALT_OLD, CONCRETE, other source ground values and their omissions remain source-exact through material conversion. Native contact and exact wheel-ground/friction equivalence are separate from static field preservation.

There are 144 distinct active source-equivalent registration definitions: 134 Material, eight CubemapData and two TerrainMaterial. Native names, mapTo targets and persistent IDs have no conflicting active identities. This establishes declared definition closure, not effective rendering identity on every TSStatic/forest/terrain consumer. No diagnostic red/blue production factors or material-editor path are used.

**Mandatory static blockers: none identified after independent QA. Mandatory native gates:** exact default-position witness, both terrain attachments, all required scene/material/forest registrations, native mesh imports, rendering and basic contact on both stages. Optional limitations are the disabled source gameplay/environment features, unverified ambience/bigmap authoring metadata, native forest enumeration and exact physical/performance equivalence. No combined load time, memory, FPS, frame-time, VRAM or leak verdict exists yet. Akina's 29.613s/3.19GiB working-set/5.11GiB private-byte single-session reference is retained as historical data, never a combined forecast.

The earliest useful test is the reviewed bootstrap followed by **one combined-world session**, not another Akina-only session. No Akagi-only control is currently necessary. See `P2_5_RUNTIME_PROPOSAL.md` for the unapproved exact scope.
