# P3.1S — Archive-aware connector test with D: user data

Prepared successor scope; no runtime authorization, staging or game launch is implied. The previous 0.40.6 session and its crash evidence remain frozen. Its near-full C: drive produced native cache-write errors; the exact crash mechanism remains unproven. The later retention preflight failure was caused by the 21 deliberately archived historical ZIP copies, not a newly observed game crash.

## Bounded changes

`tools/p31s_retention.py` verifies historical path/hash records against the pinned cleanup plan, execution, independent QA, post-verification and cleanup scripts. Only an absent original with an exact authorized mapping may resolve through its SHA-256/size-verified D: archive and retained counterpart. A changed existing file, unexplained missing file, alias, duplicate or changed evidence fails. Historical manifests are never trimmed or rewritten.

`tools/p31s_runtime.py` and `tools/p31s_native.ps1` create a separate, guarded procedure. A consumed session is rejected before expensive hashing. All game user data and session evidence use D:. Capacity is checked during preparation/preflight, immediately before staging and immediately before launch. Declared reserves are 2 GiB on C: plus 1 GiB cache and 256 MiB evidence on D:, plus 578,086,629 bytes before package staging. These are engineering headroom, not an official BeamNG minimum or a guarantee against exhaustion. No graphics settings, environment variables or installation files change.

## Exact pinned inputs and paths

| Input | Value |
|---|---|
| Game | BeamNG.drive `0.40.6.0.312033` |
| Executable | `D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe` |
| Executable SHA-256 | `e3d05c05332676aa0b90c869b61002e9ab0aaee020a93611715ae7871a4c929a` |
| Working directory | `D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64` |
| Fresh isolated root | `D:\NotSoJapanToge_Runtime\connector01` |
| Expected effective userpath | `D:\NotSoJapanToge_Runtime\connector01\current` |
| Plan/session evidence | `D:\NotSoJapanToge_RuntimeEvidence\p31s_runtime01` |
| Preparation evidence | `D:\NotSoJapanToge_RuntimeEvidence\p31s_preparation01` |
| Existing package | `build/p31_lod_fix/release01/not_so_japan_toge.zip` |
| Package SHA-256 | `77fd6c91836803652e8bdb70140bb14896c12e0c1f79af3785c39beeac1d5de3` |
| Package size | 578,086,629 bytes |
| Read-only helper | `tools/nsjtP31r406Connector.lua` |
| Helper SHA-256 | `dccd7c5ab705f09f8236b489ba1d71926e7a594820c81f5526cb6cec08042958` |

The package is reused byte-for-byte; no canonical asset reconversion or world rebuild. It contains the earlier bounded generated-node LOD identity repair and approved background-shell exclusions. Native connector rendering/contact and actual shell disappearance remain Unknown. The production architecture stays one self-contained `not_so_japan_toge` level, with original ZIPs excluded from active mods.

New read-only installed discovery must confirm the exact version/hash before the plan is prepared. A different executable blocks this scope. A newly observed protected snapshot becomes the future comparison baseline; historical profile drift stays retained without attribution or restoration. Independent QA and static/preflight results are recorded separately in `reports/p31s_qa01` and the D: preparation directory.

## Completed preparation — 20 November 2026

Verified by static tests: 32 successor tests, including actual archive payloads, plus three storage-gate regressions passed. PowerShell syntax passed. Independent package review verified all 2,030 package members; separate successor QA and 26 prepared-plan checks passed. The final wrapper `-Phase Bootstrap -ValidateOnly` passed without creating a profile, staging or launching. Its output is `D:\NotSoJapanToge_RuntimeEvidence\p31s_runtime01\readonly_preflight.txt`. Both authorizations remain false and both launch budgets zero.

All 25,511 retained records were verified: 25,490 files at their original paths plus 21 explicitly archived ZIP paths. Thirteen original source archives, 39 installed-code records and the unchanged package/helper were checked. Preparation observed C: free 4,134,785,024 bytes and D: free 69,123,637,248 bytes; these time-specific observations passed the declared reserves and will be rechecked before staging/start.

The current protected reference has **46 files**, SHA-256 `84e0b2627007a3ca816485d5c17023fde6b9d04d4fcbcbc5ef9677954b57a511`. Compared with the previous 98-file crash closure, 52 root-level gt86/vbench/vspawn JSON paths are absent, with no additions or changes among the remaining files. The normal-profile path and registry observation are unchanged; no settings-file absence was observed in this difference list. The cause of those historical absences is Unknown. Nothing was restored or overwritten; both references are retained. Future integrity assertions compare against this new, explicitly reviewed state.

Unapproved prepared plan SHA-256: `c755691a99a469b5755ba3dd127b03d4c1264b0dfecf5d161aca6be2012b1398`. Independent code QA: `reports/p31s_qa01/independent_qa.local.json`; prepared-plan review: `reports/p31s_qa01/prepared_plan_review.local.json`; test results: `reports/p31s_verification01/static_tests.local.json`. Native import, rendering/contact, full traversal and shell disappearance remain Unknown.

## Two conditional human-operated starts

Both starts use ordinary non-elevated native PowerShell outside Codex and default renderer selection (D3D12 must be observed). Arguments are exactly:

```text
-userpath D:\NotSoJapanToge_Runtime\connector01 -nosteam -notelemetry -nosubmitcrashreport -nocmdlistener
```

**A — Bootstrap.** After renewed explicit approval is recorded, create only the fresh root and start once. Reach the empty main menu, load no map, quit normally, and leave PowerShell open for collection. Stop for coordinator review of exit 0, version, exact effective userpath, D3D12, inactive Steam Cloud, empty mods, capacity and source/protected/retention integrity. No automatic phase transition.

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p31s_native.ps1' -Phase Bootstrap -Approved
```

**B — Crossing.** Only after reviewed Bootstrap acceptance, stage the single pinned generated ZIP and unchanged read-only helper without overwrite, verify hashes, recheck capacity and start once. No original stage ZIP is staged. The command remains blocked until that review is recorded.

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p31s_native.ps1' -Phase Crossing -Approved
```

1. Select **Not so Japan Toge** and **Shibukawa Municipal Tokutomiroka Memorial Literary Hall Parking Lot (Akina Parking)**. Use the stock **Cherrier Ardente S 410Q Frisson (DCT)** through the ordinary vehicle selector. Do not use the default Yaseone Pass Bus Stop.
2. Once loaded and stationary, run in **GE Lua**:

```lua
extensions.load("nsjtP31r406Connector"); extensions.nsjtP31r406Connector.start()
```

3. Continue only with `P31R_START_PASSED` **and a visibly present road** at the approach. The marker alone proves neither rendering nor contact. Stop and quit if there is an invisible road, falling, native import/detail error, `P31R_STOP`, crash or unexplained failure; no retry and no forced completion marker.
4. Drive cautiously from original Akina onto the generated 4.87 km connector and onto original Akagi, checking both seams, stationary support, slow rolling, steering and braking. No teleport, F7, safeTeleport, mission change or reload. Ctrl+P captures remain local. Optional read-only captures at rest: `extensions.nsjtP31r406Connector.capture("junctionA")`, `capture("mid")`, `capture("junctionB")`.
5. Ordinary map view and F8 camera-only inspection may check the excluded background shells; no vehicle relocation, editor or graphics setting change. Missing optional photos remain Unknown.
6. When finished, run:

```lua
extensions.nsjtP31r406Connector.finish()
```

Quit normally at **`P31R_CAPTURE_COMPLETE`**, then keep PowerShell open until collection finishes. Report what was actually driven and observed. A failure is sufficient reason to stop without completing the protocol.

## Authorization and evidence boundary

At most two conditional starts. Each attempt is consumed before any profile creation/staging/start, with mandatory human/coordinator evidence review between starts. No retry or rearming of old scopes. Allow ordinary isolated game data, read-only Lua, local screenshots/logs, optional whole-process memory samples and only identical-byte global version-INI timestamp bookkeeping.

No completed/normal-profile, source archive, accepted build, installation, Steam, registry, security, renderer, geometry/material/LOD or editor mutation. No third stage, road redesign or production transition system. Optional measurement failures cannot erase native exit evidence. Cache-write errors now explicitly fail collection. Exact friction, native road equivalence and FPS/VRAM remain Unknown unless independently measured.

The user's P3.0 section 16 explicitly requires renewed approval before runtime staging/launch. This proposal is the concrete scope for that approval; the previous `go` authorized its preparation, not reuse of consumed attempts. Do not execute the launch commands until the new approval has been recorded.
