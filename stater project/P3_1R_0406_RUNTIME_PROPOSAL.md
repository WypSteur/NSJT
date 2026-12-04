# P3.1R — 0.40.6 version amendment

**Prepared, not authorized.** No new profile, runtime staging or start has occurred. This scope preserves the failed P3.1 package, logs, profile and consumed approvals. It tests the bounded identity-only LOD repair, not another stage import or road redesign.

## Pinned inputs

| Input | Value |
|---|---|
| Package | `build/p31_lod_fix/release01/not_so_japan_toge.zip` |
| Package SHA-256 | `77fd6c91836803652e8bdb70140bb14896c12e0c1f79af3785c39beeac1d5de3` |
| Bytes | 578,086,629 |
| Read-only helper | `tools/nsjtP31r406Connector.lua` |
| Helper SHA-256 | `dccd7c5ab705f09f8236b489ba1d71926e7a594820c81f5526cb6cec08042958` |
| New protected reference | 98 files, SHA-256 `c866d31b6ceb862a4c8996242c04b84a784af998a67eecd1be495d87745e1292` |
| Executable | `D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe` |
| Version | `0.40.6.0.312033` |
| Executable SHA-256 | `e3d05c05332676aa0b90c869b61002e9ab0aaee020a93611715ae7871a4c929a` |
| Fresh profile | `C:\Users\WypSteur\BeamNG_P31R\connector0406_01` |
| Effective userpath | `C:\Users\WypSteur\BeamNG_P31R\connector0406_01\current` |

Preparation: `reports/p31r0406_preparation01/`; plan: `reports/p31r0406_runtime01/plan.local.json`. Both approvals are false and budgets zero. Thirteen archives and 24,381 retained files were checked. The current protected set still contains 98 files, with no added or missing paths. Since the preceding reference, 20 entries differ: 15 content changes and five timestamp-only changes. These include normal-profile logs/settings and the global INI. Their cause is not attributed; nothing is restored or overwritten. The newly reviewed c866d31b reference above is the comparison baseline for future tests, and all historical snapshots and drift records remain retained.

Only two generated mesh-node identities differ from the failed package. All 2,028 other member payloads and original registry entries remain unchanged. Independent package QA: `reports/p31_visibility_qa01/independent_repair_qa.local.json`. Sixty backend tests, five LOD regressions and five successor guard tests pass. The initial successor test failure caused by an exact QA-verdict-string mismatch is retained in `reports/p31r_tests_20261119.txt`; the corrected five-test result is `reports/p31r_tests_20261119_final.txt`. No game attempt was involved.

The versioned 0.40.6 successors `p31r0406_runtime.py`, `p31r0406_native.ps1` and `nsjtP31r406Connector.lua` retain the proven launch and isolation guards. The collector now rejects `Shape with invalid detail levels` even when both protocol markers exist. Read-only native method and hidden-field observations supplement the earlier ambiguous field readback. No forceDetail, visibility setter or Material Editor is used. Successful registration still does not prove rendering or physical contact.

**Version amendment review:** the 0.40.5 scope was approved but blocked by read-only preflight before profile creation or a start. The installed executable is now 0.40.6.0.312033, 45,915,256 bytes. Exactly one of the 39 tracked installed records changes; the other 38 code/resource records retain their hashes. The old plan/approval and failed preflight remain frozen in `reports/p31r_runtime01/`.

The separate `p31r0406_version.py` pins this version/hash, migrates only that executable record including its byte count, and requires native build312033 in Bootstrap evidence. The new native wrapper imports this validator. Its fresh approval schema requires version and executable hash, so the old 0.40.5 approval cannot authorize it. Seven tests pass in `reports/p31r0406_tests_20261119_final.txt`; PowerShell parses without errors. Prior independent package and inherited-guard reviews remain available, but no new independent agent review of the version amendment is claimed. The unapproved metadata draft and its initial byte-count/test-pin records are retained under the new preparation/runtime directories; `draft_metadata_correction.local.json` explains their finalization before approval.

## Exact launch context

**Final read-only preflight: Passed**, Bootstrap, authorization false, budget zero, no staging or launch. Exact output: `reports/p31r0406_runtime01/final_readonly_preflight.local.json`. This run uses the finalized executable byte-count metadata and seven-test toolchain. The earlier unapproved draft is retained; it is not a native attempt.

Both starts are human-operated in native non-elevated PowerShell outside Codex. CWD is the verified executable's Bin64 directory; default renderer is retained, D3D12 expected. Arguments:

```text
-userpath C:\Users\WypSteur\BeamNG_P31R\connector0406_01 -nosteam -notelemetry -nosubmitcrashreport -nocmdlistener
```

## Conditional start A — empty bootstrap

Only after explicit approval is recorded, the user executes:

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p31r0406_native.ps1' -Phase Bootstrap -Approved
```

Reach the menu, load no map and quit normally. Keep PowerShell open until collection completes, then report closed. Stop here for coordinator review of exit0, exact build/D3D12/userpath, inactive Cloud, empty mods and protected/source/retained integrity. No phase transition is automatic.

## Conditional start B — corrected connector

Only after recorded successful bootstrap review, the user executes:

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p31r0406_native.ps1' -Phase Crossing -Approved
```

The wrapper copies only the pinned corrected ZIP and helper without overwrite and verifies hashes before/after. Neither original stage ZIP is staged.

1. Select the existing Not so Japan Toge level and **Shibukawa Municipal Tokutomiroka Memorial Literary Hall Parking Lot**, the original Akina Parking spawn. Do not use the default Yaseone Pass Bus Stop. Select the stock Cherrier Ardente S 410Q Frisson (DCT) through the ordinary vehicle selector.
2. At rest, run once in **GE Lua**:

```lua
extensions.load("nsjtP31r406Connector"); extensions.nsjtP31r406Connector.start()
```

3. Continue only after `P31R_START_PASSED` **and an actually visible roadway** at the approach. Stop if the generated road/supports remain absent, if native detail/import errors appear, or if contact fails. A marker is not visual acceptance.
4. If appearance and contact are satisfactory, drive slowly from original Akina across the generated 4.87 km connector into original Akagi. Check both joints, ordinary support, steering and braking. No F7, teleport, vehicle placement, mission change or reload. Capture useful local screenshots with Ctrl+P. Optional bounded observations at rest are `extensions.nsjtP31r406Connector.capture("junctionA")`, `capture("mid")`, `capture("junctionB")`.
5. After driving, ordinary map views and F8 camera-only observation may inspect shell exclusion. No vehicle relocation. Optional `capture("map")` is not mandatory.
6. Finish once:

```lua
extensions.nsjtP31r406Connector.finish()
```

Quit normally at **P31R_CAPTURE_COMPLETE**. Keep PowerShell open until collection finishes, then report what was actually driven and observed. If the road is invisible or another failure occurs, stop and quit; do not attempt the crossing merely to obtain a final marker. Incomplete failure evidence remains recorded.

## Scope and stopping rules

At most two conditional starts, with explicit review between them. Each is consumed before staging/start. No retry. No completed/normal-profile, installation, source, Steam, security, graphics-API or editor changes. No new stage or connector geometry changes. Allow ordinary isolated game data, read-only helper, local screenshots/logs/process-memory sampling and only the identical-byte global version-INI timestamp rewrite. Preserve the current failed profile rather than clearing its cache.

Acceptance requires valid native details, visible roadway/supports, one mission without original ZIPs, actual continuous traversal with contact at both seams, reviewed logs and integrity. Exact friction and numerical physical equivalence remain Unknown. Shutdown D3D12 allocator records are retained separately, not automatically attributed to a leak. The positive-LOD correction remains a hypothesis until native evidence verifies it.

**Renewed explicit approval is required by the user's P3.0 section 16 before profile creation, staging or launching.** The previous two starts are consumed. No new launch command should be run until approval and the corresponding gate are recorded.
