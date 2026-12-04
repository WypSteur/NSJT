# P2.2S — Exact material diagnostic runtime proposal

2026-11-08. **Prepared, NOT authorized. No new profile created, assets staged or BeamNG started.** Both recorded authorizations are false. This document requests only the two conditional human-operated starts below, with evidence review between them.

## Fixed scope

- Fresh root: `C:\Users\WypSteur\BeamNG_P22S\binding01`; expected effective userpath `binding01\current`. Do not reuse a completed profile.
- Executable: `D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe`, 0.40.5.0.302427; SHA-256 `43f546374d820e7249d0307cb44767f1253922c3334b4c03f59585ca93a53aea`.
- Working directory: `D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64`.
- Arguments: `-userpath C:\Users\WypSteur\BeamNG_P22S\binding01 -nosteam -notelemetry -nosubmitcrashreport -nocmdlistener`. Default D3D12 selection; no extra renderer/window/level arguments.
- Sole staged ZIP, after bootstrap review: `build/p22s_binding/release01/diagnostic/japan_p22_canonical.zip`, SHA-256 **`37bd17484161fbe9bb2982a57ecd345ab5584ad1123747fdbf6c26334c66f53d`**. Internal level remains `japan_p22_canonical` to retain proven canonical paths. Its title is **NSJT P2.2S RED Akina BLUE Akagi diagnostic**.
- Evidence: `reports/p22s_runtime01/plan.local.json`, then unique `session_bootstrap01` and `session_binding01`. Fresh preparation pins13 source archives,1758 retained historical files,21 installed fingerprints,104 tool/config/test/build/baseline files and35 protected configuration files. Exact sets and hashes are checked; this is not a whole-system protection claim.

`tools/p22s_runtime.py` prepares/validates/collects only; it cannot start or stage the game. The separate `tools/p22s_native.ps1` is for ordinary **non-elevated Windows PowerShell outside Codex**, only after renewed approval is recorded. Its single Start-Process call uses the approved visible game window. Preflight refuses changed paths/hashes/arguments, unexpected mods/overrides, reused sessions, completed roots, unreviewed bootstrap, running BeamNG or elevation. Attempt budget is consumed before staging/start; failure cannot be retried or advance automatically.

## Gate1 — empty bootstrap

After explicit approval, coordinator records only the Bootstrap authorization. Human command from the repository:

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p22s_native.ps1' -Phase Bootstrap -Approved
```

The wrapper creates only the fresh root/session, records identity/environment/disk space, snapshots protected state and starts once. Reach the main menu and quit normally; no map. It preserves logs and performs source/history/toolchain/protected checks after exit. **Stop for coordinator review**: exit0, correct0.40.5/D3D12, effective `binding01/current`, inactive Steam/cloud/listener, no map, empty mods, no protected/content change. No second start on failure.

## Gate2 — conditional binding diagnostic

Only after the coordinator verifies Gate1 and records that review/Binding authorization, run:

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p22s_native.ps1' -Phase Binding -Approved
```

The wrapper first preserves the successful bootstrap log/mod database, then copies the sole pinned generated ZIP to `current/mods/japan_p22_canonical.zip` **without overwrite** and compares source/staged hashes. No original stage ZIP is copied. Open the titled diagnostic in Freeroam.

F8 close view: original-flag row y0 and labelled visible row y8; source control x−12, Akina x−4, Akagi x4, all object origins z2. Their source rotations remain unchanged. Inspect the body panels: reference source control keeps original appearance, Akina derivative should be red, Akagi derivative blue. Frame groups together when possible, and get close views of each tinted derivative. Ctrl+P at stable views after holding≥5s. Capture intermediate, distant, return intermediate and close where practical; keep FOV/window/settings unchanged. Camera telemetry is limited to1Hz/300samples and does not position the camera. Missing telemetry remains Unknown.

**No F11, Material Editor, preview/highlight/isolation, edits, saves, remapping, console material changes or alternative graphics API.** Do not use instanceColor. Stop and quit on missing models, NoMesh, incorrect rendering or unexplained failure; no retry/reload. Quit normally after captures and report which group had which color and any stippling. The wrapper collects log copies, screenshot hashes/copies, discovery, native exit record, package set, source/history/toolchain and protected snapshots. No automatic pass is inferred.

## Acceptance and permitted side effects

Permit only fresh isolated game-generated data/caches/settings/logs, generated read-only diagnostics, local captures/evidence and identical-byte global version-INI timestamp bookkeeping. No source payload changes, source-ZIP staging, completed/normal-profile/install/Steam/security/permission/registry changes. Red/blue overrides are diagnostic-only; they do not change the production registry.

A successful actual draw discriminator must corroborate visible colors with definition provenance, independent canonical identities, mapTo, factors, textures and consumer records. Two registered globals or populated target strings alone are insufficient. Material registration, diagnostic effective binding, source-equivalent visual acceptance and stipple cause are reported separately. If factors are ignored or evidence ambiguous, effective binding is **Unknown**, not Passed. Any failure preserves state and stops.

## Read-only preparation commands

```powershell
python tools/p22s_binding.py verify build/p22s_binding/release01/diagnostic
python tools/p22s_runtime.py preflight reports/p22s_runtime01/plan.local.json Bootstrap
& tools/p22s_native.ps1 -Phase Bootstrap -ValidateOnly
```

These do not authorize, create the runtime root, stage or launch. Never change a consumed budget, reuse a session or make `-Approved` substitute for explicit user authorization. **Road candidates, the observation-only reference, full stages, connectors and terrain are outside this request.**

## Authorization update — 2026-11-08

User explicitly approved Bootstrap plus conditional material diagnostic. Original preparation status above is retained as history. Approval is saved in `reports/p22s_runtime01/authorization.local.json`, with the pre-approval plan preserved separately. Read-only preflight and protected-state comparison passed. Only Bootstrap is armed; Binding remains disabled until successful bootstrap evidence is reviewed. Neither start has been consumed, the new profile is still absent, and no staging or launch was performed by the coordinator.

## Bootstrap evidence update — 2026-11-08

Human-operated bootstrap completed19:18:21–19:20:41 CET, PID19040, exit0. Frozen log57329bytes, SHA-256 `12c6d6e7d936e206a956124b0b809f52e5c4242421366e0a6f30fc00c50cb8d1`; correct0.40.5/D3D12 and `binding01/current`, Steam/cloud/listener suppressed, no level or mods loaded. Zero error-severity records; two warnings concern window extent and the existing UI-router signature. Debug shader-cache removal text is retained without attributing a material failure to it. All13source archives,1758retained history files,21engine and104tool/build fingerprints pass. All35protected file contents/sizes and registry observation match; only the permitted identical-byte global version-INI timestamp changed. Full20-check review and read-only reproducer are in `reports/p22s_bootstrap_review`.

The bootstrap attempt is consumed. On this successful review, the user's existing conditional approval enables **one Binding session**, subject to its native preflight. No package has yet been staged and the coordinator has not launched BeamNG. Material binding and telemetry remain Unknown until that test. Run only the Gate2 native command above; no bootstrap repeat, observation-reference session or road test.

## Binding completed — scope closed

The human-operated Binding session completed19:24:33–19:26:19 CET, exit0. Bounded renderer-facing material identity Passed: white source controls, red Akina derivatives and blue Akagi derivatives, with exact material/texture/consumer provenance and unchanged White object colors. Independent QA agrees. Source/protected/history/toolchain integrity checks pass; source-equivalent appearance, stipple cause and canonical-road physics remain Unknown. Actual result and all limitations: `P2_2S_BINDING_RESULT.md`.

**Both launch budgets are0; both authorizations are false. All earlier command blocks are retained history, not instructions to repeat. No new staging or start is authorized.** Preserve this completed profile and package. Any road or reference observation test needs a separately reviewed scope and renewed explicit approval.
