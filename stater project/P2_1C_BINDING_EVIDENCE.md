# P2.1C binding evidence and supported inspection design

2026-11-07. **Subsequent runtime result: the attempted inspection crashed; do not repeat it.** Effective skin isolation remains Unknown. See `P2_1C_SKIN_RESULT.md` and `reports/p21c_research/failed_session_review/REVIEW.md`: missing original-target mapping and wrong appearance predate editor activation; the crash-context stack includes Material Editor preview renderWorld, not proof of highlight causation. Both starts are consumed. The read-only research and proposed inspection below are retained history, not a validated safe workflow or new launch authorization. No game/profile/source change occurred in this independent research task. The final architecture remains all12stages inside one loaded level.

## Observed — prepared source-equivalent candidate

The existing `build/p21b/release02/skin` dictionaries namespace only definition identity/name/mapTo. Akina retains its original stage-specific base-color, normal, roughness and opacity paths; Akagi retains its three original paths and **does not declare opacityMap**. Both use the unchanged original source shape references. The two source-flag instances and two clearly labelled visibility-diagnostic instances retain original rotations and collision/decal `None`; diagnostic render flags are the existing deliberate exception. No new build or instrumentation is needed for this research recommendation.

The exact field forms are `MI_Comn_car_A_00=p21b_akina_MI_Comn_car_A_00` and the equivalent `p21b_akagi_...` substitution. The official [TSStatic reference](https://documentation.beamng.com/modding/levels/level_classes/tsstatic/#skin) describes `old=new` prefix substitutions and matching remapped targets through mapTo. Using the complete source target as the old prefix therefore follows the documented syntax. It does **not** establish that these installed 0.40.5 consumers actually render with the intended two definitions.

The existing diagnostic logs query `getMaterialNames`, authored skin, target count/name and registered Material fields. Global presence and raw slot/target values cannot close the effective-binding gate. In particular, the completed order_ab runtime already demonstrated that getFileName can point to Akina while individual fields contain an Akagi/Akina hybrid.

## Observed — installed Material Editor code

The installed file `D:/SteamLibrary/steamapps/common/BeamNG.drive/lua/ge/extensions/editor/materialEditor.lua` was read directly. SHA-256 `694253b25d660ca81abedfe2d25fcf8a7e657b9848366934dc0c81101ae329fc`, 146,963 bytes. The independent local fingerprint manifest is `reports/p21c_research/installed_binding_evidence.local.json` and also pins four related installed editor files. No installed file was written.

| Installed lines | Actual path and evidentiary limit |
|---|---|
| 977–1052 | Object-selection material filter calls TSStatic.getMaterialNames and falls back to all Material objects if empty. The list alone is insufficient. |
| 1137–1169 | Scene picker uses cameraMouseRayCast and TSStatic.getMeshMaterialNames. Native method implementation/remap semantics are unavailable; its name alone does not prove effective binding. |
| 902–912 | Material focus takes current Material.name and calls worldEditorCppApi.setMaterialFocus, setMaterialFocusHighlight and setMaterialFocusIsolate. It does not enumerate Lua slot names to choose highlight targets. |
| 3130–3139 | Globe button clears selection and cached pick list; tooltip `Shows All Loaded Materials`. This bypasses a raw-slot filter hiding the namespaced entries. |
| 3147–3163 | Material-specific scene highlight cycles Off/Solid/Wireframe; isolate is a separate toggle. Tooltips explicitly describe submeshes using the selected material. |
| 3578;3828 | Search label `Filter materials (inc, -exc)`; registered window/menu label `Material Editor`. |
| 3708–3709 | Hiding the editor window clears active highlight/isolation. |
| 3713–3725 | Opening this editor first loads installed vehicle materials recursively and gathers tags. This can produce additional runtime registrations/logs despite making no source-material file edits. |

The official [Material Editor page](https://documentation.beamng.com/world_editor/windows/material_editor/) documents loaded/selection-filtered materials and identity/file/texture inspection. Its UI description is older than the installed implementation; installed button tooltips above are authoritative for this proposed 0.40.5 procedure. The official [skin tutorial](https://documentation.beamng.com/modding/materials/vehicle/skinsystem/skintutorial/#the-material-editor) supports F11 then Windows → Material Editor.

**Unknown:** native C++ implementation of focus and mesh material getters was not supplied locally. No invented getter for per-instance native shader bindings is proposed. A namespace-specific positive viewport highlight is stronger renderer-facing operational evidence than two listed definitions; it is not a GPU draw-call/descriptor capture or proof about uninspected LODs. If focus does not distinguish the families, or its result is ambiguous, the verdict remains Unknown rather than accepting list strings as evidence.

## Proposed — minimal human effective-binding inspection

Perform only within the separately approved skin session, after ordinary unmodified shaded captures and the generated initial field snapshots:

1. Put all four props clearly in the viewport at close range. Keep the two x=-4 Akina props distinguishable from the two x=+4 Akagi props. They occupy y=0 and y=8. Capture the normal shaded reference before diagnostic overlays.
2. F11 → Windows → Material Editor. Use the toolbar globe (`Shows All Loaded Materials`) and clear selection. Search `p21b_`. Select `p21b_akina_MI_Comn_car_A_00` in the material list/dropdown. Record visible name/mapTo/file and layer-0 maps without clicking/editing a field. The Akina opacity path must be present in the independently logged registered definition.
3. Hover to identify `Highlight In Scene The Submeshes Using This Material (Off / Solid / Wireframe)`. Enable Solid once and capture the named material plus viewport. Expected positive result: both Akina consumers highlight and neither Akagi consumer does. If helpful and observable, the separate eye toggle (`Isolate In Scene The Submeshes Using This Material, Hiding Everything Else`) should retain the same two Akina consumers. Capture before disabling it.
4. Disable isolation and cycle highlight back Off. Select `p21b_akagi_MI_Comn_car_A_00`, verify its identity/provenance and empty opacity readout, then repeat the same positive-only-on-Akagi highlight/isolate check and screenshot. Record whether original-flag and diagnostic copies agree.
5. Return both diagnostic toggles Off. Hide Material Editor and return to the normal viewport. Do not save scene or materials, apply changes, edit mapTo, reload a material, create/delete a definition or run console remap commands. A save prompt or unexpected editor behavior is a stop/evidence condition, not permission to repair.

Acceptance combines field-provenance logs, shape/slot/archive invariance, absence of effective fallback/merge, normal source-equivalent pixels, and **positive exclusive per-namespace scene-focus responses**. Selecting a global material then seeing no highlight is not success. Nonexclusive focus fails this inspection criterion and leaves binding Unknown unless independent evidence demonstrates actual wrong rendering; the unavailable native focus implementation prevents treating every tool limitation as a proven skin failure. A raw-slot/global fallback object alone is not proof that a remapped consumer draws with it. Highlight capability absent/ambiguous means Unknown. Support-floor contact is unrelated to prop-material isolation.

The scene picker is optional corroboration, not required and not a binding oracle: source props are noncolliding and selection ray behavior is another possible limitation. Direct object selection in Scene Tree can identify names without moving or unlocking anything, but the filtered material list itself is still insufficient.

## Observed / Proposed — stipple and LOD investigation

Both original DAE files contain one 486-triangle geometry attached at `base00/start01/node_a200`, plus an empty sibling node **`bb_autobillboard25`**, all node transforms identity. Akina DAE SHA-256 `fdad7aa0945b1f4d1faa442a1b185baa03dbb66178746b565dcff1b2c07216cc`; Akagi `9f18fd23e13dcff00258ad47c60bf81192802b554c68d78b4d1c2dc494037ce9`. These are independently reread original ZIP members, not extracted/changed assets.

The [TSStatic reference](https://documentation.beamng.com/modding/levels/level_classes/tsstatic/#billboard-details) describes shape billboard/imposter details. This actual node makes LOD/billboard transition a supported hypothesis for the earlier dotted frame, **not an established cause**. The native importer may generate additional details; the empty node alone does not prove a runtime billboard was selected.

With focus/isolation Off, keep FOV/settings constant and compare close → medium → far → close views, with both stage families in each view and a pause for stable captures. Record apparent screen size, visibility of body/wheels and whether stippling returns/disappears by distance, family and source/diagnostic row. Do not invent metre ranges or active detail IDs from screenshots. Do not change forceDetail, opacity, alpha-test, LOD nodes, textures or renderer. If source-equivalent appearances are too similar to distinguish bindings, that is expected: the common three texture payloads match and opacity usage remains unproven. A separately approved diagnostic-only material discriminator may be the next test, clearly separate from source-equivalent acceptance.

## Proposed — applicability boundaries for full-stage assembly

| Consumer class | Consequence of a successful narrow skin experiment |
|---|---|
| TSStatic instances | Supports these two exact source props, flags and inspected details; further TSStatic material families and LODs need coverage. Generate explicit per-stage namespaced definitions and documented instance prefix mapping; never rewrite DAE slots. |
| Forest / ForestItemData | Separate consumer path. Installed editor calls ForestItem.getMaterialNames; managed data supplies shapeFile. No forest `skin` support was established. A TSStatic result does not certify forest batching, managed names or material remapping. |
| Terrain | TerrainMaterial/texture-set/layer references are separate. Installed terrainEditor calls TerrainBlock.getMaterial/getMaterials and updateMaterial, not TSStatic.skin. Namespace terrain definitions/references separately and test actual paint/collision associations. |
| Controller-managed materials | Controllers may resolve literal global names, rewrite source dictionaries or load current-level paths. Their adapters need explicit dependency/reference preservation; TSStatic.skin cannot redirect arbitrary controller code. |
| Global environment materials | SkyBox, water and lighting ownership use direct global references and their own classes. Avoid duplicate global managers; do not infer environment isolation from this prop test. |
| Other direct consumers | DecalRoad, MeshRoad, decals and directly named Material fields need namespaced definition/reference edits in generated metadata with class-specific checks. TSStatic skin strings do not affect them. |

The [Forest documentation](https://documentation.beamng.com/modding/levels/level_classes/forest/) distinguishes item definitions/placements and one forest manager; the [TerrainBlock documentation](https://documentation.beamng.com/modding/levels/level_classes/terrainblock/) distinguishes heightfield terrain materials from mesh materials. No consumer conversion or source-field workaround was implemented here. A two-prop success would remove one concrete shared-name risk; it would not make complete-stage candidates stageable automatically.
