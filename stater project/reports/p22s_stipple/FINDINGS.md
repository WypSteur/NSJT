# P2.2S source/native stippling research

2026-11-08 Europe/Paris. Read-only source, accepted build and completed-profile cache inspection. No BeamNG launch, staging, rendering/property changes or completed-profile writes. This report does not require stipple root cause to block road importer preparation.

## Observed / Verified by static inspection

Both source DAEs have the same named visual hierarchy: `base00` contains `start01` and the empty `bb_autobillboard25`; `start01` contains geometry-bearing `node_a200`. All four node matrices are identity. There is one 486-triangle mesh; no second explicitly modeled low-detail geometry was found. The two derivatives preserve those nodes, ordering, matrix numeric text and geometry relationships. Their exact seven approved material-identity attribute edits do not touch these LOD-related names. The numeric suffixes 200/25 are naming evidence, not measured distance thresholds or proven runtime detail IDs.

Source definitions are version1.5, `translucentBlendOp: "None"`; neither explicitly authors `translucent`, `alphaTest`, `alphaRef`, `opacityFactor` or `baseColorFactor`. Their absence records source fields, not a claim about native defaults. Akina has the source opacity map; Akagi omits it. Decoded highest DDS mip for Akina opacity is uniformly white RGBA255; common base-color alpha is254..255. These are payload observations, not shader sampling/cooked-mip/alpha-test proof. All original maps remain unchanged. Original TSStatic flags include collision/decal `None`, playAmbientfalse, useInstanceRenderDatatrue, isRenderEnabledfalse. Generated diagnostic visibility copies explicitly author isRenderEnabledtrue. No instanceColor is authored. Existing runtime queries for isRenderEnabled are not taken as a definitive visibility interpretation.

The completed P2.2R `carg01/current/temp/levels/japan_p22_canonical/art` contains nine engine-created cache files: one CDAE, one `dae.imposter.dds`, and one `dae.imposter_normals.dds` per shape (unmodified control + two derivatives). All three color imposter DDS files are **byte-identical**, SHA256 `806d10bfb9760a24e867771beb9bbcd0bd3696f7d941871ff23f4f033e2d8932`; all three normal imposters are byte-identical, SHA256 `15a395cc94bd99349dce860d7867129de0ffe3133aad863ad91ecfe75e8fd6fd`. Each is256×128 with decoded alpha spanning0..255. CDAEs differ, as expected from different resource identities; no binary semantic equality is asserted. Imposter-cache existence establishes generation, **not selection in a particular screenshot** or the cause of stippling. Hashes, sizes, source paths, node matrices, fields and installed-callsite excerpts are in `source_native_evidence.local.json`.

The accepted P2.2R seven captures already show solid close, stippled intermediate, farther simplified shapes, stippled return, solid close on both unmodified source and derivatives. No camera coordinate/FOV/native selected detail was recorded then. Do not retrofit metrics to old screenshots. Independent preceding QA observation is retained in `reports/p22r_comparison_review/independent_qa.md`; this investigation does not reclassify the equivalence as fully proven under matched camera conditions.

## Official and installed evidence

[Official TSStatic documentation](https://documentation.beamng.com/modding/levels/level_classes/tsstatic/) describes screen-space LOD affected by distance, FOV, shape size/scale, viewport/projection and global detail adjustment. It also describes shape-defined billboard details. This makes source LOD/imposter transitions a plausible investigation path; neither docs nor suffixes identify the present symptom's cause. Do not alter `forceDetail`, detail adjustment, renderer or source content in this bounded observation.

Installed source evidence is fingerprinted with exact excerpt line ranges:

- `lua/ge/extensions/mcp/tools/camera.lua:46–56`: supported reader `get_camera_state` calls `core_camera.getPosition()`, `getQuat()`, `getFovDeg()`, `getActiveCamName(0)`.
- `lua/ge/extensions/core/camera.lua:1812–1817,1846–1848,1871–1877`: getter implementations read finalCameraData; exports2139+.
- `lua/ge/extensions/editor/objectScreenSizeViz.lua:40–46,83–86,109–122`: target `getWorldBox()`, bounds `getCenter()`, camera-center `:length()`, camera getters and Canvas `getWindowClientSizeXY()`. We use these getters without opening editor, drawing overlays or invoking its GUI.
- `lua/ge/extensions/editor/shapeEditor.lua:477–499`: current detail is `shapePrev.mCurrentDL`, with `getDetailLevelCount` on the editor ShapePreview object. That object/API is not evidence of a getter on the world's TSStatic. **No world-consumer active-detail getter is established.** The observer does not call preview, native detail methods or invented TSStatic APIs.
- `lua/ge/extensions/editor/materialEditor.lua:1421–1422`: installed field support for baseColorFactor/opacityFactor; no Material Editor path is invoked by the helper.

## Proposed reproducible observation; not performed

Use the new approved diagnostic session only if root's reviewed runtime scope includes this read-only logger. Keep normal default D3D12, graphics settings, FOV, source flags and sources untouched. F11/Material Editor remains closed.

`tools/p22s_observe.lua_fragment(names, interval_s=1.0, max_samples=300)` returns locals `p22sObserverReset()` / `p22sObserverUpdate(dtReal)`. The caller invokes reset in its existing mission-start hook and update in its existing update hook. It emits `P22S_VIEW` once per second after3seconds, maximum300 records. Per record: sample and accumulated real elapsed time; camera xyz, quaternion, FOV degrees, mode, window client pixel dimensions; every named target's shape, object origin, world bounds/center and measured Euclidean distance to bounds center. It also reads configuredforceDetail, useInstanceRenderData, instanceColor and skin. Each unavailable/read-error field is explicit or omitted with error; **activeNativeDetail is always Unknown**. No write, camera movement, controls, log-file calls, renderer/editor/LOD manipulations or material changes are made. Native getters remain subject to a future runtime verification; 4 static tests do not prove working Lua hook execution.

Operator sequence: frame all three groups close, hold still≥5s and Ctrl+P; move F8 straight outward with comparable framing to an intermediate/stipple frame, hold≥5s and Ctrl+P; farther frame hold/capture; return through same approximate intermediate position hold/capture; return close hold/capture. Keep all groups in frame wherever practical and do not change zoom/FOV/window. Log coordinates/FOV document actual achieved equality or mismatch, not promised exact distances. Repeat close view on each tinted derivative if necessary to make body colors distinguishable. Distances to each target differ because placements differ; compare actual records rather than declaring all targets in the same native LOD. Match screenshots to retained log time and nearest stable view record; report matching uncertainty. No automatic camera path is authorized or implemented.

Tinted diagnostic appearance is intentionally different from production/source-equivalent materials. If stippling persists or differs under tint, that alone does not establish exact source-equivalent shader behavior. Retain the accepted P2.2R reference package unchanged; proposed additional unmodified material reference observations require a separate future reviewed scope if absent from the new fixture. Do not label color diagnostics as a new source-equivalent visual acceptance.

## Hypotheses and unknowns

1. **Proposed, supported by native products:** transitions involving the authored native detail/imposter chain; neither active detail nor transition dithering was measured.
2. **Unknown:** shader/native rendering treatment during any transition; white opacity/top-level alpha evidence weakens a simple transparent source-map explanation but does not disprove all alpha/coverage/LOD paths.
3. **Not supported as isolated cause:** conversion identity edits; unchanged source control shows same qualitative symptom and generated imposter payloads are equal.
4. **Unknown:** global detail/preset/antialiasing role; none changed or causally tested. No assertion of engine defect or D3D12-specific failure.

No production-blocking converter regression has been established from stippling alone. Complete source-equivalent equivalence at matched observation conditions and root cause remain Unknown. A runtime with new coordinate logs can narrow correlations without changing protected source visuals.

Reproduce: `python reports/p22s_stipple/analyze.py`; `python -m unittest discover -s tests -p test_p22s_observe.py -v`. Four tests passed,0.010s initially; final rerun recorded separately by root. These read source/cache evidence and write only new report artifacts, never the completed profile.
