# P2.2 — Self-contained carG runtime proposal

2026-11-08. **STOP: both approved starts are consumed/disabled. Prototype acceptance Failed at native DAE XML import despite exit0; intended effective binding remains Unknown.** See `P2_2_CARG_RUNTIME_RESULT.md`. No retry or new staging/launch is authorized. Approval and the original scope are preserved under `reports/p22_canonical_runtime01/approval.local.json` and `approved_scope_preserved.md`. The remaining procedure is historical, not an instruction to run again.

## Concrete candidate

Candidate: `build/p22_canonical/prototype02/japan_p22_canonical.zip`.

SHA-256: **`7e3f996d550e11464442b6435253f247f9cdf61068ea0eb55ae15222bed02964`**.

Size **2,897,591 bytes**, 16 runtime files: two generated identity-only DAE derivatives, two independent source-equivalent material definitions, four byte-identical source DDS payloads, generated scene/metadata/read-only diagnostics and a labelled floor material. Original-source flags plus a labelled visibility instance are retained for each pilot. There is no TSStatic.skin remapping, alternate colored material, extra diagnostic mesh, source controller or original stage VFS reference. Accepted installed dependencies are enumerated and byte-checked in `base_game_dependencies.json` (five requested symbols, 20 logical paths, 29 evidence members). Normal engine/vehicle dependencies remain inherent to running BeamNG.

`prototype03` was rebuilt with the saved `prototype02/registry.json` and has the identical package SHA. `prototype01` is retained failed-build history: initial file-iteration ordering made its dependency report fail self-verification. Sorting typed edges fixed the report; no source or runtime retry was involved. Only prototype02 is the proposed runtime candidate.

## Two conditional starts, with review between

Profile: **`C:\Users\WypSteur\BeamNG_P22\canonical01`**, expected effective path `canonical01\current`. It must not exist before Bootstrap. All completed Akina/Akagi/P2.1/P2.1B/P2.1C and normal profiles remain untouched.

Executable: `D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe`, product **0.40.5.0.302427**, SHA-256 `43f546374d820e7249d0307cb44767f1253922c3334b4c03f59585ca93a53aea`. Working directory is that executable's **Bin64** folder. Recheck version/hash immediately before every start; an update blocks the test pending review. Default renderer, expected D3D12; no -gfx/-windowed arguments.

Exact native arguments for both starts:

```text
-userpath C:\Users\WypSteur\BeamNG_P22\canonical01 -nosteam -notelemetry -nosubmitcrashreport -nocmdlistener
```

1. **Bootstrap:** human-operated ordinary non-elevated Windows PowerShell outside Codex creates the fresh root and makes one empty-menu start, then quits normally. No map or mods. Stop for coordinator review: exit0, expected effective path, build302427/D3D12, Steam/cloud/listener suppression, empty mod database, protected/source/history integrity and no loose level overrides. A failure consumes the attempt; no retry.
2. **Prototype, conditional on that reviewed Bootstrap:** preserve its logs and mod database; copy only the pinned generated `japan_p22_canonical.zip` into `canonical01\current\mods` without overwriting. Recheck source and staged hashes. **Do not copy original Akina or Akagi ZIPs.** Make one native start, select **NSJT P2.2 self-contained carG**, perform the observations below, quit normally and stop for evidence review. No reload, repair or automatic transition.

Reviewable wrappers and plan: `tools/p22_canonical_native.ps1`, `tools/p22_canonical_runtime.py`, `reports/p22_canonical_runtime01/plan.local.json`. Bootstrap and Prototype are both consumed/disabled. The wrapper refuses absent recorded approval and consumes its phase's one-start budget/session before staging/launch. All launch commands below are retained history; do not run them again:

```powershell
Set-Location -LiteralPath 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter'
& .\tools\p22_canonical_native.ps1 -Phase Bootstrap -Approved
# STOP for actual coordinator review before the next command is enabled.
& .\tools\p22_canonical_native.ps1 -Phase Prototype -Approved
```

Preparation/read-only verification does not launch or stage:

```powershell
python tools/p22_canonical_runtime.py preflight reports/p22_canonical_runtime01/plan.local.json Bootstrap
& .\tools\p22_canonical_native.ps1 -Phase Bootstrap -ValidateOnly
```

## Human observations and material acceptance

Use **F8** free camera and **Ctrl+P** only. No F11/Material Editor, highlight/isolate, scene/material Save/Apply, console mutations, materialDebugViz changes, forced LOD or graphics API changes. The P2.1C preview crash is retained evidence; this test does not attempt to diagnose it.

| Instances | Position in metres | Purpose |
|---|---|---|
| nsjt_akina_original_flags | [-4,0,2] | Source render/collision/rotation settings |
| nsjt_akagi_original_flags | [4,0,2] | Source render/collision/rotation settings |
| nsjt_akina_visibility_diagnostic | [-4,8,2] | Clearly labelled generated render-enabled instance |
| nsjt_akagi_visibility_diagnostic | [4,8,2] | Clearly labelled generated render-enabled instance |

Take close, medium, distant, medium-return and close-return views with both groups identifiable. Capture body/window/wheel texture detail and any stippling, white/orange fallback, disappearance, shadow or distance-dependent difference. These bands are qualitative framing, not invented metre/LOD measurements. Retain source rotations including tilt. Do not move/duplicate objects or modify materials to improve the result. The floor supports the entry vehicle; these props have collision None and this is no source-road/contact test.

Read-only level Lua emits `P22_CANONICAL_CONSUMER` and `P22_CANONICAL_DEFINITION`: source derivative paths, raw slots/targets, queried registered materials, exact definition provenance/fields, absent Akagi opacity, present Akina opacity and cooked DDS existence. These are useful consistency evidence, **not alone proof of effective draw bindings**.

**Important evidence limit:** independent inspection found the Akina opacity DDS uniformly white, including all compressed mip blocks; base/normal/roughness payloads are identical between pilots. Correct source-equivalent natural appearance may therefore be visually indistinguishable between the two definitions. No readily verified safe per-draw Material identity getter was found. Do not equate unique slots, two globals, good pixels or a white opacity debug view with proven independent rendering.

Record separate results:

- **Runtime loading/appearance gate:** exit0, one new level, only one generated ZIP active, expected source-like textures/details, both source-derived props observable in their labelled visibility instances, no missing dependency/fallback/unexplained regression, intact integrity evidence.
- **Effective material-isolation gate:** requires supported renderer-facing evidence that each consumer draws with its intended independent definition, in addition to the source-equivalent field provenance. If the first session provides no such evidence, verdict **Unknown**, even when the loading/appearance gate passes. No overall prototype acceptance or all-stage conversion follows automatically.
- **Failure:** crash, incorrect/invisible source-derived props, missing texture/material/shape, fallback/generated original target, merged fields, source/protected/history mismatch, wrong isolation/version/renderer or evidence collection error. Stop immediately; preserve logs/screenshots and no retry.

If appearance succeeds but exact binding remains Unknown, prepare one separately approved diagnostic-only discriminator or supported graphics capture outside the Material Editor preview path. Its altered diagnostic properties must be labelled and kept separate from the actual source-equivalent acceptance; no such material or second mesh is built now. This is the smallest remaining evidence blocker, not permission to tint this candidate.

## Integrity and collection

The plan retains all 13 original source pins, completed-history/profile fingerprints, installed code fingerprints, generated package entries and toolchain/build hashes. Collect before/after discovery, identity/environment/CWD/argv, raw log and summary, exit/closure, protected snapshots/diff, active mod set and screenshot source/copy hashes. Recheck source archives and completed-history bytes after exit. No uploading crash reports or assets. Allow isolated game-created settings/caches/logs and the generated read-only Lua; allow only identical-byte global version-INI timestamp bookkeeping outside the new profile. Any other protected change stops the test.

Native logs may distinguish missing mappings and actual texture lookup problems, but shutdown diagnostics must be compared with prior baselines rather than automatically blamed on the map. No FPS, RAM, VRAM or load-time target is inferred.

## Approval requested

Approve exactly the two conditional user-operated starts above, fresh-root creation and **only** the one pinned generated ZIP copy after reviewed Bootstrap. Permit F8/Ctrl+P, local evidence collection and isolated game data as stated. Exclude original-ZIP staging, old-profile/install/Steam/security changes, editor tests, altered diagnostic materials, full stages, connectors and terrain. Stop on any failure, and stop after the Prototype evidence review even if it succeeds. Renewed approval is required by the user's explicit P2.2 execution boundary.

## Verified runtime — empty Bootstrap only

The user reports closed. Native session 2026-11-08 **00:28:42–00:29:09 CET**, PID19444, exit0, collection errors none. Frozen/current log hashes match: **57,341 bytes**, SHA-256 `6555c66e7c635a82f02f566b8a8b9593728921e4d554f1e57d917d96a399d494`. Exactly the expected canonical01/current userpath, 0.40.5/build302427 and D3D12 are observed; Steam inactive, cloud sync inactive, command listener disabled. No level load, no mod ZIP or loose level override, empty mod database. Log has **0 E /2 W**: swapchain client extent and UI router signature warnings, with no map loaded.

**20 review checks pass**, including all13 source hashes/sizes/mtimes, 992 retained history/profile fingerprints, 82 toolchain/build fingerprints and 21 installed fingerprints. All35 protected contents/sizes and registry match; only the allowed identical-byte global version-INI timestamp changed. Fresh discovery finds no BeamNG process. Review: `reports/p22_canonical_bootstrap_review/verification.local.json`; successful Prototype read-only preflight: `prototype_preflight.local.json` in the same folder.

At that Bootstrap review, Bootstrap authorization/budget were false/0 and conditional Prototype authorization/budget were true/1; no prototype session or staging existed yet. Those are historical Bootstrap facts. The subsequent Prototype is now complete and failed; both authorization/budget pairs are false/0. Bootstrap success does not prove fixture loading, rendering or effective material isolation.
