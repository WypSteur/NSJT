# P2.1C source-equivalent skin test — approval boundary

2026-11-07. **STOP: both authorized starts are consumed/disabled. Skin runtime crashed, exit1; effective isolation remains Unknown and the candidate is not accepted.** User reports freeze on Akagi material highlight followed by crash. Source-equivalent appearance/mapping was already wrong before the editor. See **`P2_1C_SKIN_RESULT.md`** and `reports/p21c_skin_review/` for failure evidence, crash preservation and integrity. No retry, editor-highlight repeat, repair, staging or further launch is authorized. Approved scope/history remain preserved in `reports/p21c_runtime01/approval.local.json` and `approved_scope_preserved.md`. Completed P2.1/P2.1B profiles and source archives remain intact. The preparation and commands below are historical, not actions to run again.

## Observed / verified — new Bootstrap passed

Human-operated native session **2026-11-07 23:21:20–23:21:54 CET**, PID **23316**, exit **0**. Actual0.40.5/build302427, D3D12 and exact **`C:\Users\WypSteur\BeamNG_P21C\skin01\current\`** userpath are logged. No level loaded; mods contain only empty `db.json`; Steam/cloud/listener are inactive. User reports “closed.”

Frozen log SHA-256 **`f528d2ad39c5df94e2617a830daf030f56a1f7fad1b5f10369cf4b881ed230e6`**,57,162bytes, matches current source bytes. **22evidence/integrity checks passed**, `reports/p21c_bootstrap_review/verification.local.json`. All13source archives,657retained files,14tool/config pins and21installed fingerprints match. All35protected contents/sizes and registry observations match; only permitted identical-byte global-INI timestamp changed. No game process remains. Log0E/2W: UI-router signature and swapchain extent, no map diagnostic. Skin rendering/effective binding remains untested.

Bootstrap budget is zero. **Skin read-only preflight passed** under the existing conditional approval before its one session. That session has now failed and its budget is also zero. Do not rerun either phase or activate other variants.

## Verified inputs and reproducibility

The existing `build/p21b/release02/japan_p21b_material_skin.zip` is reused byte-for-byte: SHA-256 **`7c3f27745c1af7d3f5e568f87dbe242dea1bcee25f7da76ac126d4254dd10ed0`**. Internal level: **`japan_p21b_material`**, selector title **`P2.1B material - skin`**. The title reflects the existing package; it is not the completed order_ab session. Both originals and labelled visibility-diagnostic instances, original rotations, DAE slots, collision flags and original texture references are unchanged. Only the existing generated names/mapTo and per-instance skin mapping isolate the proposed material identities. Akina opacityMap remains present; Akagi's field remains omitted.

New tooling: `tools/p21c_runtime.py`, `tools/p21c_native_skin.ps1`; visual checklist: `configs/p21c_visual_checks.json`. The consumed P2.1B toolchain is not edited. One existing unit test was made independent of the completed real profile by using a temporary root; it no longer assumes that profile remains unused. Runtime code and completed sessions were not altered by that test correction.

Runtime plan: **`reports/p21c_runtime01/plan.local.json`**. It pins **657 retained files**, including the entire completed P2.1B profile and prior completed evidence, **14 tool/config files**, **21 distinct installed-file/archive-member records**, the exact existing skin package/entries and all **13 original source archive hashes**. The added editor-source fingerprints support the proposed read-only inspection; they do not expose native C++ binding internals.

Independent source-equivalence QA passed seven checks. A separate independent engineering review passed four focused guard tests, parsed the new native wrapper, rechecked the prepared package and found no preparation blocker. Evidence: `reports/p21c_qa/` and `reports/p21c_research/engineering_qa.local.json`. **112 tests passed in53.195s**, and11final preparation/integrity checks passed. Read-only validation passed in PowerShell7 and WindowsPowerShell5; an unapproved invocation was refused before mutation. Skin preflight correctly refuses unreviewed Bootstrap evidence. Overall results are in `reports/p21c_preparation/verification.local.json`, with full output `full_tests.txt`. Static results do not establish effective skin binding.

## Approved exact authorization — two conditional human-operated starts

1. **Bootstrap once:** create new **`C:\Users\WypSteur\BeamNG_P21C\skin01`**, main menu only, then quit normally. Review actual **`skin01\current`** effective userpath, version/build, D3D12, exit0, empty mods, inactive Steam/cloud/listener and protected/source integrity. A new root needs its own isolation check before staging; completed profiles are not reused.
2. **Skin once, only after that review passes:** no-overwrite copy the hash-pinned original Akina and Akagi ZIPs plus the exact skin fixture into the confirmed new `current\mods`. Load **P2.1B material - skin**. Perform the appearance and effective-binding checks below, collect local captures, quit normally and stop.

The new root was absent at preparation and now contains only the reviewed empty Bootstrap data. No normal/completed-profile, installation, Steam-option, registry, permission, security or source-content edits are authorized. One unique session marker consumes each attempt even if staging/start fails; no blind retry, cache clearing, repair, material hot reload, phase auto-advance or replacement start follows. Missing props, launch failure, unexpected prompts or integrity mismatch end the session; preserve evidence. Unsupported/ambiguous inspection leaves **Unknown**, not permission to alter materials.

Executable: **`D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe`**, **0.40.5.0.302427**, SHA-256 **`43f546374d820e7249d0307cb44767f1253922c3334b4c03f59585ca93a53aea`**. CWD: **`D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64`**. Exact arguments:

```text
-userpath C:\Users\WypSteur\BeamNG_P21C\skin01 -nosteam -notelemetry -nosubmitcrashreport -nocmdlistener
```

Default renderer selection was retained; no gfx/display/map/vehicle/console argument was added. Approved launches used ordinary non-elevated **native Windows PowerShell outside Codex**. **Both commands below are history and must not be rerun.** Their one-time budgets are consumed:

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p21c_native_skin.ps1' -Phase Bootstrap -Approved
# Quit normally; STOP for coordinator isolation/closure/integrity review.

& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p21c_native_skin.ps1' -Phase Skin -Approved
# Only after reviewed Bootstrap. Collect appearance/focus evidence, quit, STOP.
```

Approval allows only this fresh isolated game-authored profile data/settings/caches/logs/screenshots/editor preferences, immutable dependency copies, unchanged generated skin package/read-only Lua, the existing clearly labelled diagnostic copies/support floor, human free camera and read-only Material Editor operations below, plus identical-byte global version-INI timestamp bookkeeping. Opening Material Editor also registers installed vehicle materials in memory; those logs/objects are expected editor activity, not extra mods. No Material Editor Save/Apply, source or generated-material edit, transform/LOD/opacity change, scene save, alternate material discriminator or console mutation is included.

## Human appearance checks

With **F8** free camera, keep FOV/resolution/detail settings unchanged and all four props identifiable. Akina is x=-4, Akagi x=+4; original-flag row y=0, labelled diagnostic row y=8, at z=2. Capture **close → medium → distant → medium return → close return**, pausing before Ctrl+P. These are framing bands, not measured distances. Record which props/body/glass/wheels/shadows show stippling, whether it persists after stopping and whether it reverses on approach. If no actual pose/LOD readout is available, leave those values Unknown.

Use ordinary shaded views with Material Editor focus/isolation **Off** for appearance comparisons. Both source DAEs contain `bb_autobillboard25`, making detail transitions a hypothesis worth observing, not an established explanation. Do not force detail, alter opacity/alpha settings or change source LODs to obtain a preferred appearance. The prepared support floor is only for entry stability; this is not a road-contact experiment.

## Human effective-binding checks

Exact installed-source anchors and limitations: **`P2_1C_BINDING_EVIDENCE.md`**. At close range with all four props visible:

1. **F11 → Windows → Material Editor**. Use the globe toolbar button, tooltip **Shows All Loaded Materials**, so raw object-selection filters do not hide namespaces. Search `p21b_`.
2. Select **`p21b_akina_MI_Comn_car_A_00`**, capture visible identity/file and layer0 maps without editing. Enable **Highlight In Scene The Submeshes Using This Material** to Solid. Capture positive highlight on **both Akina props and neither Akagi prop**. The optional isolate toggle may corroborate that same group; it is not necessary if positive highlight is clear.
3. Restore highlight/isolate Off. Select **`p21b_akagi_MI_Comn_car_A_00`** and repeat, expecting positive highlight only on **both Akagi props**. Capture identity/provenance and empty opacity state. Do not click Save/Apply or change fields.
4. Restore both toggles Off, hide the editor and return to an ordinary close view before exit. A save prompt is a stop condition; do not accept it.

Read-only native focus is an operational renderer-facing inspector, stronger than list strings. Its C++ implementation is unavailable, so ambiguous, absent or nonexclusive focus cannot by itself prove a failed renderer remap; it leaves effective isolation **Unknown** unless concrete independent counterevidence exists. A raw/global fallback object alone is not proof it is used in a remapped draw. The actual `skin` field, target list and two registered Material objects **never alone qualify as Passed**.

Pass requires all seven user criteria: independent source-equivalent fields (Akina opacity, Akagi no inheritance), effective per-family binding corroboration, no effectively used fallback/merge, unchanged content, normal lifecycle/integrity, and no attributable remapping regression. Exact acceptance and consumer-class limits are in **`P2_1C_SKIN_RESULT.md`**. Unresolved evidence or an unattributed appearance issue remains Unknown. Concrete wrong effective binding/preservation failure is Failed. No automatic pass is generated by the wrapper.

## Reproduction / stop boundary

```powershell
python -m unittest discover -s tests -v
python tools/p21c_runtime.py preflight reports/p21c_runtime01/plan.local.json Bootstrap
.\tools\p21c_native_skin.ps1 -Phase Bootstrap -ValidateOnly
python reports/p21c_visual/inspect_visual_sources.py
git diff --check
```

These preparation gates passed before the sessions; completed-session preflight now intentionally refuses reuse. Use `python reports/p21c_skin_review/verify_failure.py` for frozen failure-evidence checks, not a runtime command. The final world remains **one loaded level containing all12stages and connected environments**; temporary free-camera fixture inspection does not implement region travel. Stop after the failed Skin attempt. No connector, terrain generator, full-stage activation, order_ab/order_ba repetition or diagnostic color substitute is built or authorized here.
