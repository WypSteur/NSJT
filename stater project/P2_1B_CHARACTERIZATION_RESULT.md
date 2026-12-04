# P2.1B order_ab result — shared material contamination observed

2026-11-07. **The conflict-characterization gate is complete; material isolation is not established.** One human-operated native session loaded the two original carG consumers plus their labelled diagnostic copies in `japan_p21b_material`. All four props are visible in the supplied screenshots. Original ZIPs, DAE geometry/slots and source definitions remain untouched. No reverse-order, skin or full-stage session occurred.

## Observed / verified — the material is a hybrid

The frozen log contains eight complete `P21B_PROP` records and six complete `P21B_DEFINITION` records: four consumers and three queried definition names at each of two observations. All consumers return the authored target `MI_Comn_car_A_00` and resolve its lookup to one non-auto-generated Material. Both observations report this same state:

| Read field | Observed value / origin |
|---|---|
| name / mapTo | `MI_Comn_car_A_00` |
| definitionFile | `/levels/japan_p21b_material/art/010_akina.materials.json` |
| layer0 baseColorMap | Akagi `T_car_A_00_D_d.color.png` path |
| layer0 normalMap | Akagi `T_car_A_00_N_n.normal.png` path |
| layer0 roughnessMap | Akagi `T_car_A_00_C_r.data.png` path |
| layer0 opacityMap | **Akina `T_car_A_00_D_o.data.png` path persists** |
| groundType | empty; original noncolliding prop definitions omit it |

Akagi's exact original definition does **not** declare opacityMap. The active bridge loaded exact original dictionaries at `010_akina.materials.json` then `020_akagi.materials.json`; all three later-declared common texture paths now point to Akagi while Akina opacity remains. This is an observed **mixed field state**, not a clean first/last-definition winner. `getFileName()` alone is therefore insufficient evidence of individual field provenance or an unchanged source definition.

**Engineering conclusion:** the unmodified shared name/mapTo bridge does not retain two distinct original material states for these consumers. The observed update/retained-field behavior explains the concrete preservation failure; the native loader's full internal algorithm is not established by one observation. File order is not a permanent isolation solution. Common base/normal/roughness payloads have identical source hashes, so their differing paths do not themselves imply a visible color difference. Whether the extra opacity field affects the source shader's output remains Unknown.

All ten resolved Material records (eight consumer lookups plus two global lookups) report four available compiled DDS candidates: **40 nonempty field occurrences, four distinct DDS paths**. Referenced PNGs are absent and compiled candidates exist, consistent with prior probes. No inspected Material is auto-generated; no prop/target-inspection error is recorded. Both namespaced candidate definitions are unresolved as expected because this was **order_ab**, not the skin variant.

`getTargetCount/getTargetName` ran successfully and returned the one original target. That establishes method availability for this unskinned case, not whether it reports raw or remapped targets after skin. These readouts are not shader draw-call tracing and do not establish per-instance isolation.

## Observed — scene and screenshots

All four objects report collision/decal `None`, empty skin, and original shape paths. The two source-flag replicas retain their authored false render flag; the two labelled diagnostic replicas were authored `isRenderEnabled:true`. **Runtime `isRenderEnabled()` returns false for all four**, including diagnostics, while captures show all four props. Preserve the difference between authored metadata, native query result and observed pixels. The query is not accepted as an effective visibility oracle; its exact semantics remain Unknown. No correction/retry or scene save was performed.

The props float above the diagnostic grid according to the prepared translations and are noncolliding; this is a static material fixture, not a drivable vehicle/road-support test. The entry vehicle was **`pickup / vehicles/pickup/d15_4wd_A.pc`**. No road/ground-model/contact result is inferred from its presence on the installed-convention support floor.

Six fresh 1280×720 captures were inspected; all source/copy hashes match:

| Local capture time CET | Observed image | SHA-256 |
|---|---|---|
| 22:26:13 | Four shaded van props ahead of entry pickup, diagnostic grid | `6fe1d784f6626cfc877e3c2619912607d6faafd755e0489bc29c6e48fe74f753` |
| 22:26:27 | Free-camera view of all four props with visible body/wheel/window detail | `bad352fbe1ec5d9a75a6a3d575c3358decb602f5d2ae7941589670478d67d6e2` |
| 22:26:43 | Distant view; insufficient detail for material judgement | `1ac1f20de7313050eebef0ff87c4dea3f7d3d5af534336e98d0ac6d616d173a2` |
| 22:26:47 | Distant view of fixture | `41162fd04b8ce446ee45c48913e3113509f352eb76c4b56d87544513f33a1fc4` |
| 22:26:54 | **Stippled/dotted prop surfaces visible in this frame** | `ae8366c0aed9f4f161918ecc43aad1faf3e3ededd172ab74cbdefbddd556da7f` |
| 22:27:11 | Close view again shows solid shaded bodies | `0fbe15b54a5af48afb2cf27eae9f97d3b81005ce3234787cd42de6141b36d3da` |

The stippled frame is an observed visual issue. Persistence and cause are Unknown: screenshots alone cannot distinguish LOD transitions, material opacity, renderer behavior or capture timing. It is not evidence that source geometry is broken, and it is not permission to change source LOD/material data. The next material-isolation test should retain close and more distant observations. The user's report is **“closed, SS took”**; no additional human visual-quality acceptance is invented.

Copies are under `reports/p21b_runtime01/session_characterize01/screenshots/<SHA-256>.png`; original filenames and paths are in `screenshots.local.json`.

## Verified — lifecycle, logs and integrity

Native session **2026-11-07 22:25:29–22:27:20 CET**, PID **19736**, exit **0**, same pinned 0.40.5.0/build302427 executable, Bin64 working directory and suppression flags. Default D3D12 and exact `C:\Users\WypSteur\BeamNG_P21B\conflict01\current\` isolation are observed. Exactly one `japan_p21b_material` mission loaded and ended. Steam/cloud/listener are inactive. No collection error or remaining game process was observed.

Frozen log: `reports/p21b_runtime01/session_characterize01/runtime/beamng.log`, **88,833 bytes**, SHA-256 **`6bfb98cd9249ac68728963ff4b3c92b8f4e4ec5078b4be92e2f13fd60d6e51d4`**; source, frozen copy and current-profile bytes match. The prior Bootstrap log remains preserved separately. Prop observation times **31.20845 /35.61536 s**, interval **4.40691 s**; the callback target label is not an exact wall-clock measurement or performance sample.

Log totals: **6 E /8 W**. All six E lines are `d3d12ma UNFREED ALLOCATION` diagnostics at approximately110.023s, after level end108.09595s during shutdown. Similar allocator diagnostics also exist in retained original-map baseline logs; that does not prove the same cause or that these diagnostics are harmless. No map-specific cause is established. They are retained as unresolved runtime-health evidence rather than presented as a clean zero-error run.

Warnings: three selector-signature lines, one plate-template fallback, inactive achievements, swapchain extent, and two transient-pool frame-boundary warnings. The transient-pool warnings were not present in this profile's empty Bootstrap. No missing prop texture or controller exception was identified. Source controllers were not activated in this fixture, so their compatibility remains untested.

**32 evidence/integrity checks passed**, including all13 original archive pins,308 completed-session/profile fingerprints,11 toolchain pins and17 installed fingerprints. Exactly original Akina, original Akagi and pinned order_ab fixture are active; staged bytes match. All35 protected file contents/sizes and registry observations match; only the allowed identical-byte global version-INI timestamp changed. A fresh post-review discovery/protected snapshot matches closure. Coverage is the recorded normal-profile root logs/JSON/settings, global INI, installation startup.ini and registry observation, not a complete OS audit.

Independent QA corroborated the hybrid state, lifecycle, material counts, diagnostics and integrity. Derived records: `reports/p21b_characterize_review/verification.local.json`, `runtime_probe.local.json`, `bootstrap_vs_characterize.local.json`, `discovery.local.json` and `protected_current.local.json`.

Reproduce the read-only frozen-evidence review:

```powershell
python reports/p21b_characterize_review/verify_characterize.py
git diff --check
```

No pinned generator/toolchain code changed during review. The earlier108unit-test result remains a preparation result; no unnecessary unit-suite rerun is claimed. The32checks above use actual frozen runtime data and do not themselves prove pixel correctness or skin isolation.

## Proposed next experiment / stop boundary

Both authorized P2.1B starts are consumed and disabled. **Stop here.** No reverse-order, skin, full-stage or connector start is authorized, and no active packages are changed during this review.

The next risk-reducing experiment is the already prepared **`skin` candidate** from `build/p21b/release02`, preserving original slots/geometry and using unique generated material names/mapTo plus documented per-instance `TSStatic.skin`. Verify each consumer's intended definition/opacity and actual effective binding; global Material presence, authored skin text or raw target strings alone are insufficient. If available readouts cannot distinguish effective binding, prepare a separately labelled and approved visual discriminator or per-instance Material Editor inspection. No supported skin result is assumed.

An additional order-reversal run is not currently needed to establish this preservation failure. It remains available only if a specific unresolved loader question justifies its own scope. A new concrete native staging/launch plan and explicit approval are required for skin; the consumed characterization plan must not be reused or silently extended.

Full-stage candidates remain complete metadata preparations and **not stageable**. Resolving this TSStatic conflict would not by itself establish forest remapping, controller/global ownership, terrain, background culling, full-stage physics or performance. The final architecture remains all12stages in **one** loaded world with uninterrupted physically connected roads, never region map switching or teleportation.
