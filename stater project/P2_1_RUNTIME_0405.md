# P2.1 — fresh 0.40.5 runtime scope

**Final outcome, 2026-11-07: the approved Pair test passed within its bounded scope.** One probe level loaded/ended, exit0, both complete diagnostics resolve seven actual materials/37 texture fields/30 distinct DDS candidates, three new screenshots were reviewed, and the user confirms support/driving/steering/braking on both patches. **30 final evidence checks pass**; 0E/26W, source and protected contents intact apart from allowed identical-byte global-INI timestamp bookkeeping. See `P2_1_PAIR_RESULT.md` for the frozen evidence, limits and next shared-material/full-stage proposal. All starts are consumed/disabled; do not rerun commands below. Phase stopped. Preparation/review checkpoints below are retained history and authorize no further start.

**2026-11-07: Bootstrap and corrected Control passed review; one already-approved Pair start is ready. Pair has not run.** Read-only discovery after the user closed BeamNG found no running BeamNG processes. Installed version is **0.40.5.0.302427**, Steam build **26461569**. The successful 0.40.4 control remains recorded in `P2_1_CONTROL_RESULT.md`; its profile, plan, packages, logs and protected references are retained separately.

## Observed / verified — corrected 0.40.5 Control passed

The user-operated Control ran **2026-11-07 17:45:45–17:57:51 CET**, PID **7008**, exit **0**. Only `japan_p21_probe` loaded and ended. The actual vehicle was **`vivace`, `vehicles/vivace/ardente_S_410Q_DCT.pc`**, rather than the earlier bx; retain this configuration for Pair where available. No comparison of vehicle performance or friction with the old control is claimed.

The first-update forward matches the proposed road direction to logged floating-point precision (computed horizontal difference about **0.000003°**); the later sample differs **0.0235°**. The user confirms the car faces along the road and controls were untouched for five seconds, followed by **“All worked; game closed”** for slow rolling/steering/braking. The `settled3s` label denotes the accumulated callback target; actual logged interval between the two samples is **11.017 s**, not three wall-clock seconds or a performance benchmark. Settling/support is corroborated by human observation and two stationary rear/chase captures, not inferred as a tire-force measurement.

Both diagnostic samples resolved all **three non-auto-generated Material objects**, expected bridge definition filenames, exact mapTo/groundType and **13 nonempty texture fields with available DDS candidates per sample**. Road remains `Visible Mesh Final`, markings `None`, render flags remain false while photographed surfaces are visible. No render-enabled duplicate, source geometry/material edit or substitute support floor was introduced.

**28 evidence/integrity checks passed** in `reports/p21/0405_control_review/verification.local.json`; raw/copy/current log hash **`643e0dc2b448deb1fa714d8425f1c4919ab4da5c0122953d7299d4d30a676b52`** matches. Both screenshot hashes match originals. All13 source archives,191 retained completed-evidence,17 installed and6 toolchain fingerprints remain intact. Protected contents/registry observations match; only permitted identical-byte global INI timestamp changed. Log has **0 E /12 W**:8 slow-extension warnings, selector signature, license-plate fallback, inactive achievements and swapchain extent. The missing preview errors are absent. Independent QA corroborated the pose/material/integrity observations; driving acceptance uses the user's separate confirmation, not the 0km/h screenshot HUDs.

Bootstrap and Control budgets are consumed/disabled. **Do not rerun either.** Pair read-only preflight passed; its one remaining start and bounded F8/F7 fixture placement were already conditionally approved. No Pair staging or launch has occurred yet. Stop after that result; no shared-material/full-stage/connector test follows automatically.

## Observed / verified — empty bootstrap passed

The user-operated native bootstrap ran **2026-11-07 17:41:13–17:42:50 CET**, PID **16296**, exit **0**. The log confirms **0.40.5.0 / build302427**, D3D12, exact `C:\Users\WypSteur\BeamNG_P21\probe0405_01\current\`, main menu and inactive Steam/cloud/command listener. No level loaded and mods are empty. This is not a road/contact result.

**22 evidence/integrity checks passed**, recorded in `reports/p21/0405_bootstrap_review/verification.local.json`. All13 source archives,191 retained completed-baseline fingerprints,17 installed fingerprints and6 toolchain fingerprints match. Protected contents/registry observations match before/after and at review; only the permitted identical-byte global INI timestamp changed. Frozen log SHA-256: **`9ed46573fb68b7190075205c55314bc839979dd75c78107bf0262f0dc1d87b00`**, matching preserved/current bytes. Log summary has **0 E /14 W** lines:11 extension timing,1UI-app timing,1UI-signature and1swapchain-extent warning. None is a map diagnostic; no map was loaded.

Bootstrap's one-start budget is consumed. **Do not rerun Bootstrap.** At the bootstrap checkpoint Control preflight passed; that Control has since run and passed as recorded above. Only one Pair start remains.

## Observed foundation and proposed sequence

The targeted installed-source review is in `reports/p21/0405_preparation/conventions.md`. Relevant material-file discovery, scene hierarchy, mainLevel callbacks, read-only diagnostics and common groundmodels remain present. Seventeen installed file/archive-member fingerprints were recorded. Full byte equivalence with 0.40.4 is Unknown. Release03 rendering, contact and corrected spawn heading on 0.40.5 remain unverified.

The next scope uses **three conditional native starts**, with a mandatory coordinator review between each:

1. **Bootstrap:** one empty new profile start, main menu and normal exit. Verify actual version, D3D12, effective `current` userpath, inactive Steam/cloud, empty mods and integrity.
2. **Control:** one corrected release03 Akina-only session. Verify heading before human input and after settling, rendering/material resolution, road support, gentle steering/braking, logs and integrity. A previous-version control does not certify the corrected fixture on this build.
3. **Pair:** only after the 0.40.5 control passes, one first Akina+Akagi session in the **same new level**. Verify both chains, seven actual material definitions, compiled texture availability and observed vehicle contact on each.

This sequence separates the version/spawn changes from adding Akagi. A failure stops the sequence; no automatic advance, restart, reload, repair, scene adjustment or fallback to a normal/completed profile follows.

## Prepared profiles, packages and preservation

New root: **`C:\Users\WypSteur\BeamNG_P21\probe0405_01`**. Expected effective path: its **`current`** child, accepted only after actual bootstrap evidence. The approved bootstrap created this root; original Akina and the generated release03 control package are now staged. Pair staging has not occurred. Completed `BeamNG_P20R\probe01`, `BeamNG_P20R\akagi01` and `BeamNG_P21\probe01` remain untouched.

Local plan and package metadata: `reports/p21/runtime0405/plan.local.json`. The user approved **“Approve the three conditional 0.40.5 tests.”** The approval remains recorded. Bootstrap and Control are now consumed/disabled; Pair is enabled by the completed Control review under the existing conditional approval. Each proposed phase has a one-start budget; unique session markers prevent reuse. **191 retained completed-baseline/evidence fingerprints**, all 13 original ZIP hashes, the six-file toolchain and 17 installed fingerprints are checked before actions. The toolchain and installed fingerprints are also checked at closure.

The stable new protected snapshot is `reports/p21/runtime0405/protected.local.json`. It observes the current 0.40.5 normal-profile/control state; it does not replace or rewrite the earlier 0.40.4 reference. Snapshot coverage is the recorded normal settings/root control files, global version INI, installation startup.ini and registry-userpath observation, not all OS or Steam caches.

Both candidate packages come from **`build/p21/release03/`**. Compared with executed release02, road/marking scene files and material subsets are byte-identical. Changes are generated spawn-marker rotations, first-update plus three-second diagnostics, and a project-authored selector card. The revised heading is empirically calibrated and still needs runtime verification. No source DAE, collision mesh, banking or mesh material slot is edited.

| File | SHA-256 |
|---|---|
| Original `gameproject_akina_day_dry.zip` | `77c4c49f70443f873c80d9c72af1a91ca44df4eca89817fd18d6e6d4d27d4b4e` |
| Original `gameproject_akagi.zip` | `8573b3f93ac05dd3aab333a59218518917544c6f3f0ec4fbcf1661bd207ff63f` |
| Generated `japan_p21_probe_control.zip` | `a7f368af6c5c5056f5e80be71457ffaf069f9fde30d80440d8d86023e6dca471` |
| Generated `japan_p21_probe_pair.zip` | `bafa5080326c210b62332e709160ce9dee31f84713f14fb1dc497227497aaab8` |

**Control staging**, after reviewed bootstrap only: no-overwrite copy of original Akina ZIP and generated control ZIP into the confirmed new `current/mods`.

**Pair staging**, after reviewed control only: archive the exact hash-pinned generated control ZIP under the new Pair session's evidence directory, outside active mods; retain the unchanged staged Akina dependency; no-overwrite copy original Akagi ZIP and generated pair ZIP into mods. No source ZIP is moved, unpacked, repacked or overwritten; no mod database is manually edited. Exactly one generated probe variant must be active. All third-party material metadata/generated binaries remain outside Git.

## Exact native launch procedure — approval required

Wrapper: `tools/p21_0405_native_probe.ps1`; read-only preparation/gates: `tools/p21_0405_runtime.py`. These are separate from the completed 0.40.4 wrapper and plan.

Executable: **`D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe`**, SHA-256 **`43f546374d820e7249d0307cb44767f1253922c3334b4c03f59585ca93a53aea`**. Working directory: **`D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64`**. All starts use exactly:

```text
-userpath C:\Users\WypSteur\BeamNG_P21\probe0405_01 -nosteam -notelemetry -nosubmitcrashreport -nocmdlistener
```

Default renderer selection is retained; D3D12 must be observed. No extra display, renderer, level, vehicle or API launch argument is introduced. Run only from ordinary **non-elevated Windows PowerShell outside Codex**. The following are separate, one-time commands, **not a block to run together**:

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p21_0405_native_probe.ps1' -Phase Bootstrap -Approved
# Quit and STOP for coordinator review. No map in Bootstrap.

& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p21_0405_native_probe.ps1' -Phase Control -Approved
# Quit and STOP for coordinator review. Pair refuses incomplete acceptance.

& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p21_0405_native_probe.ps1' -Phase Pair -Approved
```

Approval would permit only the new isolated game-authored settings/caches/mod database/logs, the generated read-only diagnostic Lua, original dependency packages, local screenshots/evidence collection, the specified generated-control archive move and identical-byte global version-INI timestamp bookkeeping. It would not permit normal/completed-profile edits, installation/Steam-option/registry/security/permission edits, deletion, cache clearing, automatic repair, shared-material challenge, full-stage import, connector or scenery generation.

## Human verification and same-session pair access

**Control:** select **P2.1 Road Probe - control**. Use the same `bx / vehicles/bx/200bx_gtz_M.pc` configuration where available and record the actual selection. Leave controls untouched for approximately five seconds so early/settled pose evidence can be compared. Confirm the car faces along the road and stays supported before moving. Then use a short central section for gentle rolling, steering and braking. Capture a wide road view and a wheel/road view with Ctrl+P. Quit normally. Missing/invisible roads, cross-road spawn, falling or other failures end the test without correction/retry.

**Pair:** select **P2.1 Road Probe - pair**, default Akina patch, and repeat its checks. Capture both disconnected patches in one view. Both chains are in one level, with a 25 m empty bounds gap; no support floor or connector is present. The proposed Akagi support anchor is approximately `[63.615,0,30]` in probe coordinates, compared with Akina `[0,0,30]`.

Approval must explicitly include **human free-camera/F7 test-fixture repositioning** to check the second disconnected patch in the same loaded mission. Use F8/free camera, fly to the longer Akagi road patch, align along the road with camera just above its central surface, then F7 to place the current vehicle there. Check settling, rolling, steering and braking and capture evidence. If safe placement cannot be established, quit and mark that coverage Unknown; do not keep trying positions or reload the level. These are the [documented default vehicle-placement controls](https://documentation.beamng.com/tutorials/features_showcase/teleport_vehicle/) and verified installed `lua/ge/server/commands.lua` operation. Do not upload screenshots or save editor scene changes.

This diagnostic placement does not demonstrate continuous travel between patches. The final architecture still requires uninterrupted physically drivable roads with **no teleportation, level switching or visible loading transitions**. Pair acceptance requires one loaded mission, visible correct assets/materials and observed contact on both, not two entries in a mod list or a successful F7 operation by itself.

## Static verification and approval boundary

The new version/context guards reject wrong executable/version, running sessions, ambiguous installations and incomplete prior evidence. Archive-member fingerprints are checked through ZIP reads rather than treated as ordinary paths. Read-only native Bootstrap validation passed in PowerShell 7 and Windows PowerShell 5; unapproved invocation was refused. Control and Pair remain blocked until their prior phase is actually reviewed.

```powershell
python -m unittest discover -s tests -v
python tools/p21_0405_runtime.py preflight reports/p21/runtime0405/plan.local.json Bootstrap
.\tools\p21_0405_native_probe.ps1 -Phase Bootstrap -ValidateOnly
```

**77 tests passed** (11.535 s), including six updated-version guard tests. Independent installed-source and final engineering QA passed. Exact results are recorded in `reports/p21/0405_preparation/verification.local.json`; static tests are not runtime compatibility tests. Both old and new source ZIP hashes and completed profile evidence remain preserved. **Bootstrap and Control have occurred; Pair has not been staged or launched.**

The explicit approval for the three conditional starts and bounded staging/human operations above is recorded. Bootstrap and Control are complete; run only Pair next, then stop for evidence review. Each phase still pauses for evidence review. Stop after the pair result; shared-material and full-stage tests remain separate subsequent gates.
