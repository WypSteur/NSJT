# P2.5 — first complete same-level native acceptance

**Prepared, NOT authorized.** 2026-11-13. User P2.5 section11 requires renewed explicit permission before runtime staging or launching. Both earlier phases' approvals are consumed. No P2.5 profile, staging or game session exists.

## Exact package and native context

- Build: `build/p25_combined/release03/not_so_japan_toge.zip`, 571,784,205 bytes.
- Package SHA-256: `60bcd9ecf0e97fb04d30252eb7cdf37f659c3770752b603bd8240f97c492b912`.
- Separate diagnostic helper: `tools/nsjtP25Diagnostic2.lua`, SHA-256 `bb78e0b3f3f97fe031f2c43d89c91a95540b3c30bf6d708dd969023fe8030cfd`.
- Fresh profile: `C:\Users\WypSteur\BeamNG_P25\combined01`; expected effective path `...\combined01\current`.
- Executable: `D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe`, version0.40.5.0.302427, SHA-256 `43f546374d820e7249d0307cb44767f1253922c3334b4c03f59585ca93a53aea`.
- Working directory: the same executable's `Bin64` directory. Default renderer, expected D3D12.
- Arguments, unchanged: `-userpath C:\Users\WypSteur\BeamNG_P25\combined01 -nosteam -notelemetry -nosubmitcrashreport -nocmdlistener`.
- Reviewed plan: `reports/p25_runtime02/plan.local.json`; wrapper: `tools/p25_native.ps1`.

Only the generated ZIP and this separate diagnostic helper may be staged after a reviewed bootstrap. Neither original stage ZIP is mounted. The helper's `precheck`/`capture` are read-only; its explicitly authorized `place` method performs bounded diagnostic vehicle placement. It is **not** a read-only extension as a whole and is not part of the production world controller/package.

## Two conditional human-operated starts

Operate ordinary, non-elevated Windows PowerShell **outside Codex**, from the repository:

```powershell
Set-Location -LiteralPath 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter'
& .\tools\p25_native.ps1 -Phase Bootstrap -Approved
```

This command remains blocked until the coordinator records the user's explicit approval, exact scope hashes and one-start budget. PhaseA creates only the fresh profile, opens the empty menu and collects evidence after normal exit. Do not select a map. **Stop for coordinator review** of exit0, effective combined01/current, 0.40.5/D3D12, suppression/cloud state, empty mods and source/protected/completed-profile integrity. A consumed or failed attempt is not retry permission.

Only after reviewed Bootstrap acceptance and its recorded protected-after reference:

```powershell
& .\tools\p25_native.ps1 -Phase Candidate -Approved
```

PhaseB stages exactly one generated ZIP in `current/mods` and the pinned helper in `current/lua/ge/extensions`. It preserves bootstrap logs/db, verifies source/staged hashes, then starts once. No automated next phase, reload, second map, Akina-only repeat or Akagi-only control is authorized.

## In-session procedure and stop markers

1. Choose **Not so Japan Toge - Akina + Akagi technical candidate** in Freeroam. Confirm selection stays on this map before Play. Stop on selector fallback, missing scenery/roads/forest/terrain, falling, import error or crash.
2. Use the stock **Cherrier Ardente S410Q Frisson (DCT)** through the ordinary vehicle selector. Internal accepted configuration: `vehicles/vivace/ardente_S_410Q_DCT.pc`. No custom parts/tuning.
3. Before driving acceptance, run once in **GE Lua**:

```lua
extensions.load("nsjtP25Diagnostic2"); extensions.nsjtP25Diagnostic2.precheck()
```

Continue only at **`P25_PRECHECK_PASSED`**. The logger checks exactly one canonical mission, two named TerrainBlocks with their actual selected Material identities/textures, one Forest manager, all 35 type paths, four spawns, expected scene names/material registrations and native positions. The omitted-position witness must be exact origin; translated coordinates use 0.002m tolerance for float representation. Registered Materials alone do not prove every consumer's draw binding. `P25_STOP`, a getter failure or missing marker means quit and preserve evidence; do not repeat or repair.

4. Inspect Akina's road/scenery/textures/vegetation, stationary tire support, gentle rolling, steering, braking and a representative barrier at low speed. Capture a few Ctrl+P images and note defects. Inspect terminal regions where practical; unvisited areas remain unverified.
5. If explicitly approved, use each of the following targets **at most once**, only after the precheck. These are temporary diagnostic access within this same loaded level:

```lua
extensions.nsjtP25Diagnostic2.place("akina_parking")
extensions.nsjtP25Diagnostic2.place("akagi_default")
extensions.nsjtP25Diagnostic2.place("akagi_himeyuri")
```

The optional Akina parking/Himeyuri visits help inspect both source spawn/terminal regions. The Akagi default placement is the minimum needed to drive both disconnected regions in one session. Each call uses the named original SpawnSphere pose and the installed `spawn.safeTeleport` procedure, with no added height, traffic removal or unlimited search. The native routine may adjust placement for safety; target pose is a request, not proof of the final settled pose. Wait for settling and inspect. Stop on unexpected displacement or impact; no F7 drop or repeated placement. This is an explicitly labelled test mechanism, never a production world transition system.

6. Check Akagi scenery/forest/terrain/textures, basic support, gentle rolling, steering, braking and a low-speed roadside barrier. Capture both regions' actual appearances and observations. No requirement for driving continuously between them exists before connectors.
7. After the checks, run once:

```lua
extensions.nsjtP25Diagnostic2.capture()
```

At **`P25_CAPTURE_COMPLETE - you may quit normally`**, close the game normally. On any error/missing marker, retain the message and quit without retry. The wrapper then saves exit/logs/screenshots, whole-process approximately1Hz memory samples, active package identities and integrity checks. Do not close PowerShell before collection finishes. No F11/Material/Terrain Editor, source Lua execution, material/weather/graphics changes, scene saves or extra console commands.

## Acceptance and evidence review

Required: exit0; one canonical level load; only the generated ZIP active; native canonical meshes without NoMesh; both terrain material attachments; one Forest manager/35 types; four spawns; source-equivalent rendering/markings/scenery; human support/rolling/steering/braking on both regions. Record barriers and terminals actually inspected. Review actual native object/material/groundType data, warnings/errors, source integrity and regression evidence. Material registration is separate from effective per-consumer rendering; TSStatic evidence is not ForestItemData or TerrainMaterial evidence. Exact wheel-ground selection/friction remains Unknown without dedicated measurements.

Report measured load duration and process working-set/private-byte samples where available. Current scripts do not measure reliable frame time or VRAM, so those remain Unknown. Keep D3D12 shutdown allocator diagnostics separate from map-specific failures; never infer a leak verdict from them alone.

The plan pins thirteen immutable archives, 29 installed code/member records, 13,853 completed/history files and a new 66-file protected reference. Allow ordinary new isolated game data/caches/settings, the project controller/helper and local evidence. Only an identical-content global version-INI timestamp rewrite is excepted. Stop on contents/configuration changes, isolation mismatch, unexplained import/render/material/collision failure or crash. Do not change the normal/completed profiles, installation, Steam options, registry, permissions or security settings; no repairs, deletion, retry, connector or artistic placement.

**Approval requested:** at most these two conditional user-operated starts, staging only after coordinator-reviewed Bootstrap, plus the three bounded diagnostic placement targets and the above evidence collection. Approval authorizes no later starts or full source-behavior claim. After this combined session, review results and stop.
