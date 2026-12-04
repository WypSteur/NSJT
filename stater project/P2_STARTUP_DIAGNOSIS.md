# P2.0R — focused startup diagnosis

Date: 2026-11-06, Europe/Paris. **No BeamNG start was performed by the agent in this investigation.** The approved, subsequent user-performed normal control is recorded in the addendum below. The read-only investigation changed no protected configuration, permission, registry, Steam option, source archive or installation file. GIS and map integration were not extended.

**Current outcome:** the separately approved user-performed isolated probe also succeeded. Native PowerShell + explicit Bin64 CWD + non-AppData userpath + retained suppression flags reached the menu and exited 0. See the final addendum. Startup is unblocked for this configuration; source-stage baselines remain unrun. Earlier proposals below are retained as history, not remaining launch authorization.

## Observed — diagnosis and its limits

Two distinct failures are established. Attempt 1 reached engine/Lua startup and failed in the installed `-windowed` handler. Attempt 3 exited before a fresh log with the documented user-directory initialization code. The underlying filesystem operation/path/Win32 error for attempt 3 was not captured, so its root cause is **Unknown**. Attempt 2's game exit code is also Unknown.

The earlier account missed a confound: attempts 2/3 changed the **working directory**, as well as display arguments and quoting. The package-cache path is an observed resolver effect, not proof of permission denial or the failure's cause. Current non-mutating directory-access checks succeed.

Existing normal-profile evidence shows this same build previously worked through Steam: the launcher began **2026-11-05 22:08:36 CET**, identified `Steam.exe` as parent, ran with only the launcher executable in its recorded command line, and recorded game exit **0** after approximately 925 seconds. The matching game log used the default normal profile, initialized Steam and **D3D12**, loaded West Coast USA and shut down normally. This is historical log evidence, not a newly observed UI/control run and not an Akina/Akagi result.

## Observed — exact historical reconstruction

All three requested the same executable:

```text
D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe
```

Its recorded/current SHA-256 is `fff6bde231d4d676c3e7d94ef0341e66c91d608b8a83104562fefb44ad12e19f`; PE version is `0.40.4.0.296339`. Launcher PE version agrees. No official clean-install file manifest was obtained; this does not certify installation integrity.

These are the exact **requested argument strings** reconstructed from this chat's local execution transcript, not a recovered OS command-line/environment block from each exited game:

```text
# Attempt 1, PID 31100
-userpath C:\Users\WypSteur\AppData\Local\BeamNG_P2\akina -windowed -gfx dx11 -notelemetry -nosubmitcrashreport -nocmdlistener -nosteam

# Attempt 2, PID 32244; attempt 3, PID 33200
-userpath "C:\Users\WypSteur\AppData\Local\BeamNG_P2\akina" -notelemetry -nosubmitcrashreport -nocmdlistener -nosteam
```

| Context/result | Attempt 1 | Attempt 2 | Attempt 3 |
|---|---|---|---|
| Start, CET on Nov 5 | 22:52:37, log timestamp | 23:04:13, execution record | 23:04:57.6749401 UTC+1 record |
| Launch method | PowerShell `Start-Process`, Normal window style, PassThru | Same | Same; retained process and called `WaitForExit()` |
| Explicit game working directory | **None supplied** | Installation root | Installation root |
| Expected default directory | `Bin64`, per PowerShell full-FilePath default; actual child CWD not captured | Explicit installation root | Explicit installation root |
| Game exit | **Unknown numeric code**; logged fatal Lua/C++ crash | **Unknown**; disappeared | **50331652 / 0x03000004** |
| Fresh log/window | Log yes; targetable window no | Neither observed | Neither observed |
| Map loaded / ZIP staged | No / no | No / no | No / no |

Attempt 3 end record is `2026-11-05T22:04:57.7227837Z`. The approximately 48 ms between saved timestamps brackets observation after `Start-Process` returned and exit recording; it is **not a measured full process lifetime**. The crash XML for attempt 1 has ExceptionType/ExceptionCode 0; it does not supply a trustworthy numeric process exit code. Shell exit 0 in execution history is not the game's exit code.

The calling shell for all three was the bundled `...codex-primary-runtime\dependencies\native\powershell\pwsh.exe`, with its command launched in the project directory. No `-Credential`, `RunAs`, `-Environment` or `-UseNewEnvironment` appeared. No environment override was made in the recovered launch scripts. The historical context records danger-full-access for all three; that is not a Windows token measurement. PowerShell normally inherits the caller's environment. **Exact historical environment values, effective game tokens, package attributes and actual child CWD were not saved and cannot be reconstructed exactly.** The present whitelisted environment, including PATH, is retained locally in `reports/p20r/current_environment.local.json`; it must not be substituted for those missing historical blocks.

The preserved extraction is `reports/p20r/historical_launches.local.json`, referring to this chat's transcript lines 1034, 1223 and 1257. It records shell provenance and launch statements without copying unrelated chat/account contents.

## Observed — independent failure analysis

**First failure:** `reports/p2/runtime/evidence/akina-bootstrap/beamng.log:210` reports missing global `setFullScreen` in `lua/ge/client/parseArgs.lua:58`, with the current argument explicitly `-windowed`. Read-only installed-source inspection confirms that branch calls `setFullScreen(false)`. A search of installed `lua/ge` finds calls at lines 56/58, with no Lua definition found there; this does not enumerate native bindings. The absent runtime global at that call is established. Whether it is a release bug, initialization-order problem or installation mismatch is Unknown. No patch is proposed.

The next logged D3D11 `Invalid ShaderModel` and C++ crash occur within milliseconds. Their causal relationship to the Lua failure is Unknown. The successful historical normal run used D3D12; forcing DX11 introduced another difference. No evidence establishes defective hardware or drivers. Removing `-windowed` avoids requesting that source branch but has **not** been shown to complete startup.

**Later failure:** attempt 3's captured code is officially described as **Failed to create user directory**. It does not identify the attempted path or a specific access-denied error. The old 39,996-byte log is unchanged, SHA-256 `84c0f0f9d2379a32ed2b1d9a9797a3c99ff0205dab3ac078366d38a8f478ffc5`; it belongs to attempt 1. Neither revised attempt established an effective game userpath, renderer or Lua result. Holding the launch shell attached did not cure the failure, so a detached-shell explanation alone does not explain attempt 3.

## Verified by test / Observed — present Windows preflight

Independent evidence is in `reports/p20r/windows_review.local.md`.

| Check | Result and scope |
|---|---|
| Present identity | `DESKTOP-J688B68\WypSteur`, SID ending 1001; medium integrity, elevation 0, administrator membership deny-only. No escalation. |
| Present package/token | Python reports IsAppContainer 0, no package identity, token virtualization disabled. These facts do not negate the observed filesystem redirection. |
| Relevant environment | USERPROFILE `C:\Users\WypSteur`; LOCALAPPDATA `...\AppData\Local`; APPDATA `...\AppData\Roaming`; TEMP/TMP `...\AppData\Local\Temp`; SystemRoot `C:\Windows`; AMD64. No present variable name matching BEAMNG, STEAM, COMPAT, DXGI or VULKAN. Historical child values Unknown. |
| Existence and identity | Akina root/current exist; Akagi root absent. Isolated current and normal current are different filesystem objects in the present resolver view. No link/reparse attribute identified on isolated directory. |
| Namespace | Logical Akina resolves/opens as `C:\Users\WypSteur\AppData\Local\Packages\OpenAI.Codex_2p2nqsd0c76g0\LocalCache\Local\BeamNG_P2\akina`. `samefile` agrees here, including handle final-path checks; future Steam/native-shell view remains Unknown. |
| ACLs | WypSteur FullControl, no deny ACE observed on inspected isolated parent/root/current. CodexSandboxUsers ReadAndExecute and a capability FullControl ACE are also present; neither alone proves effective game access. |
| Non-mutating access | `CreateFileW` with OPEN_EXISTING, directory backup semantics, share 7, requested FILE_ADD_FILE\|FILE_ADD_SUBDIRECTORY succeeds for parent/root/current and TEMP. Handles closed; **no file/subdirectory was created or written**. Current token can obtain those rights; actual BeamNG writes and historical/future game-token access remain unverified. |
| Path syntax | Logical root is 47 characters, resolved root 100; ASCII absolute path, no spaces. No obvious invalid-name/root-length explanation. Descendant path behavior is not certified. |
| Free disk | C: 11,751,313,408 bytes; D: 69,678,010,368 bytes at inspection. Historical availability Unknown; current full-disk theory unsupported. |
| Overrides | BeamNG HKCU key absent in both 32/64 registry views; global INI has version/installPath, no userFolder; startup.ini UserPath blank. |
| Steam options | No LaunchOptions key in either of two inspected app284160 account entries. No unrelated configuration printed. Steam running; BeamNG not running at inspection. |

Thus the path is valid/distinct and creation-access rights are verified **for the current diagnostic token**. A successful write by the intended future BeamNG process cannot honestly be certified under a read-only/no-launch gate. No disposable write test, ACL modification, security-policy inspection/change or permission workaround was performed.

## Proposed — evidence-ranked hypotheses

Rank is investigation priority, not an invented probability.

| Rank / status | Hypothesis | Supporting evidence | Limits / cheapest discriminator |
|---|---|---|---|
| 1 / Observed mechanism | `-windowed` requests a handler with a missing global in attempt 1 | Runtime stack and installed source agree | Explains this Lua failure only; omit the flag in future authorized tests. |
| 2 / Proposed, plausible | Working-directory change contributes to revised pre-log failure | Only first used default; both failing revisions explicitly used install root | No failed file operation captured. Fix CWD explicitly to Bin64 in the reviewed comparison; no install edit. |
| 3 / Proposed, plausible | Launch-context/path-namespace differences affect directory initialization | Original log and present handles use Codex cache backing; later game view absent | Current access succeeds, current Python is not packaged/AppContainer. Compare native user context and explicit disjoint path; do not call the alias universally benign or causal. |
| 4 / Proposed, unresolved | Direct launch bypasses necessary launcher setup, or additional arguments contribute | Official docs say direct arguments bypass launcher checks; normal historical Steam/launcher run works | Direct first run reached Lua, so direct launch is not universally incapable of directory initialization. Native direct comparison needed if isolated test fails. |
| 5 / Unknown, first crash only | Forced DX11 contributes to shader/C++ failure | Original used DX11; historical successful control D3D12 | Temporal adjacency is not causality; do not force a renderer next. |
| 6 / Weak / contradicted locally | Obvious present ACL denial, absent directory, full disk, malformed path, injected Steam option or registry override | Exit code motivates checking them | Inspected evidence does not support these explanations. Missing override is not a fault. |
| 7 / Unsupported | Defender, required Steam integration, corrupt executable or general game failure | No specific evidence proving any | Successful historical same-build control weighs against a general failure. No security changes, repair, verification download or Steam-option edit. |

Quoting changed in revisions, but quotes around argument values are documented syntax; this no-space path does not require them. There is no evidence that quoting caused the failure. `-nosteam` demonstrably disabled integration in attempt 1; that run still passed directory setup. Neither fact proves later integration requirements.

## Proposed — minimum commands and controlled differences

**Reference only; not authorized to execute.** The absolute diagnostic minimum is the executable alone for direct normal-profile startup, or one `-userpath` option for isolation. Run from an ordinary, non-elevated user PowerShell **outside Codex**, with Steam already running, after separate approval. No launcher/profile settings are edited by these command texts; game-authored writes still require approval.

```powershell
Set-Location -LiteralPath 'D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64'
# D0: direct normal-profile reference, only if needed and separately approved
& '.\BeamNG.drive.x64.exe'
# I0: isolated reference, separately approved; never run both automatically
& '.\BeamNG.drive.x64.exe' -userpath 'C:\Users\WypSteur\BeamNG_P20R\probe01'
```

The proposed fresh `probe01` is outside AppData, the normal profile, installation and existing failed roots. It is **not created now**. This is an explicit diagnostic path change to remove the known AppData alias from the new test; it does not prove the old alias caused failure. Preserve the old roots/evidence unchanged. Native-context existence, canonical path, identity, creation-access rights and free-space checks must precede authorization/execution.

For an operational test retaining prior telemetry/upload/listener controls, append **the same** three documented options to either D0 or I0:

```text
-notelemetry -nosubmitcrashreport -nocmdlistener
```

These are retained safeguards, not requirements for directory initialization. No automated test with unreviewed defaults is proposed. Compared with failed retries: explicit **Bin64** CWD; native user context; a new, explicit non-AppData userpath for I0; remove `-nosteam`; no display/renderer/map/vehicle arguments; three suppression options retained. Compared with attempt 1 also remove `-windowed -gfx dx11`. This changes multiple historical confounds to establish a usable baseline; a success cannot uniquely attribute the old failure. A paired D0/I0 comparison uses the same context/CWD/options and differs only by userpath.

Historical operational I0 proposal, **superseded by the post-control proposal below; do not run**, from the Bin64 directory specified above:

```powershell
& '.\BeamNG.drive.x64.exe' -userpath 'C:\Users\WypSteur\BeamNG_P20R\probe01' -notelemetry -nosubmitcrashreport -nocmdlistener
```

## Proposed — decision tree with the fewest useful starts

1. **Request approval for one user-performed normal control first.** Steam Library → BeamNG.drive → Play → standard BeamNG launcher → normal Launch Game/default renderer → main menu → Quit normally. Do not change settings/options, load a map, submit a report or accept repair/security prompts. Allow only normal game-authored logs/caches/bookkeeping for this approved control. Preserve existing logs first (done locally). Record renderer, menu result, exact visible error/code and approximate start/exit time. No automated launch is authorized by approving this user-performed control.
2. **Normal control fails:** stop. Preserve fresh launcher/game evidence; investigate that concrete general startup failure before any isolated/map start. Do not run D0/I0 or repair automatically.
3. **Normal control succeeds:** after native-context preflight and a separate exact approval, try **one I0 isolated bootstrap**, using the three retained safeguards above. Observe menu and effective canonical userpath before any map staging. This skips a redundant D0 if isolation already works. Stop on crash, path mismatch, unplanned protected-setting change or an existing game process. No automatic retry.
4. **I0 fails:** preserve its actual exit, command/CWD/token/environment and fresh/no-fresh-log result. Only if evidence warrants it, propose **one D0 comparison** with identical context/CWD/safeguards and no userpath. If D0 works, focus on isolated-path handling; if D0 fails after Steam succeeds, focus on direct-launch/argument/launcher differences. No causal claim from the error label alone.
5. **I0 succeeds:** first close normally and preserve evidence. Then review the existing source-stage baseline against the proven environment and authorize its launches/staging explicitly; Akina/Akagi remain separate and unchanged. No connector/coexistence level in P2.0R.

Immediate request covers **one human-operated normal control only**. Favorable path to an isolated menu: one normal control plus one separately approved isolated start. D0 is conditional, not a batch of tests. Existing historical normal success can help avoid repetition if the user supplies a sufficiently recent confirmed result, but it is not silently treated as today's control.

## Verified by test — retention and reproducibility

The prior runtime files remain untouched; `reports/p20r/prior_evidence_hashes.local.json` fingerprints them. Historical normal logs were copied stably, hash-matched, to `reports/p20r/evidence/normal-historical/` before any possible control launch. Their original hashes already match the earlier protected baseline. No old log is relabelled as a new test.

Read-only commands used include `whoami /user`, `whoami /groups`, `Get-Acl`, targeted registry/Steam-entry reads and installed-source `rg -n 'setFullScreen' ...\lua\ge`. The reviewer records exact access-check constants. Scoped verification is recorded in `reports/p20r/verification.local.json`: six existing runtime-tool tests, preserved evidence hashes, protected snapshot comparison, executable/source ZIP hashes and historical control-log assertions. No new tests were added for a documentation-only change.

```powershell
python -m unittest discover -s tests -p test_p2_runtime.py -v
python tools/p2_runtime.py snapshot --output reports/p20r/protected_after.local.json
python tools/p2_runtime.py compare-protected reports/p20r/protected_before.local.json reports/p20r/protected_after.local.json --output reports/p20r/protected_diff.local.json
```

These commands do not launch the game. Prior P2 static test results remain historical; this report does not claim a completed runtime baseline.

Final scoped result: **6 existing runtime tests and 8 evidence/integrity checks passed**. All 13 source ZIP hashes match P0, all prior runtime-evidence hashes match, and the protected snapshot is unchanged. Independent Windows-context and final report review found no material unsupported causal claim. No new game start occurred.

## Official references examined

- [BeamNG launch arguments](https://documentation.beamng.com/modding/programming/launch_arguments/): direct invocation, case/quoting, userpath, renderer and suppression options; launcher checks are bypassed. The documented `-windowed` option still fails in the observed installed call path.
- [BeamNG user-folder documentation](https://documentation.beamng.com/support/userfolder/): installation/user-data separation; launcher access and file priority.
- [BeamNG exit codes](https://documentation.beamng.com/support/troubleshooting/common_exit_codes/#0x3000004---failed-to-create-user-directory): code meaning; listed remedies are possibilities, not a diagnosis or permission to apply them.
- [Microsoft Start-Process](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.management/start-process?view=powershell-7.5): environment inheritance and default full-FilePath working directory; actual child measurements remain missing.
- [Microsoft packaged-desktop filesystem behavior](https://learn.microsoft.com/en-us/windows/uwp/porting/desktop-to-uwp-behind-the-scenes): private AppData views can differ by context. This contextual mechanism is not proof of the cause here.
- [Microsoft directory access rights](https://learn.microsoft.com/en-us/windows/win32/fileio/file-access-rights-constants) and [CreateFileW](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew): non-mutating existing-directory access checks.

Accessed 2026-11-06. No administrator escalation, folder deletion, automatic repair, source change or installation change is proposed. **Both approved user controls are now complete; stopped before source-map staging or any further launch.**

## Observed — approved user control completed, 2026-11-06

The user approved one user-performed normal control, then reported **“Game launched and quitted.”** Fresh, stably copied logs corroborate:

- Steam parent and standard launcher with no extra recorded arguments; launcher start **00:17:15 CET**, game log start **00:17:21 CET**.
- Same build `0.40.4.0.296339`, normal default userpath, **D3D12** initialized and `show main menu (true)` logged.
- Normal shutdown at approximately **00:18:34 CET**; launcher records game exit **0**. No level-load event appears. No E-severity line appears; one window-extent warning remains. This is not an Akina/Akagi or physical-contact result.

Evidence: `reports/p20r/evidence/normal-control-20261106/` and `reports/p20r/normal_control_result.local.json`. Stable source/copy hashes were checked. The original isolated-start evidence remains unchanged. The agent did not operate the game or upload any evidence.

**Protected-file comparison is not unchanged.** Logs rotated; the global version INI was rewritten with identical bytes. Content hashes changed for `settings/cloud/gameplay_stat.json`, `settings/game-settings.json` and `settings/settings.json`. Other touched bookkeeping/settings files have identical bytes and changed metadata. The log records Cloud synchronization, video-mode application and a `folderCleanupRequested` setting change. Earlier snapshots contain hashes, not prior file contents, so the exact field differences and cause of every change are Unknown; no claim is made that the user manually edited settings. Registry observation and installation startup.ini remain unchanged. Nothing was restored or deleted.

This current control weighs against a general startup failure. It does not resolve the old user-directory failure or establish direct/isolated launch compatibility. The earlier eight integrity checks describe the **pre-control** investigation; do not apply their unchanged-normal-profile result to this later user run.

## Proposed — next isolated probe, revised operational flags

The successful normal control shows active Steam Cloud synchronization and automatic settings writes. To keep Cloud participation out of the isolated probe, **retain `-nosteam`**, superseding the earlier I0 operational suggestion to omit it. This is an isolation choice, not evidence that Steam causes the directory failure. The source attempt already reached Lua with `-nosteam`; a future failure does not prove a Steam requirement.

Propose **one user-performed** start from ordinary, non-elevated Windows PowerShell outside Codex, with explicit Bin64 CWD and a fresh non-AppData root. No maps/mods are staged. The new root is not created by this investigation. The exact proposed game arguments are:

```text
-userpath C:\Users\WypSteur\BeamNG_P20R\probe01 -nosteam -notelemetry -nosubmitcrashreport -nocmdlistener
```

Concrete proposed launch block, **requires separate approval before running**:

```powershell
$ErrorActionPreference = 'Stop'
$probeRoot = 'C:\Users\WypSteur\BeamNG_P20R\probe01'
$probeBin = 'D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64'
if ($env:USERPROFILE -ne 'C:\Users\WypSteur') { throw 'Unexpected user profile; stop' }
if ([Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Elevated shell; stop' }
if (Get-Process -Name 'BeamNG*' -ErrorAction SilentlyContinue) { throw 'Existing BeamNG process; stop' }
if (Test-Path -LiteralPath $probeRoot) { throw 'Probe root already exists; stop without reusing it' }
New-Item -ItemType Directory -Path $probeRoot -Force | Out-Null
$probePython = 'C:\Users\WypSteur\AppData\Local\Programs\Python\Python313\python.exe'
$probeFinalRoot = & $probePython -c 'import pathlib,sys; print(pathlib.Path(sys.argv[1]).resolve(strict=True))' $probeRoot
if ($LASTEXITCODE -ne 0 -or $probeFinalRoot.Trim() -ne $probeRoot) { throw 'Unexpected filesystem backing path; stop' }
Get-Acl -LiteralPath $probeRoot | Format-List | Out-File (Join-Path $probeRoot 'preflight-acl.txt')
whoami /all | Out-File (Join-Path $probeRoot 'preflight-identity.txt')
[ordered]@{
    UserProfile=$env:USERPROFILE; LocalAppData=$env:LOCALAPPDATA
    AppData=$env:APPDATA; Temp=$env:TEMP; Tmp=$env:TMP; Path=$env:PATH
    ResolvedProviderPath=(Resolve-Path -LiteralPath $probeRoot).Path; FinalRoot=$probeFinalRoot.Trim()
    WorkingDirectory=$probeBin; CFreeBytes=(Get-PSDrive C).Free; DFreeBytes=(Get-PSDrive D).Free
} | ConvertTo-Json | Set-Content (Join-Path $probeRoot 'preflight-context.json')
$probeArgs = @('-userpath',$probeRoot,'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener')
$probeExe = Join-Path $probeBin 'BeamNG.drive.x64.exe'
if ((Get-FileHash -LiteralPath $probeExe -Algorithm SHA256).Hash -ne 'fff6bde231d4d676c3e7d94ef0341e66c91d608b8a83104562fefb44ad12e19f') { throw 'Executable changed; stop' }
[ordered]@{Executable=$probeExe; Args=$probeArgs; StartUtc=(Get-Date).ToUniversalTime().ToString('o')} |
    ConvertTo-Json | Set-Content (Join-Path $probeRoot 'launch.json')
$probeProcess = Start-Process -FilePath $probeExe -WorkingDirectory $probeBin -ArgumentList $probeArgs -WindowStyle Normal -PassThru
$probeProcess.WaitForExit()
[ordered]@{Pid=$probeProcess.Id; ExitCode=$probeProcess.ExitCode; EndUtc=(Get-Date).ToUniversalTime().ToString('o')} |
    ConvertTo-Json | Set-Content (Join-Path $probeRoot 'exit.json')
```

Before the launch block, confirm this is the ordinary user shell, the executable/path and free space are valid, and the native-resolved root/parent is disjoint from the normal profile, installation and old failed roots. Abort on any mismatch or inability to write the new preflight files. This explicit new-folder write is part of the proposed next approval, not the completed read-only investigation. Do not edit any existing normal-profile file to make the test proceed.

After approval, observe menu or exact error and quit normally; accept no repair/security prompt. Stop after that one start. The agent then checks the actual logged effective userpath, exit and protected-file differences before staging anything. This comparison changes launch context, CWD, path and display flags relative to the failed history; it establishes whether the reviewed configuration works, without claiming a single cause from success. Further direct-normal/Steam-integration tests remain conditional and separately authorized. No permission, registry, security, Steam-option or installation changes are included.

## Observed / Verified by test — isolated probe succeeded

The user approved the one user-performed probe with **“do it”**, ran it outside Codex, then reported **“game quitted normaly.”** Its saved launch record is `2026-11-05T23:24:45.2528015Z` (**2026-11-06 00:24:45 CET**); exit record is `23:25:29.1227792Z` (**00:25:29 CET**), PID **44412**, exit **0**. These bracket the run, not a performance benchmark.

The log independently records:

- Effective VFS userpath **`C:\Users\WypSteur\BeamNG_P20R\probe01\current\`**, selected by `-userpath`; native preflight final-path resolution agrees with the approved root.
- **D3D12** initialized, `show main menu (true)`, then normal shutdown.
- Steam not in use, Cloud sync **inactive**, telemetry disabled by `-notelemetry`, command listener disabled.
- No E-severity line, source ZIP or level-load event. A lack of log errors is not a stage/physics acceptance result.

The executable hash and saved arguments match the approved proposal. The observed working directory record is Bin64. Stable log/preflight copies and manifests are under `reports/p20r/evidence/isolated-probe01/`; machine-readable result and **16 passing evidence/integrity checks** are in `reports/p20r/isolated_probe_result.local.json`. Independent read-only QA corroborated the result. No agent-controlled start occurred.

Compared with the snapshot immediately before this probe, the protected file set and **all content hashes are unchanged**. Only the global BeamNG version INI modification timestamp changed, as expressly permitted. Refreshed discovery found no game process or registry override. All **13 source ZIP hashes** still match P0 and all prior failed-runtime evidence hashes are retained. Nothing was repaired, restored, deleted or written into the installation.

**Engineering conclusion:** direct launch and `-userpath` work in this tested configuration. `-nosteam` does not prevent its menu bootstrap. The known `-windowed` branch was not requested. The unique cause of the earlier `0x03000004` remains Unknown because native context, CWD and path were changed together; no additional causal-reproduction start is needed merely to proceed with the proven workflow. Successful in-process operation under the earlier Codex/AppData context remains unverified.

**Phase stop:** P2.0R has established a usable isolated runtime foundation. The one-start authorization is consumed. No source map was staged and no Akina/Akagi rendering, contact, collision or performance test was performed. The next meaningful experiment is an explicitly reviewed/authorized original Akina baseline using the proven native procedure, followed by a separate Akagi environment. No connector, coexistence level or GIS change is included. Do not rerun the fresh-root script: it intentionally refuses the now-existing probe folder.
