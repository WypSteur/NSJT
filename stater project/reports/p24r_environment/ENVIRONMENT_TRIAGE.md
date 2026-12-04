# P2.4R independent environment triage

2026-11-13. Read-only targeted source/installed-code investigation. No runtime, profile operation, package rebuild or source edit. `collect_evidence.py` records exact source records, installed snippets and SHA-256 proofs in `evidence.json`. The source ZIP remains `77c4c49f70443f873c80d9c72af1a91ca44df4eca89817fd18d6e6d4d27d4b4e`.

## Readiness and disposition

| Contract | Observed / verified static evidence | Dry-freeroam disposition | Full source behavior |
|---|---|---|---|
|`testclouds1.cubemap0 = cubemap_ckmorning`|Source active CloudLayer, cloud/items.level.json:2. No source definition and no installed Lua consumer/registration text for this identity or field. All three source CloudLayers loaded in the accepted original0.40.4 log (line482).|Do not fabricate a cubemap or remove the CloudLayer. Native reflection is the smallest next question: is `cubemap0` a declared field (and its native type) or retained dynamic data? Preserve literal value until observed. Specific current rendering effect remains Unknown; source dry freeroam has loaded with this unresolved string, so it is not evidence of a proven load failure.|Unknown until native field semantics and appearance are established. No permanent load-order substitution.|
|`cloneOrigin = clouds`|`clouds1` source line1 references absent `clouds`; next cloud references existing `clouds1`. No installed Lua handler found. Stock installed `autotest.zip` itself serializes a CloudLayer `clouds1` with `cloneOrigin=clouds`; evidence includes source member hash.|Retain the exact provenance string; do not invent a target, delete the field or infer geometry inheritance. It need not be treated automatically as a required instantiated cloud object solely from its name. Inspect static/dynamic reflection in the already needed terrain reference session. Native effect remains Unknown.|Reflection can classify field storage, but a dynamic field alone does not prove that no C++ consumer reads it. Retention avoids changing unknown source semantics.|
|FMOD Airplanes|Exact source SFXEmitter `SFXEmitter_1`, sounds/items.level.json:4, track=`event:>Ambient>3D Shared>Airplanes`, source `useTrackDescriptionOnly=true`, loopingfalse. Installed `audioEventsList.lua:78–98` enumerates the native SFXTrackSet and compares event names. Existing source0.40.4 log opens `ambient_maps` line296; this is bank-set evidence, not exact event identity.|Retain the emitter and exact event; no substituted sound, no invented FMOD API. This ambience uncertainty does not change road, collision, forest or terrain resources and is an explicit audio limitation rather than proof that ordinary dry driving cannot be tested. Query exact native track during the targeted reference session. If not found, status stays Unknown, not “event absent” or “basic freeroam failed.”|An exact native track match verifies registration only. Audible playback and emitter-to-track binding remain separately unverified.|
|Satellite embedded authoring URI|Scene bigmap/items.level.json:1 is hiddentrue, renderdisabled, collisionNone; geometry remains. DAE image URI `/mnt/Data_SSD/gry/etko/akagi_sat.png` unavailable. Actual source `rastMat` instead references level-local cooked `akina_sat.color.png`; existing canonical report proves its cooked DDS exists. Original log imports satview.dae at line530 without a matching missing-authoring-image diagnostic.|Retain all satellite mesh, valid cooked texture, material, source URI/provenance and disabled scene flags. Generated project controller does not run foreign Lua and explicitly disables source bigmap mutation. Scope the unresolved authoring URI to disabled bigmap functionality for first dry-freeroam technical testing, rather than suppressing the edge or dropping the asset. Source flags and compiler/controller tests support the policy; effective native import/render behavior still needs first-stage observation.|Bigmap visual/function equivalence Unknown. No assertion that embedded images can never be read; no authoring raster fabricated.|

Engineering assembly completeness is already achieved in P2.4: all these source objects/resources/fields are retained and accounted for. A **dry-freeroam technical candidate** may carry explicitly scoped optional audio/bigmap limitations; it still needs established native terrain selection and required geometry/material closure. It is not **full source-behavior acceptance**. Keep unresolved environment rendering semantics visible in the first test checklist.

## Supported native observation plan

`logger_environment_draft.lua` is a bounded integration snippet, not an autorun or tested native result. Root must place it inside the guarded reference extension after the source mission/terrain-file guard passes.

- `getFields()` metadata: installed `editor/materialEditor.lua:228` and terrain resource checker usage. `getFieldsForEditor()` / `getDynamicFields()` for generic scene objects: `editor/api/object.lua:338–349`; dynamic field values are read by the same installed object API at403–409. Returning metadata/scalar values is read-only. Use pcall and report unavailable functions as Unknown.
- Inspect only `clouds1`, `testclouds1`, `CloudLayer_1`; capture class, declared field names/types, dynamic names and `cubemap0`, `cloneOrigin`, `texture`, `coverage`, `height`, `windSpeed`. Do not open Editor, change values or save.
- FMOD installed exact implementation: `Sim.getSFXTrackSet():getCount()`, `Sim.upcast(set:getObject(i))`, `eventObj:getName()`, `eventObj:getField('description','')`. Cap at20,000; store only exact Airplanes matches. No creation/registration/playback methods. Zero matches, missing API or count overflow produce Unknown and cannot block mandatory terrain observations.
- `getId()` is installed generic object usage in `core/environment.lua:81`; it merely identifies a matched object. No inference from ID alone.

This avoids loading `editor_audioEventsList`: its UI also has sound-playback paths, which are not needed or proposed here.

## Official documentation and limits

[Current Sky and Weather documentation](https://documentation.beamng.com/modding/levels/level_classes/skyweather/) (last modified2026-07-23; read2026-11-13) describes volumetric clouds and says older CloudLayer serialized fields are not useful controls for that path. It does **not** individually specify `cubemap0` or `cloneOrigin`; it cannot establish their exact0.40.5 native status. This motivates field reflection, not declaring those fields inert.

[SFXSpace and SFXEmitter](https://documentation.beamng.com/modding/levels/level_classes/sound/) supports track references to configured datablocks/events and explains `useTrackDescriptionOnly`. It does not enumerate the exact Airplanes event. Exact installed track enumeration is stronger than opaque-bank substring guesses.

The P2.0 source runtime evidence is0.40.4, not current0.40.5. No specific absence of warnings is treated as effective rendering/material/audio verification. No native calls in the draft have been executed in this phase.

## Reproduction

```powershell
python reports/p24r_environment/collect_evidence.py
```

Executed successfully:5 relevant source scene records, source/controller/installed API hashes, retained log matches and stock clone convention captured. No production compiler edits or runtime operations were made by this workstream.
