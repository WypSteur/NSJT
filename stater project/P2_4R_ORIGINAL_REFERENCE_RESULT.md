# P2.4R — original Akina terrain reference result

2026-11-13. **Observed native reference completed; no canonical native acceptance claimed.** Bootstrap and Reference both exited0 on BeamNG0.40.5.0.302427/D3D12 using the approved native PowerShell procedure. Both budgets are consumed and both authorizations false. No further start is authorized by this experiment.

## Direct attachment evidence

One original `theTerrain` TerrainBlock was loaded from `/levels/gameproject_akina_day_dry/terrain.ter`. Its `getMaterialCount()` is1. Native zero-based `getMaterial(0)` and the independent one-based `getMaterials()` vector both return the same material **id18282**:

| Field | Observed value |
|---|---|
|Class|TerrainMaterial|
|internalName|ASPHALT|
|groundmodelName|ASPHALT|
|diffuseMap|`/levels/gameproject_akina_day_dry/art/terrain/LookImTerrainLOL.dds`|
|persistentId|`51011c0e-adbb-44f0-8f9e-6d4592296b43`|
|Definition filename|`/levels/gameproject_akina_day_dry/art/terrain/main.materials.json`|
|Terrain squareSize / maxHeight|14 /0|

The second TerrainMaterial **id18283**, with `levels/st_kamuro_judge/art/terrain/LookImTerrainLOL.dds`, is globally registered but **absent from the actual terrain material vector**. Its observed persistentId is empty. This resolves the active source variant for this TerrainBlock/session. It does not prove a universal dictionary-registration rule, creation order, or that the second definition can never be used elsewhere.

## Supported canonical disposition

Preserve the source `.ter` bytes, ASPHALT binary lookup, dimensions, source object transformations/omissions, maxHeight and squareSize. Activate exactly the source definition observed on id18282, changing only its canonical identity and diffuse texture reference. The existing canonical DDS remains byte-identical. Preserve the other definition/source file in provenance; do not actively register its conflicting internalName/persistentId in this Akina-only candidate. No fabricated external texture, terrain relief, material mutation or load-order strategy.

Canonical registration, terrain appearance, alignment and physical contact are **Unknown** until the new self-contained candidate is tested. The original reference did not test contact or driving.

## Environment observations

CloudLayer reflection lists `cloneOrigin` and `cubemap0` as dynamic field names on the exact original consumers, absent from the returned static/editor field lists. The indexed field getters return empty strings; this is **not** proof the source metadata was erased or has no consumer. No target/cubemap is fabricated. Effect and visual equivalence remain Unknown.

The installed native SFX track set had3,307 entries and no exact Airplanes event match. Actual emitter binding and audible playback remain Unknown. The emitter's observed `useTrackDescriptionOnly` is0 although source serialization says true; no repair or causal explanation is inferred.

The disabled satellite authoring URI remains an explicit bigmap limitation. Its source geometry, existing cooked texture and hidden/nonrendering/noncolliding flags remain preserved. An unexpected native import/material failure reopens the issue; this observation is not proof of inactive resources never importing.

## Closure, diagnostics and retention

Reference exit0: `2026-11-13T09:24:58.3363943Z`; one successful logger record, no logger refusal/import-error observation in reviewed log. Original level-loaded line occurs at log time43.88713; this is not a measured full-stage canonical load time.

The original-map log contains29 error-severity entries:25 D3D12MA shutdown allocation entries and4 original controller deprecation/trace entries.18 warnings include the original TerrainMaterial registration collision. Keep exact logs; do not classify shutdown diagnostics as new map-specific regressions or verified leaks.

13 source archives,6,514 retained evidence files,49 frozen toolchain/reference files and27 installed file/member records pass. Reviewed protected contents match, with only the authorized identical-byte version-INI timestamp exception. Historical November9/13 normal-profile drift remains retained without attribution or restoration.

Independent reference QA: **34/34**; independent environment interpretation: **30/30**. Reproduce:

```powershell
python reports/p24r_reference_qa/review.py
python reports/p24r_native_environment_review/review.py
```

Evidence paths under the repository:

- `reports/p24r_runtime01/session_reference01/` — frozen logs, native context, launch/exit, closure and integrity collection.
- `reports/p24r_reference_review/observation.local.json` — parsed direct observation, SHA-256 `ca001bb01722483313f386c485a664374a4b9d6c3f2b17eff48c044431f6ea1d`.
- `reports/p24r_runtime01/session_reference01/logger_lines.local.json` — matching frozen native record, SHA-256 `95c67082139243f17e21384e36bf3f46c17e43a70b2267be2702d606168391ff`.
- `reports/p24r_reference_qa/REVIEW.md`, `review.local.json` and `reports/p24r_native_environment_review/REVIEW.md`, `checks.json`.
- `reports/p24r_reference_review/completed_reference_profile.local.json` —1,001 completed profile-file fingerprints; completed session retention has38files.
- `reports/p24r_reference_review/pre_result_documents/` — earlier reports/instructions retained before current status updates.

The consumed approval proposal is unchanged. The source-only profile `C:\Users\WypSteur\BeamNG_P24R\terrain01` is closed and retained. A new complete-stage approval must name its own fresh profile, generated ZIP/hash and one-start gates.
