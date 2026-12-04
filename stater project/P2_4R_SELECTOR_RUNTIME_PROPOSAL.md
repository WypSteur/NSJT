# P2.4R — corrected selector / complete Akina runtime proposal

2026-11-13. **Prepared, NOT authorized.** Previous session ended without loading Akina because invalid UI image paths caused the native selector to reset to West Coast. The seven-value metadata correction is verified statically; native selection and complete-stage acceptance remain Unknown. Previous builds/profiles/sessions are retained.

## Two conditional human-operated starts

1. Create fresh `C:\Users\WypSteur\BeamNG_P24R\akina02` for one empty-menu Bootstrap; quit. Coordinator verifies exit0, no wrapper failure, exact `akina02/current`,0.40.5/D3D12, inactive Steam/Cloud/listener, empty mods and all source/protected/retained integrity. Nothing is staged in this start.
2. Only after that review, copy exactly the corrected self-contained package and unchanged read-only logger below into the confirmed isolated current folder, without overwrite. One Candidate session; select Not so Japan Toge in Freeroam and verify selection persists **before choosing Play**. If it remains on another level, quit and report immediately; do not load the fallback map or retry. No automatic transition.

The separate profile preserves failed `akina01` and its settings/logs/caches intact. The bootstrap is a new-profile isolation gate; no historical startup diagnosis, renderer experiment or completed control is repeated.

| Item | Exact scope |
|---|---|
|Executable /version|`D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe`,0.40.5.0.302427|
|Executable SHA-256|`43f546374d820e7249d0307cb44767f1253922c3334b4c03f59585ca93a53aea`|
|Working directory|`D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64`|
|Arguments|`-userpath C:\Users\WypSteur\BeamNG_P24R\akina02 -nosteam -notelemetry -nosubmitcrashreport -nocmdlistener`|
|Renderer|Default D3D12 selection, no override|
|New package|`build/p24r_akina/release03/not_so_japan_toge.zip`,308,943,922bytes|
|Package SHA-256|`a8402b7912d5ec2693232860a190185865837bb1c38ff1f95a447fe6f8452130`|
|Staged package|`C:\Users\WypSteur\BeamNG_P24R\akina02\current\mods\not_so_japan_toge.zip`|
|Unchanged logger|`tools/nsjtP24rCandidateReference.lua`,6,872bytes|
|Logger SHA-256|`5ed86d4fddd4f311547c1cd596ea72f77290b03db028a3f13370b7d4b69879f7`|
|Staged logger|`C:\Users\WypSteur\BeamNG_P24R\akina02\current\lua\ge\extensions\nsjtP24rCandidateReference.lua`|

Only info.json UI image references differ from the previous package. Geometry/scenes/forest/collision/materials/controller/registry and all texture payloads remain unchanged. No original stage ZIP is mounted.

## Bounded Candidate observations

Confirm the selected card/spawn displays **Not so Japan Toge — Akina technical candidate**, then Play once. Inspect road textures/markings, scenery, forest, terrain/sky and accessible original spawn regions. Take Ctrl+P captures; F8 camera inspection is allowed, no F7 relocation. Unvisited regions/contact tests remain Unknown.

Use the same stock **Cherrier Ardente S410Q Frisson (DCT)** via normal vehicle selector/Ctrl+E, model `vivace`, configuration `vehicles/vivace/ardente_S_410Q_DCT.pc`. No tuning or saved defaults. Check stationary support, gentle rolling, steering/braking and a cautious barrier touch; no stress/crash testing or quantitative friction inference. Reach other regions by ordinary driving where practical, without level switching.

After observations, run once in **GE Lua**:

```lua
extensions.load("nsjtP24rCandidateReference"); extensions.nsjtP24rCandidateReference.capture()
```

Wait for **`P24R_CANDIDATE_CAPTURE_COMPLETE — you may quit normally`**, then quit normally and wait for PowerShell to finish collection. The marker means the record was emitted, not that acceptance passed. On error/refusal/no marker, preserve the message and quit without repeating. A wrong mission, invisible/missing mandatory resource, unexpected falling/contact or crash stops testing; no reload, repair or retry.

No F11/Material/Terrain Editor, extra console commands, original-source or geometry/material changes, normal/completed/failed profile edits, installation/Steam/registry/permissions/security changes, graphics API changes, Akagi, connectors or new terrain. Allow ordinary isolated game data, project diagnostics, local logs/captures and optional whole-process RAM samples, plus identical-byte global version-INI timestamp bookkeeping only. RAM samples are not Akina-only peaks, VRAM, FPS or frame-time measurements.

## Guarded native procedure

After explicit approval and coordinator gate release, ordinary non-elevated native PowerShell **outside Codex**:

```powershell
Set-Location -LiteralPath 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter'
& .\tools\p24r_native_selector.ps1 -Phase Bootstrap -Approved
# STOP for coordinator review; do not run Candidate until released.
& .\tools\p24r_native_selector.ps1 -Phase Candidate -Approved
```

Prepared plan `reports/p24r_selector_runtime01/plan.local.json` has both approvals false/budgets0. Source/engine/retention scope is frozen through five preparation records and exact lists; optional memory uses the tested corrected object representation and saves native exit before optional summary. Each gate is consumed before staging/start. Candidate requires actual clean Bootstrap review, and post-exit collection explicitly records wrong-level loads separately from integrity failures. No automatic transition or retry.

The user's staging/launch boundary requires renewed approval for this newly pinned package and fresh profile. After the corrected attempt, report native selection/load/terrain/forest/material/contact evidence and stop. Full source gameplay/environment/audio equivalence remains separate and unaccepted.
