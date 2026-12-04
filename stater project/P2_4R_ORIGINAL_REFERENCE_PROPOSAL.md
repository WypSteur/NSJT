# P2.4R — focused original-Akina terrain reference proposal

2026-11-13. **Prepared, not authorized.** Two conditional human-operated native starts; no other retries or transitions. Current plan: `reports/p24r_runtime01/plan.local.json`, both authorization flags false, both launch budgets0. No profile has been created and nothing has been staged/launched.

This original-map reference answers actual TerrainBlock material selection, not another startup/driving baseline. It is explicitly separate from the future self-contained production candidate. The original ZIP/controller remain unchanged. No accepted P2.0/P2.3/P2.4 profile is reused.

## Exact approved-action request

Allow a new `C:\Users\WypSteur\BeamNG_P24R\terrain01` profile and:

1. **Bootstrap:** one empty-menu start, then normal quit. Coordinator reviews exit0, exact effective `terrain01/current`,0.40.5/D3D12, inactive Steam Cloud/command listener, empty mods and source/protected integrity. No map, logger or source package in this first start.
2. **Reference, only after that review:** preserve bootstrap evidence; copy exactly original `gameproject_akina_day_dry.zip` plus the pinned project-authored Lua logger to the new isolated profile, without overwrite. One start; choose Mount Akina, Japan. After load, manually load/call the logger in the GE Lua console once, optionally capture Ctrl+P, then quit normally. No driving/crashing, renderer change, material mutation, Terrain/Material Editor, scene save, repair, additional level or retry.

Both starts use:

| Item | Exact value |
|---|---|
|Executable|`D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe`|
|Version /SHA-256|0.40.5.0.302427 /`43f546374d820e7249d0307cb44767f1253922c3334b4c03f59585ca93a53aea`|
|Working directory|`D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64`|
|Arguments|`-userpath C:\Users\WypSteur\BeamNG_P24R\terrain01 -nosteam -notelemetry -nosubmitcrashreport -nocmdlistener`|
|Renderer|Default selection, expected D3D12; no added renderer/window flags|
|Source ZIP|`C:\Users\WypSteur\Desktop\Not so Japan Toge\Initial D The Arcade Map Ports\gameproject_akina_day_dry.zip`|
|ZIP SHA-256|`77c4c49f70443f873c80d9c72af1a91ca44df4eca89817fd18d6e6d4d27d4b4e`|
|Staged ZIP|`C:\Users\WypSteur\BeamNG_P24R\terrain01\current\mods\gameproject_akina_day_dry.zip`|
|Logger source|`tools/nsjtP24rTerrainReference.lua`|
|Logger SHA-256|`dc3b55e424d9abb01b4428e93469a7f3e3e75c29ab0e862c9efbcc38b8391192`|
|Staged logger|`C:\Users\WypSteur\BeamNG_P24R\terrain01\current\lua\ge\extensions\nsjtP24rTerrainReference.lua`|

The logger is manually invoked only after source level load:

```lua
extensions.load("nsjtP24rTerrainReference"); extensions.nsjtP24rTerrainReference.capture()
```

Use the **GE Lua** console, not vehicle Lua. This loads only the pinned local extension through the [documented extension mechanism](https://documentation.beamng.com/modding/programming/extensions/); it does not execute an arbitrary file or open an editor. The extension has no autorun hooks and refuses duplicate capture. If the command/map fails or produces no record, preserve evidence and stop; no second capture/start is authorized.

Once approval has been explicitly received and recorded, the human runs from ordinary non-elevated Windows PowerShell **outside Codex**:

```powershell
Set-Location -LiteralPath 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter'
& .\tools\p24r_native_reference.ps1 -Phase Bootstrap -Approved
# STOP: coordinator evidence review is required before the next command.
# Only after reviewed bootstrap and coordinator release of the gate:
& .\tools\p24r_native_reference.ps1 -Phase Reference -Approved
```

`-Approved` does not grant permission by itself: the frozen plan must also contain the recorded approval and one-start budget. Each attempt is consumed before staging/start, including staging failure. There is no automatic phase transition. `prior_bootstrap` verifies the saved/current log hash, isolation, version, renderer, no loaded level and clean closure before Reference can proceed.

## Permitted writes and evidence

Allow only the new isolated profile's ordinary game data, source map Lua behavior, the one original ZIP copy, one project logger copy, local report/log/screenshot copies, and identical-byte global version-INI timestamp bookkeeping. No normal-profile, registry, installation, Steam options, security, permissions, source ZIP/controller or completed-profile changes.

The newly reviewed66-file protected reference is `reports/p24r_preparation/protected_reference.local.json`; fresh discovery confirms installation/user-folder context. Before each start the wrapper refreshes discovery/snapshot and compares against the appropriate preparation/bootstrap reference. After exit it repeats protected/source/installed/toolchain checks and saves native identity/context, launch/exit/closure records, full logs, mod database, logger lines and any local PNG captures. Historical November9/13 drift remains untouched; it is never re-labelled a passing comparison.

The plan pins13 source archives,27 installed file/member records,49 toolchain/reference files and6,514 retained evidence files. Any content/path mismatch stops the attempt; no automatic repair/restore. Evidence directories are `reports/p24r_runtime01/session_bootstrap01` and `session_reference01` and may not be reused.

## Observation acceptance

Record the original mission/TerrainBlock path, actual zero-based material pointer/list, internal name, class/ID, diffuse path, physical association and available provenance. Distinguish direct attachment from global registration. An exact source diffuse variant plus the expected binding/ground fields is material-selection evidence; dictionary creation order, shader appearance, terrain contact/friction and full behavior remain separate.

Cloud reflection classifies static/dynamic field storage without inventing semantics. Exact FMOD TrackSet matching establishes only available track registration; the logger does not play it or claim audible/physical behavior. Optional unsupported observations are Unknown, not a reason for arbitrary retries.

After this reference, stop for evidence review and canonical implementation. No complete Akina generated package, full-stage native control, Akagi, connector or terrain landscape start is authorized by this scope. A separate exact ZIP/hash and renewed approval will be required for the later self-contained Akina test.

## Prepared verification

11 targeted automated tests Passed; independent30/30 checks Passed. PowerShell AST parsing, real unapproved Reference refusal and frozen Bootstrap `-ValidateOnly` Passed without staging/start. Native Lua parsing/execution is not claimed before this test. Detailed evidence: `reports/p24r_independent_qa/REVIEW.md`, `static_review.json`, `validate_only.txt` and `reports/p24r_preparation/tests_final.stderr.txt`.
