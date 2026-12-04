# P2.0 runtime baseline preparation

**Current status, 2026-11-06:** both separately approved original-map baselines are complete on **0.40.4/D3D12**, with level load and exit 0. The user reports driving/crash testing on both; eight Akagi screenshots are preserved. Akina uses `probe01/current`; Akagi uses separate `akagi01/current`, with only its corresponding original ZIP active. All 13 source ZIP hashes match P0; protected contents are unchanged across these map sessions apart from permitted identical-byte global INI timestamp bookkeeping. See `P2_AKINA_RUNTIME_BASELINE.md` and `P2_AKAGI_RUNTIME_BASELINE.md` for scope, diagnostics and unverified physical/sample checks. **Both Akagi starts are consumed. Stop; no further staging or launch is authorized.** `P2_1_INTEGRATION_PROPOSAL.md` recommends a future one-level dependency/material/contact probe only. No integration level has been built. Earlier blocked/retry procedures below are retained history, not current instructions or authorization.

## Observed — scope and repository checkpoint

P0/P1 are approved. Initial local Git commit **`f63c9f310929a84a02cba4716db276f60035ea04`** contains project instructions, source, tests, provenance metadata and essential P0/P1 technical documentation. It contains no source ZIP, extracted third-party geometry, generated binary preview or installation-path configuration. No remote or push was created. P0/P1 technical documentation snapshots are under `docs/p0/` and `docs/p1/`; full generated catalogs remain ignored local reports.

This phase prepared scripts, static sample locations, protected-file fingerprints and approved runtime attempts. **Historical state before the successful P2.0R/native controls: three failed Akina bootstrap starts; no game window/map observed in those attempts.** The original attempt crashed, and the revised attached attempt exited with `0x03000004` before a fresh log. At that historical point isolated Akina data existed; no source ZIP had been staged and neither stage had been loaded. The original run rewrote the global version INI with identical bytes and a changed timestamp; the revised attempts left the entire protected snapshot unchanged. Normal-profile settings, registry, Steam launch options and installation startup.ini were not edited. Rights remain unknown; project intent is private local experimentation.

## Observed — installed runtime

Read-only Steam manifest, PE metadata and documented user-folder configuration agree:

| Item | Observed value |
|---|---|
| Executable | `D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe` |
| PE FileVersion / ProductVersion | `0.40.4.0.296339` |
| Steam build ID | `26298565` |
| Global INI | `C:\Users\WypSteur\AppData\Local\BeamNG\BeamNG.drive.ini` |
| INI version | `0.40.4.0` |
| Normal profile | `C:\Users\WypSteur\AppData\Local\BeamNG\BeamNG.drive\current` |
| Profile selection evidence | No userFolder key in global INI; documented default exists |
| Install startup.ini UserPath | Empty |
| Checked registry userpath_override | No value observed |

Machine-specific executable hashes, paths and protected-file snapshots are retained only in ignored `reports/p2/runtime/*.local.json`. The global INI's version could reflect a previous run; independent executable metadata corroborates it here. The read-only discovery records existing processes so a later run can reject simultaneous BeamNG sessions.

The current official documentation supports a per-session `-userpath`, direct executable launch, `-level`, window/renderer selection and local logging. It does not guarantee a complete OS write sandbox. [Launch arguments](https://documentation.beamng.com/modding/programming/launch_arguments/), [version and user-folder discovery](https://documentation.beamng.com/support/version/), [user-folder behavior](https://documentation.beamng.com/support/userfolder/). Accessed 2026-11-05.

## Observed — initially approved actions and arguments (historical, failed bootstrap)

Approval is required by the user's P2 instructions **before launching BeamNG or changing its user-data configuration**. This is a user-defined gate, not a tool/skill approval requirement. All preparatory work can remain reviewable without crossing it.

The user explicitly approved these actions. Only the first Akina bootstrap occurred; the historical flags below must not be retried unchanged:

1. Create these two fresh, separate directories:
   - `C:\Users\WypSteur\AppData\Local\BeamNG_P2\akina`
   - `C:\Users\WypSteur\AppData\Local\BeamNG_P2\akagi`
2. Bootstrap each with the executable/arguments below, initially to the main menu. Permit game-authored settings, logs and caches within isolation. Inspect effective userpath from the first local log before loading any source map. If the engine uses a `current` child, record that observed path; never guess or seed both possible locations. Close normally before staging its map ZIP.
3. Copy only `gameproject_akina_day_dry.zip` into Akina's **observed isolated userpath** `mods/`, and only `gameproject_akagi.zip` into Akagi's equivalent directory. Compare source/destination SHA-256 before loading. Preserve original bytes; do not unpack or rewrite the packages.
4. Launch each original map separately using the baseline arguments. Source-provided `mainlevel.lua` executes as part of normal map loading; it was statically reviewed, not proven harmless or correct by execution. Capture local evidence and close normally before collecting/rotating logs.
5. Compare normal profile settings/control-file fingerprints, global INI, startup.ini and registry observations before/after. Stop on a userpath mismatch, unexpected normal-profile change, source hash mismatch, crash or an already running BeamNG process. Retain evidence; do not automatically restore or delete user data.

Initially approved budget: **up to four starts**, one bootstrap and one source-stage session per isolated root. No connector, combined map, scenery edit, installation write, registry edit or Steam launch-option change was proposed. The game-authored global INI timestamp rewrite was detected and recorded. Akina's isolated root now exists; Akagi's does not. Both are disjoint from the normal profile and installation.

Executable for every start:

```text
D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe
```

Akina bootstrap arguments:

```text
-userpath C:\Users\WypSteur\AppData\Local\BeamNG_P2\akina -windowed -gfx dx11 -notelemetry -nosubmitcrashreport -nocmdlistener -nosteam
```

Akagi bootstrap arguments:

```text
-userpath C:\Users\WypSteur\AppData\Local\BeamNG_P2\akagi -windowed -gfx dx11 -notelemetry -nosubmitcrashreport -nocmdlistener -nosteam
```

The corresponding baseline adds:

```text
# Akina
-level gameproject_akina_day_dry -vehicle pickup -useDefaultPc
# Akagi
-level gameproject_akagi -vehicle pickup -useDefaultPc
```

`launch_plan.local.json` stores argv arrays, not shell-built strings. No launch executor is implemented in the preparation tool. Do not use `-nouserpath`, which targets installation storage, or `-safemode`, which disables the test mods. No supplied Lua API or remote control protocol is invented here.

The proposed `-nosteam` explicitly disables Steam integration; if this installed copy cannot start that way, stop and report the failure rather than silently retry with different integration/profile behavior. Refresh discovery and protected-file snapshots immediately before any approved run.

## Proposed — controlled baseline procedure

Desktop first; no VR and no traffic. Use the same stock pickup/default configuration, renderer and recorded graphics settings for both stages. Record the exact resolved vehicle/configuration, graphics preset, resolution, controller type, game version and source hash. Fresh-profile onboarding/settings are a setup step, not a measured load-time result. No performance number is assumed.

For each stage:

1. **Isolation preflight:** recheck executable/source hashes, no existing game process, fresh/disjoint environment, protected-file snapshot and effective userpath log. Keep only that stage's mod present. If the engine resolves another userpath, stop before loading the stage.
2. **Rendering/materials:** inspect the road, painted lines, shoulders, barriers, vegetation, signs, sky and satellite/background geometry. Capture local images from fixed recorded positions. Check whether source `isRenderEnabled:false` objects render, missing-material indicators, texture errors, unexpected transparency and omitted scenery. Log what is actually visible; a source field alone is not a rendering result.
3. **Road contact:** at the two terminal zones and three middle-stage samples, inspect stationary tire/road contact, slow roll, steering and braking in both directions where feasible. Record falls, hovering, discontinuities and apparent collision mismatch. Contact appearance is visual evidence, not calibrated friction measurement.
4. **Barriers/shoulders:** perform deliberate low-speed contacts at nearby accessible barriers, record exact location and vehicle/configuration, and note pass-through or phantom contact. No destructive scenery editing or high-speed crash requirement is implied.
5. **Ground-model behavior:** record source material's requested groundType and any effective runtime value actually available through verified tooling/UI. Observe skid/audio/particle cues but do not infer a numeric friction coefficient from them. If no effective value is exposed, leave it Unknown.
6. **Terminal zones:** inspect geometric edge probes, barriers, seams and surrounding free space. The P1 candidates are not already approved external connections. Akagi's upper terminal sample has approximately +9.43% outward local grade and needs particular attention.
7. **Evidence closure:** save local screenshots or video, position/direction, weather/time settings, symptoms, source/vehicle/config hashes and per-check result. Collect logs immediately after closure; compare source/profile fingerprints. Do not upload a support bundle or screenshot.

Each check has `Not run / Observed pass / Observed issue / Unknown`, evidence paths and notes. A clean log cannot set collision/rendering checks to pass. Absence of screenshots or logs remains Unknown, never a passing test.

## Observed — static sample plan

The local launch plan includes ten exact, source-triangle-supported inspection samples. Terminal samples come from P1; AI path fractions nominate middle zones, then actual triangles support every populated XYZ. Source material slots and barycentric evidence are retained for all middle samples.

| Stage / zone | Source scene XYZ, metres | Supporting slot |
|---|---|---|
| Akina start | `[39.659,33.410,1130.000]` | `MI_akina_dry_road_00` |
| Akina 25% | `[425.889,1042.011,1046.490]` | `MI_akina_dry_road_00` |
| Akina 50% | `[707.577,1537.846,906.357]` | `MI_akina_dry_roadother_00` |
| Akina 75% | `[1099.647,2182.368,783.504]` | `MI_akina_dry_road_00` |
| Akina end | `[2073.325,2126.140,668.017]` | `MI_akina_dry_road_00` |
| Akagi start | `[1987.970,1969.861,469.891]` | `MI_akagi_dry_road_00` |
| Akagi 25% | `[1982.158,1356.216,368.536]` | `MI_akagi_dry_road_00` |
| Akagi 50% | `[1637.138,489.243,241.117]` | `MI_akagi_dry_road_00` |
| Akagi 75% | `[905.345,188.640,115.853]` | `MI_akagi_dry_road_00` |
| Akagi end | `[1.176,1.541,0.082]` | `MI_akagi_dry_road_00` |

Akina's exact midpoint uses the additional asphalt-labelled `roadother_00` surface, so a primary-road-slot-only search would miss it. This is a classification-subset issue, not evidence of a missing road or failed collision. The original mesh/material and placement remain unchanged. These static points do not authorize an unverified teleport API; reach them by normal driving/editor inspection or a separately verified local mechanism during authorized testing.

## Verified by test — prepared evidence tools

`tools/p2_discover_runtime.ps1` performs read-only discovery and writes a local JSON report. `tools/p2_runtime.py plan` builds argv/sample proposals and protected-file hashes; it cannot start the game or copy mods. `collect` copies available existing logs to a separate local evidence folder, hashes them and classifies severity/keyword leads. `compare` reports new/removed issue signatures and count changes after stripping time prefixes. It never decides physical acceptance.

```powershell
.\tools\p2_discover_runtime.ps1
python tools/p2_runtime.py plan
python -m unittest discover -s tests -v
# After an authorized run, use its observed effective userpath:
python tools/p2_runtime.py collect '<effective-isolated-userpath>' --output reports/p2/runtime/evidence/<session-id>
python tools/p2_runtime.py compare '<first-summary.json>' '<second-summary.json>' --output reports/p2/runtime/log_comparison.json
```

Tests cover disjoint path rejection, timestamp-normalized error comparison, source-preserving log collection and absent-log Unknown behavior. Additional phase verification records source/profile integrity and catalog/sample consistency in `reports/p2/verification.json`. Existing normal-profile logs were not treated as results for this baseline. At that preparation checkpoint runtime evidence consisted only of the failed bootstrap log and stage rendering/contact checks were Not run. The later successful source-map sessions and remaining Unknowns are documented in the two baseline reports linked above.

Collect logs after normal game exit. The collector records source-stability and copy-hash checks; a live-changing log is not a frozen session record. `snapshot` refreshes protected-file fingerprints, and `compare-protected` records added/removed/changed files and registry-observation changes without modifying either profile. Screenshots, resolved vehicle/settings and physical observations still require explicit per-sample evidence records.

`plan` is a fresh-environment preparation command and deliberately rejects an existing test root; preserve the recorded original/retry plans rather than overwrite them after a run. Its code now omits the flags implicated in this installed-version failure and marks renderer selection as an observation to record, not an established DX11 baseline.

## Unknown — remaining runtime limits and next experiment

Per-session userpath is documented; complete suppression of global version-bookkeeping writes is not. Protected snapshots cover the normal settings and control files, not all Windows/Steam/GPU caches. The bootstrap must verify actual isolation before source loading. A global/profile mutation ends the experiment; no silent fallback to the normal profile is allowed.

After explicit runtime approval and a completed baseline, the smallest useful **P2.1 proposal** is one unchanged road-bearing shape plus its original collision/material configuration referenced from a separate probe. Test one source dependency at a time, then coexistence and one true material conflict. Build no connector. A further reviewed implementation scope is needed before creating that probe level; it is not built by this preparation task.

## Historical — authorized bootstrap result and crash stop

The user explicitly approved the isolated runtime baseline. One Akina **bootstrap only** was launched with the exact proposed arguments. No source ZIP was copied into its mods folder and neither stage was loaded. The process exited during startup before a targetable game window appeared. No immediate retry followed under the initial approval; later retries required the revised approval documented below. Akagi was never launched.

The isolated `current/beamng.log` records a fatal Lua error at installed `lua/ge/client/parseArgs.lua:58`: the `-windowed` branch calls a missing global `setFullScreen`. Read-only inspection of that installed source confirms the branch. A subsequent D3D11 `Invalid ShaderModel` error and C++ crash are also logged; their causal relationship is not proven. No map compatibility or contact result can be inferred from this pre-map failure.

The logged effective userpath is the Codex package-local cache representation of the approved logical directory. `os.path.samefile` confirms both paths identify the same filesystem directory; this is an observed alias, not a different game profile. The game appended `current/`, resolving an earlier uncertainty. The global BeamNG INI was rewritten with **identical bytes/SHA-256** and a changed modification timestamp. Normal-profile settings/logs and installation startup.ini in the protected set did not change. The game log explicitly records saving its version to that global INI; per-session userpath therefore does not prevent this bookkeeping write.

Stable local log evidence was collected to `reports/p2/runtime/evidence/akina-bootstrap/`, with source/copy hash checks. Raw logs and the small crash dump remain local; no support report was uploaded. That attempt ended under the approved stop-on-crash condition. `reports/p2/runtime/runtime_result.local.json` records the failed bootstrap separately from the unrun map checks.

## Historical — revised approval and startup blocker

The user explicitly replied **“Approve revised isolated baseline.”** This authorized reuse of the original roots, preserving failed evidence, with **both** `-windowed` and `-gfx dx11` omitted. Other flags remained `-userpath <stage-root> -notelemetry -nosubmitcrashreport -nocmdlistener -nosteam`. The exact approved argv and approval are retained in `reports/p2/runtime/runtime_retry_plan.local.json`.

Revised budget was up to **four additional starts**. Two were used, both Akina bootstrap attempts. The first returned PID 32244, then disappeared without a fresh log or targetable window; its exit code is Unknown. A second start kept the launching PowerShell attached using `WaitForExit()` to capture an exit status. PID 33200 exited after approximately 48 ms with decimal `50331652`, hexadecimal `0x03000004`. No fresh game log or window appeared. The existing log still matches the original failed bootstrap's SHA-256; it is not evidence from either revised attempt.

BeamNG's official support identifies this code as **Failed to create user directory**. A registry override is listed as a possible cause, but our refreshed discovery found no override; the actual cause remains **Unknown**. The effect of removing the earlier flags on renderer/Lua startup is also Unknown because this failure occurred before logging. [Official exit-code reference](https://documentation.beamng.com/support/troubleshooting/common_exit_codes/#0x3000004---failed-to-create-user-directory), accessed 2026-11-05.

`reports/p2/runtime/retry_attached_launch.local.json`, `retry_attached_exit.local.json` and `retry_result.local.json` record this evidence. A protected snapshot taken **after the final exit** matches the pre-retry snapshot exactly, including timestamps, contents and registry observation. No ZIP was staged, Akagi's directory was not created, and no stage Lua, rendering, contact or performance test was reached. No permissions, security settings, registry, installation or normal-profile repair was attempted. No support upload occurred.

**Historical stop state after the revised attempts:** runtime baseline incomplete; startup failure stopped those tests. The two unused starts were not used to work around the failure. The separately authorized P2.0R controls and subsequent original Akina session succeeded; these do not establish a unique cause for the earlier failure. Geographic preparation is complete. No connector or coexistence level has been built. The next proposed experiment is a separate Akagi baseline after review of the completed Akina report. Any staging or further launch requires a concrete reviewed scope and explicit authorization.
