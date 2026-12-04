# P2.4 native boundary — blocked complete-stage release

2026-11-13. **No launch/staging authorization requested for the current tree.** Required source contracts remain unresolved; packaging or staging it as complete Akina would violate the static acceptance gate. This is a technical blocker, not a request for artistic decisions.

`tools/p24_runtime.py preflight` and `tools/p24_native_preflight.ps1` refuse before profile creation. They implement no game launch or staging. A human approval flag cannot waive dependency closure. Current proposed context has package=null, authorization=false, launch_budget0; it is inspectable with:

```powershell
python tools/p24_runtime.py context
python tools/p24_runtime.py preflight
```

The second command is expected to fail with `Complete-stage release blocked`. It is not a command to launch the game. The existing P2.3 profiles/approvals are untouched and cannot be reused.

## Smallest next experiment to unblock the actual stage

**Proposed, not authorized:** one focused read-only source-contract inspection, after one fresh empty-profile bootstrap and explicit evidence review. Use a new dedicated reference profile, not a completed baseline. Inspect the *actual* source TerrainBlock material list/internal names/texture provenance, the source CloudLayer's native field metadata and `cloneOrigin`, and existing Airplanes event diagnostics. This asks a new binding/default question; do not repeat driving/crashing or general startup diagnosis.

The terrain question is first priority: determine whether the material selected by the original `.ter` is the available Akina definition or the stale duplicate, and what native names actually exist. Installed `editor/terrainEditor.lua:912–915` uses read-only `terrainBlock:getMaterials()` / `material:getInternalName()`; inspected material code supports `getFields()` / `getField()`. These queries can support a bounded logger without opening Material Editor, creating materials, changing terrain or saving anything. Do not call `findOrCreate` as an inspection method.

Before requesting that separate reference scope, prepare/pin its exact read-only logger, original-package hash, two one-start evidence gates and native wrapper. That original-source reference is not the self-contained production candidate. No source-stage dependency would be introduced into the authored world. No reference test has been built/staged/launched by this deliverable.

If static or native evidence establishes a safe source-equivalent terrain disposition, implement it in the existing full-stage compiler, resolve or explicitly scope the remaining cloud/audio/metadata contracts, rerun complete QA, and only then create/pin the full self-contained Akina ZIP. Do not quietly disable vegetation, terrain, controllers or collision to obtain a load.

## Later complete-Akina scope, conditional on readiness

Fresh intended profile: `C:\Users\WypSteur\BeamNG_P24\akina01` (not created). Revalidated installed executable on November13:0.40.5.0.302427, SHA-256 `43f546374d820e7249d0307cb44767f1253922c3334b4c03f59585ca93a53aea`.

Proposed command, **not authorized and not to run now**:

```powershell
$exe = 'D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe'
$cwd = 'D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64'
$profile = 'C:\Users\WypSteur\BeamNG_P24\akina01'
# Future reviewed native wrapper only, with default renderer:
# Start-Process -FilePath $exe -WorkingDirectory $cwd -ArgumentList @(
#   '-userpath', $profile, '-nosteam', '-notelemetry',
#   '-nosubmitcrashreport', '-nocmdlistener') -PassThru
```

Exact future authorization request must name the newly pinned ZIP/hash and permit two conditional human-operated starts outside Codex: empty menu bootstrap; then only after exit0/effective isolated `akina01/current`/D3D12/empty mods/protected checks, one complete-stage session with that single generated package and no original stage ZIPs. Preserve bootstrap evidence before staging. Consume each attempt before staging/start; stop on error or integrity mismatch, no retries or automatic phase transition. Revalidate executable and protected snapshots immediately before each start.

Test both original spawn regions via ordinary level selection, complete road/scenery/forest appearance, representative road/barrier contact and stock vehicle support/rolling/steering/braking. Inspect terminal/mid-stage zones where practical, native terrain/forest/material registrations and the scoped controller log. Capture a few Ctrl+P screenshots. No Material Editor, source editing, new renderer flags, repair or console mutation. The source flat terrain remains part of the stage; no substitute floor may mask road collision.

Collect load/exit logs, actual package/DAE/material identities, groundType declarations, source/protected hashes and human observations. Record reliable process-memory, load-time and frame-time data only if actually collected with a described method; RAM/VRAM/FPS remain unmeasured now. A new script/plan must freeze a fresh protected baseline because the pre-pause November9 snapshot no longer matches the normal profile.

After that complete Akina control passes, implement complete Akagi into this **same authored-world architecture** with shared forest/environment/controller ownership and explicit material/terrain namespaces. No connector, artistic layout, second regional mission or driving transition is authorized here.
