# P2.2S — Source/native stipple investigation

2026-11-08. **Observed native symptom; cause Unknown.** Completed profiles were read, never changed. No renderer, source LOD, shader, alpha, source texture or graphics-setting workaround was applied.

## Evidence

The seven accepted P2.2R screenshots qualitatively show clean close views, intermediate stippling, farther simplified/solid appearance and a clean close return on both the unmodified source DAE and corrected derivatives. They lack measured camera pose/FOV/selected detail, so matched-condition equivalence is not established retroactively.

Both original carG DAEs have the same `base00/start01/node_a200` hierarchy and empty `bb_autobillboard25`; all four node matrices are identity. One modeled 486-triangle mesh exists. The converter preserves those elements and their numeric text. Suffixes 200 and 25 are authored naming evidence, **not measured transition distances**.

Source materials are version1.5 with `translucentBlendOp: None`. Neither explicitly authors alphaTest/alphaRef/translucent/opacityFactor/baseColorFactor; native defaults remain Unknown. Akina alone references opacityMap. Its decoded highest mip is uniformly white; common base-color alpha is254..255. Those values do not identify native coverage, shader or LOD transition behavior.

The completed P2.2R cache contains one CDAE and two native imposter DDS files per shape, including the unmodified control. All three color imposters are byte-identical (`806d10bfb9760a24e867771beb9bbcd0bd3696f7d941871ff23f4f033e2d8932`); all three normal imposters are byte-identical (`15a395cc94bd99349dce860d7867129de0ffe3133aad863ad91ecfe75e8fd6fd`). They are256×128, with decoded alpha0..255. This verifies cache generation, **not active draw selection or stipple causation**. CDAE binary differences are not interpreted as geometric differences.

[Official TSStatic documentation](https://documentation.beamng.com/modding/levels/level_classes/tsstatic/) describes screen-space LOD and billboard details, with selection influenced by distance, FOV, shape size, viewport and detail adjustment. This supports investigating transitions; it does not diagnose this symptom.

| Hypothesis | Evidence rank and limitation |
|---|---|
| Authored/native LOD or imposter transition | Plausible: billboard node and native imposter products observed. Active detail and transition mechanism Unknown. |
| Alpha/coverage handling | Possible: imposter alpha varies. White source opacity weakens a simple transparent-map explanation, without disproving native coverage paths. |
| Conversion regression | Not established: source control has similar qualitative symptom, exact protected bytes/numbers and imposter products match. |
| D3D12 defect or graphics preset | Unknown; no comparative renderer/settings experiment performed or authorized. |

## Reproducible observation preparation

`tools/p22s_observe.py` emits at most one `P22S_VIEW` record per second after three seconds, capped at300. It reads camera position/quaternion/FOV/mode/window pixels, target origin/world bounds/center, Euclidean camera-to-center distance, configured forceDetail, skin and instance-color settings. Getter evidence comes from installed `mcp/tools/camera.lua:46–56`, `core/camera.lua` exports and `editor/objectScreenSizeViz.lua`. No camera or world mutation occurs. Unavailable readings carry errors. A supported world-TSStatic active-detail getter was not found; the ShapePreview detail API is editor-only, so **activeNativeDetail remains Unknown**.

Hold a close view≥5s and capture; move straight outward to intermediate, distant, return intermediate and close, holding/capturing each. Keep FOV/window/settings unchanged. Match screenshots to stable log samples with timestamp uncertainty recorded. Compare actual distances/orientations and screen size rather than presuming all separated objects share a LOD.

The initial red/blue binding session can gather these supporting observations, but its tinted materials do not give matched source-equivalent shading. A separate `build/p22s_binding/release02/reference_observed` fixture retains all accepted material/mesh/scene bytes and adds only logging/title changes. **It is not staged or included in the initial runtime approval.** The initially mislabeled release01 output is retained as a rejected preparation artifact; see the material report. A later separately approved observation may narrow correlations. Do not require root-cause certainty to prepare the road importer.

## Reproduction and limits

```powershell
python reports/p22s_stipple/analyze.py
python -m unittest discover -s tests -p test_p22s_observe.py -v
```

Full independent findings, cache fingerprints, source fields and installed callsite excerpts: `reports/p22s_stipple/FINDINGS.md` and `source_native_evidence.local.json`. The four observer tests verify bounded generated logging and distance arithmetic, not execution inside BeamNG. Root cause, measured transition thresholds, matched-condition source equivalence and production visual acceptability remain Unknown. No converter-blocking regression has been established by this symptom alone.
