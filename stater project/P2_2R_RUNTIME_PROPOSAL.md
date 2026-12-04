# P2.2R — Controlled native COLLADA comparison

2026-11-08, Europe/Paris. **STOP: both approved starts completed and are consumed/disabled. COLLADA import Passed; material registration Passed; effective material isolation Unknown.** Source control and both derivatives load; intermediate-view stippling remains unexplained. See `P2_2R_RUNTIME_RESULT.md`. No further staging/launch is authorized. Approval and the original scope are preserved in `reports/p22r_runtime01/approval.local.json` and `approved_scope_preserved.md`. Procedures below are historical; do not rerun them.

## Pinned comparison

Package **`build/p22r/release01/japan_p22_canonical.zip`**, SHA-256 **`8f1a27321d2585d6f9b5fb97cb6b091ba7fea93932d1d7cb2ce3db10a5043aa0`**,2,923,039bytes. This is newly built content, not the failed ZIP, despite retaining the internal level name/path for unchanged material/texture references. Repeat release02 is byte-identical. See `P2_2R_COLLADA_IMPORT_FIX.md` for exact seven-span DAE comparisons and independent QA.

Only this generated package may be staged. It contains one unmodified Akina source-DAE control/two labelled instances, two corrected derivative meshes/four prior instances, four material definitions including test-only control/floor, and four unchanged source DDS payloads. Original Akina/Akagi ZIPs remain build inputs only. No source materials, mesh geometry, LOD, collision flags or derivative placements are altered. No diagnostic tint or Material Editor use. Known optional selector `_preview.png`404 remains separate from mesh acceptance.

## Exact launch context and two conditional starts

Fresh root: **`C:\Users\WypSteur\BeamNG_P22R\carg01`**. Expected effective path `carg01\current`. Both root and session directories must be absent before their first use. No completed profile or normal settings are touched.

Executable **`D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe`**, product0.40.5.0.302427/build302427, SHA-256 **`43f546374d820e7249d0307cb44767f1253922c3334b4c03f59585ca93a53aea`**. CWD is its Bin64 directory. Default renderer, expected D3D12. Exact unchanged argument pattern:

```text
-userpath C:\Users\WypSteur\BeamNG_P22R\carg01 -nosteam -notelemetry -nosubmitcrashreport -nocmdlistener
```

1. **Bootstrap:** one human-operated start from ordinary non-elevated native Windows PowerShell outside Codex. Create only the fresh root; reach main menu and quit normally. Do not load a level. Coordinator must review exit0, effective path/build/D3D12, Steam/cloud/listener suppression, empty mod database, no loose level overrides, source/history/protected integrity and no lingering process. Failure consumes the attempt and stops the experiment.
2. **Comparison:** only after that successful reviewed Bootstrap, preserve its logs/database; copy only the pinned generated ZIP to the new `current\mods` without overwriting; verify source/staged hashes; make one native start. Select **NSJT P2.2R COLLADA comparison**, capture the observations below, quit and stop for review. No automatic transition, reload or retry.

Reviewable code: `tools/p22r_runtime.py`, `tools/p22r_native.ps1`. Plan: `reports/p22r_runtime01/plan.local.json`, Bootstrap and Comparison both consumed/disabled. The wrapper consumes each one-start budget/session even if staging/start fails. All earlier plans/packages remain intact. All launch commands below are retained history; do not rerun them:

```powershell
Set-Location -LiteralPath 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter'
& .\tools\p22r_native.ps1 -Phase Bootstrap -Approved
# STOP for actual evidence review; Comparison stays disabled until reviewed.
& .\tools\p22r_native.ps1 -Phase Comparison -Approved
```

Read-only validation command:

```powershell
& .\tools\p22r_native.ps1 -Phase Bootstrap -ValidateOnly
```

Neither the agent nor the validation command launches/stages. A version/hash change blocks the scope pending review; no renderer/permission/install repair is authorized.

## Human observations

Use **F8** free camera and **Ctrl+P** captures only. No F11, Material Editor, highlight/isolate, Save/Apply, console mutation, graphics/LOD/material edits, altered colors, object moves or game repair. Do not drive/crash into these props to infer road collision: original collisionType is None and the floor is explicitly diagnostic.

| Role | Original-flags position | Visibility-diagnostic position |
|---|---|---|
| Unmodified Akina source control |[-12,0,2]|[-12,8,2]|
| Corrected Akina derivative |[-4,0,2]|[-4,8,2]|
| Corrected Akagi derivative |[4,0,2]|[4,8,2]|

Check the three groups at a close view where body/window/wheel details are readable. Capture medium/distant and return views if all assets look correct; note any stipple/disappearance without changing source LOD. These are qualitative frames, not measured ranges. Original rotations/tilts and flags remain; the labelled render-enabled row provides visual access without silently changing originals.

**Stop immediately on NoMesh/NoMaterial, missing/incorrect props, loading failure or crash.** Quit normally if possible, preserve evidence and do not restart. No further observations require a restart. If graphics look correct, finish a few captures and quit normally.

Read-only level diagnostics log six `P22R_CONSUMER` records and three `P22R_DEFINITION` records (two canonical definitions plus original-slot source-control definition). Inspect actual shape paths/targets/slot lists and rejection/fallback logs, definition provenance, all expected channel paths and compiled DDS existence. Globals/slot text alone do not prove effective rendering.

## Decision table and acceptance

| Observed outcome | Interpretation / action |
|---|---|
| Source-copy control fails | Native unmodified relocated input is not established; examine packaging/paths/native source acceptance. Do not declare namespace cause. Stop. |
| Source control loads, one/both corrected derivatives fail | Packaging/context control works; derivative identity/native semantics or editing remains blocked. Preserve exact parser evidence; no retry. |
| All three meshes load with expected visible details, no NoMesh and no unexpected regression | **COLLADA import: Passed** within this fixture; source-style serialization is supported for these derivatives. This does not isolate namespace prefixes from all reverted lexical normalizations. |
| Both canonical definitions register independently with correct fields/provenance | **Material registration: Passed**; Akina opacity retained, Akagi omission retained. |
| Meshes load, registered fields correct, actual per-draw identity remains unobservable | **Effective material isolation: Unknown.** No overall prototype success or full-stage progression. |
| Native rendering evidence establishes the intended independent definitions, plus source-equivalent appearance/integrity | Record the actual evidence and tested scope; do not infer applicability to forest/terrain/controller consumers. |

All acceptance requires source/protected/history integrity and normal exit/evidence collection. Expected ancillary selector thumbnail404/licenseplate fallback/UI signature warnings must be reported separately; they are not proof of a mesh issue. No unexplained geometry/material regression or source fallback may be accepted. Existing white opacity/identical shared channels make natural pixels insufficient to distinguish all draw bindings. Any later diagnostic discriminator/GPU inspection requires a separate concrete scope; none is included here.

## Integrity and evidence

Guards pin all13 source archives, **1375 retained failed/completed-history/profile/build files**,21 installed fingerprints,35 protected-file snapshots and fresh current tool/test/config/new-build fingerprints. Failed original package/registry/profile/logs remain hash-verified. The old v1 converter is separately archived; current converter changes are authorized project code changes, not alterations to past evidence. The canonical registry file remains byte-identical across old/new builds.

Before/after collection includes discovery, native identity/environment/argv/CWD, raw logs/summary, exit/closure, active mod set/staged hashes, protected diff and screenshot source/copy SHA checks. Preserve Bootstrap log bytes before staging. Recheck all source/history/tool/installed hashes. No cloud upload/report submission. Permit only new isolated game settings/caches/logs and project-authored read-only diagnostics, plus observed identical-byte global version-INI timestamp bookkeeping. Any other protected change blocks continuation. No normal-profile, completed-profile, installation, registry, Steam, security or permissions edit is authorized.

## Approval scope

Request approval for exactly **one fresh empty Bootstrap plus one conditional Comparison**, human-operated outside Codex, using the pinned package/profile/executable/CWD/flags above and F8/Ctrl+P observations only. Stop on any failure, and stop after final evidence review even if native import succeeds. No original-ZIP staging, failed-package reuse, editor test, unrelated repair, full stages, roads/connectors or terrain generation. This request follows the user's explicit renewed staging/launch boundary.

## Verified runtime — empty Bootstrap only

User reports closed. Native session **2026-11-08 18:18:50–18:19:42 CET**, PID17332, exit0, no failure/collection errors. Raw log **76,665bytes**, SHA-256 **`59f8563107c26d7ae31c792d618e45606f356212925712264feab339253a0926`**, matches frozen/current bytes. Exact carg01/current userpath, build302427/D3D12, inactive Steam/cloud and disabled listener are verified. No level load, no mod ZIP/loose level override, empty mod database and no lingering BeamNG process. Log0E/15W: twelve slow-extension startup messages, one slow UI-app query, swapchain extent and UI-router signature warning. No map was loaded, so these warnings do not establish a map performance problem.

**19 review checks pass**, including13 source archive hashes/sizes/mtimes,1375 retained history/profile/build fingerprints,90 current tool/test/config/build pins and21 installed fingerprints. All35 protected contents/sizes and registry match; only the allowed identical-byte global version-INI timestamp changed. Review: `reports/p22r_bootstrap_review/verification.local.json`; read-only Comparison preflight passes in `comparison_preflight.local.json` alongside it.

At Bootstrap review, Bootstrap authorization/budget were false/0 and Comparison true/1; no Comparison session/staging existed at that time. Those are historical Bootstrap facts. The subsequent Comparison is now complete and reviewed; both pairs are false/0. Its distinct import/registration/isolation verdicts are recorded in `P2_2R_RUNTIME_RESULT.md`.
