# P2.1 — Akina road-chain control result

**Observed result:** the original Akina road and marking assets loaded in the new `japan_p21_probe` level on **BeamNG 0.40.4.0.296339 / D3D12**. The user confirmed **“Yes—support, steering and braking worked.”** This is a successful bounded road-chain/material/contact control, with a spawn-fixture defect. It is not a road-pair or full-stage compatibility result.

## Observed runtime evidence

Native session: **2026-11-06 13:19:04–13:22:11 CET**, PID **19156**, exit **0**. Only `/levels/japan_p21_probe/main.level.json` loaded, then ended normally. Logged level load was **1.549 s**, a single observation rather than a benchmark. Vehicle: `bx`, `vehicles/bx/200bx_gtz_M.pc`. Source/staged Akina ZIP and control package hashes match their reviewed pins.

The five preserved **1280×720** screenshots show textured road, white/yellow markings and the vehicle at several road positions, surrounded by void and sky. HUD speeds are 4, 5, 10, 9 and 6 km/h; the speed sequence alone is not a braking test. The user's explicit confirmation supplies the qualitative steering/braking observation. No support floor or substitute collision object exists in the generated scene. Effective friction and exhaustive road-contact coverage remain Unknown.

![Akina road-chain control](<C:/Users/WypSteur/Desktop/Not so Japan Toge/beamng-japan-codex-starter/reports/p21/runtime/session_control01/screenshots/423753c2e772f9fff107682b0400c8d8a01f0abffde68b0b66525086d4195781.png>)

The executed read-only diagnostic returned:

- Actual `p21_akina_road` collision mode `Visible Mesh Final`; markings `None`.
- Both objects reported `renderEnabled:false`, while the photographed road/markings were visible. This observation does not establish a universal interpretation of the flag; no render-enabled duplicate was introduced.
- All **three actual Material objects** were non-auto-generated and identified `/levels/japan_p21_probe/art/road_subset.materials.json` as their definition file. Actual `mapTo`, groundType and all **13 nonempty texture fields** matched the selected source definitions.
- All 13 compiled DDS candidates existed in the VFS. Original PNG references reported absent, as anticipated for these cooked packages. Screenshots corroborate visible appearance; no claim about every shader layer or exact draw call is made.
- Road groundType was `ASPHALT_OLD`; marking materials returned empty groundType. Wheel-selected groundmodel/friction remains unmeasured.

Frozen runtime log SHA-256: **`b3783d42b3b6418e13a4db5adc6410c3ebd850ee63ef4350b95ec271a2269f06`**. Raw session evidence remains under `reports/p21/runtime/session_control01/`. Parsed diagnostics, screenshot review and **24 passing evidence/integrity checks** are under `reports/p21/control_review/`.

## Observed defects and limits

The log has **9 E / 6 W** lines. All nine error lines concern missing optional level-selector `_preview.png` (four requests, four 404 responses, one image error), before road loading. Warnings comprise three selector spawn-signature messages, one missing level-specific license-plate template, inactive achievements and swapchain extent. No road texture load error, source-controller getVar error, ASPHALT collision warning, instrumentation exception or D3D12 allocation diagnostic was identified in this control log. The missing preview is a generated-level UI defect, not a missing road texture.

At the delayed three-second inspection, vehicle forward differed **85.344°** from the proposed longitudinal heading. That sample is not a complete initial-pose trace. Source geometry and placement were correct; the spawn marker convention was miscalibrated. Installed spawning applies two 180° yaw corrections, and native vehicle forward −Y with column-major marker interpretation predicts the observed horizontal heading within **0.087°**. This supports a bounded fixture correction, not a general claim about every engine transform.

**Prepared outside profiles:** `build/p21/release03/` corrects only generated spawn marker rotations, adds first-update plus settled pose diagnostics, and adds a project-authored selector card. Source road/marking scene records, geometry placements, material definitions, source ZIPs and the executed release02 package remain unchanged. The revised orientation is still **Proposed until runtime-tested**. Release03 was built from the currently installed template; its template hash is recorded and its runtime compatibility is Unknown. It has not been staged.

**71 automated tests passed** (11.650 s), including 16 P2.1 tests. Both retained release02 and new release03 static verifiers pass. Tests explain the measured old heading and check corrected rotation algebra; they do not simulate BeamNG contact or certify the new heading. Independent QA corroborated the completed control's material/contact/integrity scope and reviewed the correction derivation.

## Verified session integrity versus subsequent external state

Frozen native before/after records both identify **0.40.4** with executable SHA-256 `fff6bde231d4d676c3e7d94ef0341e66c91d608b8a83104562fefb44ad12e19f`. Across that session protected file contents and registry observations matched; only the allowed identical-byte global version-INI timestamp changed. All 13 original archive hashes and 122 completed-baseline fingerprints still match. These are bounded recorded-session checks.

**Current read-only discovery differs:** installed version is now **0.40.5.0.302427**, Steam build **26461569**, executable SHA-256 **`43f546374d820e7249d0307cb44767f1253922c3334b4c03f59585ca93a53aea`**. Other BeamNG processes were observed, and the normal profile/global version INI now differ from the frozen control closure. Cause and exact transition timing are not inferred. These later observations must not be relabeled as mutations caused by the earlier control, nor ignored by overwriting its protected reference.

Details: `reports/p21/control_review/current_runtime_drift.local.json`. No external process was stopped, normal settings restored, installation rolled back or old guard silently repinned. Both approved starts are consumed. Pair remains unauthorized; its old executable/protected-reference guards intentionally block continuation.

## Recommended next experiment — Proposed, currently blocked

Keep the successful 0.40.4 control evidence. Once the separate game session is finished, inspect the relevant updated build conventions and capture a stable **new** version-specific protected reference without overwriting old evidence. Prepare a fresh isolated scope for the installed build, using corrected fixture metadata and early/settled pose checks. Obtain explicit staging/launch approval before any game start.

The first same-level pair still needs both Akina and Akagi chains present simultaneously, actual material/texture resolution for all seven definitions and observed contact on each. Diagnostic free-camera vehicle placement between the disconnected patches requires its own explicit approval; it does not satisfy the final continuous-driving requirement. Stop on orientation/settling/render/contact failure without automatic correction or retries. Shared-material conflicts and full-stage controllers/forests/environment/performance remain later gates described in `P2_1_PROBE_IMPLEMENTATION.md`.

**Stop:** no new launch command is enabled now. No connector, combined full-stage scene or procedural terrain has been built.
