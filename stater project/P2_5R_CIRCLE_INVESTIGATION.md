# P2.5R — map-view circle investigation

2026-11-14. **Circle identity and cause: Unknown.** Targeted static examination finds a particularly relevant source-native candidate: four thin, concentric distant-view shells in each stage. The source controllers contain conditional code to swap exported scenery for satellite geometry while bigmap is active; execution of that branch in the original runtime remains unverified. The unified project controller deliberately does not execute this optional source behavior. These facts do not establish which surfaces produced the six reported circles. No screenshot exists in the frozen P2.5 evidence, and no new native observation has been performed in this phase.

No circle correction is justified yet. Production mesh, material, shader, LOD, forest and placement data remain unchanged. Do not hide, remove, resize or substitute a candidate to make the symptom disappear.

## Observation boundary

**Human-observed:** six apparent circles, three sizes around each region, in the satellite/map view. The human did not inspect the same feature in normal 3D. Vegetation was a visual impression, not an identified object family. P2.5's general basic-driving RAS remains accepted within that scope.

**Verified by static tests:** six selected original DAE resources, eleven original scene consumers and their canonical counterparts were compared using the existing strict `p24_dae.verify_dae` identity/URI-only verifier. Source numerical text, hierarchy, topology and geometry remain unchanged outside the accepted identity/reference spans. Reparsed local bounds agree with retained P1 catalog bounds. Actual generated scene records preserve source rotations/scales/visibility/collision fields and yield exactly the intended Akina identity or Akagi `[4760.9279,0,0]` translation, within 1e-8m analytical tolerance. That tolerance concerns deterministic arithmetic, not native float or geometric accuracy.

**Unknown:** actual draw visibility, effective rendered material on each candidate, which three of four source shells could be visible, native LOD/culling choice, map-camera position/zoom during the report, matching 3D views, exhaustive forest draw behavior and whether an original-map native view would exhibit the same pattern.

The analysis reads immutable archives and frozen manifests only. It does not recount or rebuild the complete stages. Accepted P2.5 archive/package/profile/log records remain untouched.

## Targeted source geometry

All three distant-view DAE payloads have referenced XY radii about the authored origin between **3997.417750m and3997.727537m**. Their 320 triangles form a thin radial shell, with Z from−887.6644 to887.6644m before scene transforms. These are source-coordinate measurements from parsed vertex references, not fitted screen-space circles. Each DAE declares `node_a200` and `nulldetail25`; it does not contain three separate detailed geometry levels accounting for three bands.

The source scene instantiates this shell **four times per region** with XY scales approximately0.7325,0.915,1.285 and1.7594. Akagi's two smaller instances have tilted source matrices, producing wider XY radius ranges. The complete original rotations are retained. The source name contains `myogi` even in Akina/Akagi; this is an observed asset name, not a geographic assertion.

| Region / original exported line | Generated object | World XY radius about object origin, m |
|---|---|---:|
|Akina2|`p24_akina_886c6b19f04e8e0228e6`|5136.657–5137.063|
|Akina3|`p24_akina_a524cbacb557fcaef81d`|7033.039–7033.593|
|Akina1005|`p24_akina_1d7d35eeb1278d11d1dd`|2928.108–2928.335|
|Akina1006|`p24_akina_f30961b32e39cd7c9bca`|3657.627–3657.910|
|Akagi46|`p25_akagi_cfbc5dfdfb9c98384f2f`|5136.656–5137.061|
|Akagi47|`p25_akagi_5a34553bf89f1fb0dd18`|7033.039–7033.595|
|Akagi1350|`p25_akagi_321f6994404ee59082ec`|2876.867–2966.581|
|Akagi1351|`p25_akagi_e4cfef29c8d848859d0c`|3622.322–3676.922|

The lines refer to each stage's `main/missiongroup/exported/items.level.json`. Akina shell origins lie near `[632.56,90.25]`; Akagi's translated origins lie near `[5366–5398,1171–1200]`. This naturally supplies repeated stage-centered scales. **There are eight authored shell instances, while the human reported six bands.** No selection/occlusion/LOD explanation for that mismatch is proven.

All eight original records declare `isRenderEnabled:false`, `collisionType:"None"`, `decalType:"None"`, `playAmbient:false` and `useInstanceRenderData:true`. These flags are preserved. Do not equate the serialized render flag with measured absence from every native rendering path; the accepted source-road workflow itself required native rendering evidence rather than that assumption. Native observations must capture `hidden`, the same flags, object identity, camera and actual appearance.

Materials remain independent: Akina uses source `MI_myogi_DistantView_00`; Akagi has `MI_akagi_DistantView` and `MI_akagi_DistantView_02`. The three canonical material identities are distinct. All declare `alphaTest:true`, `alphaRef:64` and an opacity map; texture registration/alpha behavior alone does not identify the observed circles. Their source-equivalent field/dependency semantics are recorded in the evidence JSON. There is no diagnostic red/blue override or slot rewrite beyond accepted canonical identities.

## Other candidates and evidence ranking

| Candidate | Verified evidence | Remaining uncertainty / rank |
|---|---|---|
|Distant-view shells plus map-view contract difference|Four near-concentric source instances per stage; analytical projection directly produces repeated ring footprints; preserved source geometry and fields; original controller has map-specific scenery/raster swap.|Strongest targeted hypothesis. No corresponding runtime screenshot/object identification; four-versus-three mismatch remains. Not a confirmed defect in canonical conversion.|
|Forest distance/impostor behavior|35 retained forest type associations use source vegetation meshes;69,337 placements remain accepted static evidence. P2.5 generated imposter caches, but GPU culling capacity is not placement count.|No measured stage-centered draw-distance bands or matching screenshot. No evidence justifies blaming the forest or modifying LOD/impostors.|
|Satellite overlay geometry|Two retained source `art/satview/satview.dae` resources are broad irregular-height rectangular grids, not three authored rings; source4096-quad polylist remains unchanged. Both consumers are hidden/render-disabled/noncolliding, while the project's source-bigmap visibility swap is disabled.|Lower rank as an active surface explanation until native `hidden` state is observed. Existing cooked raster textures are retained; missing authoring URIs are separately documented, not fabricated.|
|Akina sky shape|One source sky mesh at scale50000 has analytical world bounds roughly±2048km; exact source transform and flags remain retained.|No equivalent source Akagi sky consumer producing a symmetric three-plus-three pattern was found in this selected family. Bounds/culling may still affect map framing; not proven harmless or causal.|
|Terrain grid/material layers|Accepted two flat source TerrainBlocks and distinct material attachments remain intact. No three-circle source terrain layer structure is established.|No evidence associates reported rings with flat terrain. Numerical terrain-contact acceptance remains separate.|
|Base-game map border fog/overlays|Installed bigMapMode can create four `mapBoundFog` TSStatic objects at the world boundary, conditional on `theLevelInfo.bigMapLevelBorderVisible`.|Combined serialized LevelInfo omits that field. Its native default/activation must be read, not guessed. Four whole-level boundary objects do not statically explain three shells around each stage.|

Additional logger candidates:

- Akina satellite: `p24_akina_6f6a419683fdd1244e0d`, source position `[723.772095,1219.71301,251.218872]`, generated AABB min`[-20049.344,-15835.087,286.922]`, max`[21043.211,18408.710,1439.927]`.
- Akagi satellite: `p25_akagi_4a0bdf9057c672588e51`, translated position `[6247.10429,839.387695,-1401.76807]`, generated AABB min`[-14339.804,-16335.721,-1333.173]`, max`[26752.750,17908.075,1518.228]`.
- Akina sky: `p24_akina_7f37eabb4c364f82a5ea`. Exact matrix, mesh path, material and all world bounds are in the JSON; approximations here are for reading only.

## Source map-view behavior differs by design

Observed source code in each immutable archive:

- Akina `levels/gameproject_akina_day_dry/mainlevel.lua`, lines1053–1067.
- Akagi `levels/gameproject_akagi/mainlevel.lua`, lines899–913.

Under `if TorqueScriptLua then` and a present `freeroam_bigMapMode`, the source controllers test `bigMapActive()`. Entering bigmap calls `hideGroup("exported",true)` and `hideGroup("bigmap",false)`; exiting inverts both. `hideGroup` calls the source recursive hidden-state helper. The relevant code snippets/line numbers/controller hashes are preserved in the local evidence JSON. This demonstrates authored intent and conditional code, not proof that either branch executed during a retained original runtime session.

All eight distant-view consumers belong to the original `exported` group. The satellite consumers belong to `bigmap`. The project-owned unified controller deliberately does not execute the source map-view swap, as already documented in the optional behavior ledger. Consequently the canonical combined map may expose scenery to an elevated live camera that the original controller intended to replace with a raster. This supports a **map-view behavior difference hypothesis**, while original-source native appearance remains Unknown.

Do not re-enable the two original controllers or blindly copy this group swap: it hides much more than the suspected shells, interacts with future unified-world rendering, and activates broad overlapping satellite surfaces with optional authoring dependencies. Observation comes first.

## Installed native map-camera evidence

Read-only inspected installed `D:/SteamLibrary/steamapps/common/BeamNG.drive/lua/ge/extensions/freeroam/bigMapMode.lua`:

- Lines11/945/1061 select a global `bigMap`/`bigMapOrtho` camera; this is a live world-camera path, not evidence that the user viewed only a static satellite bitmap.
- Lines601–626 target zero fog during map transition and use environment setters; exiting restores previous fog. This ordinary engine behavior is not a proposed test mutation.
- Lines1044–1047 can increase `theLevelInfo.visibleDistance` to `camHeightAboveTerrain*5`, then call postApply; lines909–911 restore the saved value. The authored combined value is10000. Record actual values instead of assuming a change occurred.
- Lines154–211 implement conditional four-object boundary fog geometry, not a stage-specific three-ring definition.
- `M.bigMapActive` is exported at1877. Installed `core/camera.lua` exports `getActiveCamName`, `getActiveGlobalCameraName`, `getPosition`, `getQuat` and `getFovDeg`. Installed editor `assetBrowser.lua`1366–1370 and `api/object.lua`155/202 use `getWorldBox():getCenter()`/`:getExtents()`.

These primary local implementations support bounded read-only logging of mode, position, rotation, FOV, visible distance, fog and candidate world boxes. They do not expose a proven per-draw identity or a complete read-only native LOD-selector API; unavailable LOD information must stay Unknown. No editor needs to be opened.

## Necessary next observation

**Proposed:** one fresh, separately approved combined-world visual session, after its isolated bootstrap. Begin with map view before unrelated driving. Capture both regions/all six reported circles if practical, one closer map view, then corresponding ordinary3D/free-camera views. At each labelled screenshot capture camera/mode/FOV and eleven candidate identities/flags/world boxes through supported read-only getters. Do not hide candidates, swap shaders, alter opacity/LODs or use the Material Editor. Vehicle placement and another driving baseline are unnecessary for this question.

Compare measured apparent centers/radii/order against these projected candidate footprints. A matching footprint is supporting correlation; a screenshot revealing the actual textured source surface can strengthen identification. If occlusion/view angle still leaves ambiguity, preserve Unknown and propose a separate narrowly approved discriminator later. No additional original-map start is presently justified: retained source geometry/controller evidence already supplies the comparison question, and the first missing artifact is a generated-world screenshot.

## Reproducibility and output

Commands actually executed:

```powershell
python tools/p25r_circles.py --output reports/p25r_circles/final01
python -m unittest discover -s tests -p test_p25r_circles.py -v
```

**7/7 tests passed**, including actual-source preservation, retained P1 bounds, source flags/transforms, material alpha/dependency fields, source map swap code, four-instance counts, and rejection of a real distant-view coordinate mutation by the existing strict verifier. No verifier was weakened.

`reports/p25r_circles/final01/evidence.local.json` is the complete targeted report. `distant_view_footprints.png` is a reviewed analytical XY triangle projection, **not a game screenshot or render-visibility proof**. It shows all four retained shells per stage and deliberately retains the unresolved discrepancy with the reported three. Earlier review01/02/03 artifacts remain immutable. Final01 adds full material/source-controller/P1 comparison evidence without changing those candidate identities.

The prepared root runtime logger pins final01's eleven candidate identities. Independent source-provenance QA additionally passes13/13 checks in `reports/p25r_independent_qa/circle_review.local.json`; it does not establish native circle causation.

Repeat into a **new** output directory; the tool rejects an existing directory. The script never modifies source assets, generated production assets, archives, accepted manifests, runtime profiles or installed files. All source-derived diagnostic output remains private/local under existing unknown-rights restrictions.

**Visual defect ledger:** six map-view circles human-reported, unconfirmed identity/cause; normal3D manifestation Unknown. Empty-cloud-group loader error is a separate verified packaging issue handled by the scene-packaging workstream. No visual correction, full source-equivalent acceptance, exhaustive forest verification or new physics result is claimed here.
