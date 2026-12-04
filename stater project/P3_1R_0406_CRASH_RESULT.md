# P3.1R 0.40.6 — Loading crash and capacity blocker

**Failed native loading; no continuous crossing occurred.** Frozen session: `reports/p31r0406_runtime01/session_crossing01/`. The executable exited `-1073740791` (`0xC0000409`) at 14:32:23 UTC / 15:32:23 Europe/Paris, 19 November 2026. No game process remains. Both approved starts are consumed; no retry is authorized.

## Observed

- Native launch context records C free space **148,135,936 bytes** (about 141 MiB) after package staging, before game start. After the crash, observations were about 22–23 MB free.
- The log contains **46 cache-write error lines**, paired `Unable to write final data` and `Unable to write cached COLLADA shape` messages across 23 canonical source meshes. The first is around engine time 322.766 seconds.
- Both generated connector imports began earlier. No invalid-detail error is recorded, but the scene never reaches `Level loaded` and there is no P31R Lua observation. Absence of that error in an interrupted load does not prove the LOD fix.
- The staged package still matches SHA-256 `77fd6c91836803652e8bdb70140bb14896c12e0c1f79af3785c39beeac1d5de3`.
- Final collection preserves the failure and reports no collection errors. Source13, retained24,381 and protected bytes pass integrity checks. No crash dump was found in the isolated `temp/crashReports` directory.

**Strong hypothesis:** near-exhausted system-drive capacity caused cache-write failures and may have precipitated the crash. The exact crash mechanism is unproven. A Windows Application Error1000 event at the same timestamp names BeamNG0.40.6 with exception `0xC0000005`; its reported PID differs from the wrapper PID, so its process-chain relationship is not established. Preserve both observations; do not collapse them into a single proven cause or blame the version/connector without further evidence.

Derived evidence: `reports/p31r0406_crash_review01/review.local.json`, `windows_events.local.json`, and `storage_inventory.local.json`. Original session records remain unchanged.

## Engineering correction

The launch guard recorded capacity but did not enforce a reserve. That omission allowed a start with only141MiB remaining. `tools/p31_storage_gate.py` now provides a read-only gate for a **successor** scope; consumed wrappers remain frozen.

Its declared policy reserves2GiB on C, plus1GiB cache budget and256MiB evidence budget on the profile drive, plus the package size when staging is still required. These are engineering reserves, not official BeamNG requirements or a guarantee against exhaustion. Even a profile on D is rejected while C lacks its system reserve.

Three tests pass, including the actual failed session's capacity observations. Command: `python -m unittest discover -s tests -p test_p31_storage_gate.py -v`. Log: `reports/p31_storage_gate_tests_20261119.txt`. A future native wrapper must call the gate before staging and recheck after staging; this document does not claim that integration or another launch is authorized.

## Storage recovery plan — no deletion yet

Read-only inventory finds13 project test roots `C:\Users\WypSteur\BeamNG_P*`, totaling **7,607,804,966 bytes**, about7.09GiB. D has about67.1GiB free. They include logs, settings, staged source/generated ZIP copies and generated caches; they are not all disposable duplicates.

Proposed archive root: `D:\NotSoJapanToge_Archives`. Sources under the Desktop map-archive directory, the normal AppData profile, project source/registry and the game installation are excluded.

Before any C copy is removed:

1. Freeze the exact per-file scope, reject reparse points and record each old path, size and SHA-256.
2. Copy to a private versioned D archive without overwrite; verify every destination against its source, and recheck source stability.
3. Preserve logs, settings, helper scripts, unique caches/packages and all restoration paths. Identify genuinely equivalent payloads explicitly.
4. Prepare a reviewed archive-resolution manifest for future retention checks. Do not edit old manifests to conceal missing paths.
5. Obtain a separate concrete removal scope, then verify absolute targets and byte equivalence again before freeing C.

No archive copy, move or deletion has been performed by this investigation. Existing completed and failed profiles remain in place. Future test profiles should be on a reviewed D location outside the installation, after C has adequate free space. New staging/start authorization is required; the route and shell-exclusion results remain Unknown.
