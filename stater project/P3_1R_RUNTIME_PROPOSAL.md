# P3.1R — Positive-LOD connector test

**Prepared, not authorized.** No new profile, runtime staging or start has occurred. This scope preserves the failed P3.1 package, logs, profile and consumed approvals. It tests the bounded identity-only LOD repair, not another stage import or road redesign.

## Pinned inputs

| Input | Value |
|---|---|
| Package | `build/p31_lod_fix/release01/not_so_japan_toge.zip` |
| Package SHA-256 | `77fd6c91836803652e8bdb70140bb14896c12e0c1f79af3785c39beeac1d5de3` |
| Bytes | 578,086,629 |
| Read-only helper | `tools/nsjtP31rConnector.lua` |
| Helper SHA-256 | `dccd7c5ab705f09f8236b489ba1d71926e7a594820c81f5526cb6cec08042958` |
| New protected reference | 98 files, SHA-256 `fd4f617896d7cb2e5b5ff30d7e8cb3d2159594ca5c8a72792af6c28d8618df9a` |
| Executable | `D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe` |
| Version | `0.40.5.0.302427` |
| Executable SHA-256 | `43f546374d820e7249d0307cb44767f1253922c3334b4c03f59585ca93a53aea` |
| Fresh profile | `C:\Users\WypSteur\BeamNG_P31R\connector01` |
| Effective userpath | `C:\Users\WypSteur\BeamNG_P31R\connector01\current` |

Preparation: `reports/p31r_preparation01/`; plan: `reports/p31r_runtime01/plan.local.json`. Both approvals are false and budgets zero. Thirteen archives and 24,367 retained files were checked. Compared with the previous protected reference, the sole difference is the permitted global version-INI timestamp; all 98 file contents remain identical. Historical drift evidence is retained without restoration or attribution.

Only two generated mesh-node identities differ from the failed package. All 2,028 other member payloads and original registry entries remain unchanged. Independent package QA: `reports/p31_visibility_qa01/independent_repair_qa.local.json`. Sixty backend tests, five LOD regressions and five successor guard tests pass. The initial successor test failure caused by an exact QA-verdict-string mismatch is retained in `reports/p31r_tests_20261119.txt`; the corrected five-test result is `reports/p31r_tests_20261119_final.txt`. No game attempt was involved.

The versioned successors `p31r_runtime.py`, `p31r_native.ps1` and `nsjtP31rConnector.lua` retain the proven launch and isolation guards. The collector now rejects `Shape with invalid detail levels` even when both protocol markers exist. Read-only native method and hidden-field observations supplement the earlier ambiguous field readback. No forceDetail, visibility setter or Material Editor is used. Successful registration still does not prove rendering or physical contact.

**Independent successor review: Passed.** Report: `reports/p31r_independent_qa01/independent_qa.local.json`, SHA-256 `0378d45a42a9a45f6a4bc636b526e3b5c378d1dabc4ca1018cea6ea1d2375043`. It independently reran all five successor tests, parsed PowerShell with zero errors and ran the Python read-only Bootstrap preflight once: Passed, authorization false, budget zero, no staging or launch. The coordinator subsequently checked the report hash and confirmed the fresh profile and both session folders remain absent.

## Exact launch context

Both starts are human-operated in native non-elevated PowerShell outside Codex. CWD is the verified executable's Bin64 directory; default renderer is retained, D3D12 expected. Arguments:

```text
-userpath C:\Users\WypSteur\BeamNG_P31R\connector01 -nosteam -notelemetry -nosubmitcrashreport -nocmdlistener
```

## Conditional start A — empty bootstrap

Only after explicit approval is recorded, the user executes:

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p31r_native.ps1' -Phase Bootstrap -Approved
```

Reach the menu, load no map and quit normally. Keep PowerShell open until collection completes, then report closed. Stop here for coordinator review of exit0, exact build/D3D12/userpath, inactive Cloud, empty mods and protected/source/retained integrity. No phase transition is automatic.

## Conditional start B — corrected connector

Only after recorded successful bootstrap review, the user executes:

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p31r_native.ps1' -Phase Crossing -Approved
```

The wrapper copies only the pinned corrected ZIP and helper without overwrite and verifies hashes before/after. Neither original stage ZIP is staged.

1. Select the existing Not so Japan Toge level and **Shibukawa Municipal Tokutomiroka Memorial Literary Hall Parking Lot**, the original Akina Parking spawn. Do not use the default Yaseone Pass Bus Stop. Select the stock Cherrier Ardente S 410Q Frisson (DCT) through the ordinary vehicle selector.
2. At rest, run once in **GE Lua**:

```lua
extensions.load("nsjtP31rConnector"); extensions.nsjtP31rConnector.start()
```

3. Continue only after `P31R_START_PASSED` **and an actually visible roadway** at the approach. Stop if the generated road/supports remain absent, if native detail/import errors appear, or if contact fails. A marker is not visual acceptance.
4. If appearance and contact are satisfactory, drive slowly from original Akina across the generated 4.87 km connector into original Akagi. Check both joints, ordinary support, steering and braking. No F7, teleport, vehicle placement, mission change or reload. Capture useful local screenshots with Ctrl+P. Optional bounded observations at rest are `extensions.nsjtP31rConnector.capture("junctionA")`, `capture("mid")`, `capture("junctionB")`.
5. After driving, ordinary map views and F8 camera-only observation may inspect shell exclusion. No vehicle relocation. Optional `capture("map")` is not mandatory.
6. Finish once:

```lua
extensions.nsjtP31rConnector.finish()
```

Quit normally at **P31R_CAPTURE_COMPLETE**. Keep PowerShell open until collection finishes, then report what was actually driven and observed. If the road is invisible or another failure occurs, stop and quit; do not attempt the crossing merely to obtain a final marker. Incomplete failure evidence remains recorded.

## Scope and stopping rules

At most two conditional starts, with explicit review between them. Each is consumed before staging/start. No retry. No completed/normal-profile, installation, source, Steam, security, graphics-API or editor changes. No new stage or connector geometry changes. Allow ordinary isolated game data, read-only helper, local screenshots/logs/process-memory sampling and only the identical-byte global version-INI timestamp rewrite. Preserve the current failed profile rather than clearing its cache.

Acceptance requires valid native details, visible roadway/supports, one mission without original ZIPs, actual continuous traversal with contact at both seams, reviewed logs and integrity. Exact friction and numerical physical equivalence remain Unknown. Shutdown D3D12 allocator records are retained separately, not automatically attributed to a leak. The positive-LOD correction remains a hypothesis until native evidence verifies it.

**Renewed explicit approval is required by the user's P3.0 section 16 before profile creation, staging or launching.** The previous two starts are consumed. No new launch command should be run until approval and the corresponding gate are recorded.
