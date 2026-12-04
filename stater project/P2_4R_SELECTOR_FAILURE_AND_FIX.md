# P2.4R — aborted map-selection test and bounded metadata correction

2026-11-13. **Observed selector failure; complete Akina never loaded.** The user stopped because selecting Not so Japan Toge reverted to another map. No new start, cache deletion or completed-profile repair was performed.

## Actual session result

`reports/p24r_candidate_runtime02/session_candidate01/` records native exit0, staged canonical package `12779e42…cf612`, and no native wrapper Failure. Collection correctly retains missing canonical capture as a failed acceptance condition. Do not clear the error or invent a material/terrain/contact record.

The mod database marks the one canonical ZIP active and the log confirms its mount. The user selected the intended stock Vivace configuration, but **only West Coast USA loaded, twice** (log times53.41366 and128.77925). There is no `not_so_japan_toge` level-loading/loaded record. Akina geometry import, effective materials, terrain, forest, collisions and performance remain **Unknown**. Any process RAM samples cover this wrong-level session, not Akina.

Independent runtime review:26/26 evidence checks corroborated. Original13archives,27installed records,55old/3new toolchain records,10,173retained files and66protected files match. Old profile, package, logger, source evidence and consumed launch history are retained. New Candidate budget is0; no retry is implied by a clean process exit.

Frozen139,441-byte log SHA-256: `362b6bc1f70ce5ae8a9da5821039ef3c7d491419c806747e9f794f64844c403c`. The log has16spawn-validation failures,17setSpawnPoint signature warnings, doubled image URLs and missing fallback-preview requests.86error-severity records include selector/CEF image requests and38D3D12MA shutdown entries. These are not evidence of an Akina mesh/physics failure; the level was not loaded. No screenshots were collected.

## Proven installed-code path

The source is the installed0.40.5 implementation, not a guessed API:

1. `lua/ge/extensions/core/levels.lua:125–128` unconditionally prefixes each `info.previews` entry with `l.dir .. '/'`. The generated entries were already absolute project-level virtual paths, producing `/levels/not_so_japan_toge//levels/not_so_japan_toge/art/...jpg`.
2. `freeroam/freeroamConfigurator.lua:354–365` adds the enriched level previews and discovered entrypoint to tile validation files. `fetchSpawnPointTile:449–452` attaches that list to the selected spawn tile.
3. `validateFiles:1747–1756` checks file/directory existence. The doubled paths are absent.
4. `getCurrentSpawnPointTile:1765–1775` emits the observed warning and resets level/spawn selection to the default West Coast values.

Thus the preview defect directly explains selection rejection, not merely a blank thumbnail. Both spawn object names/default mapping already match the compiled scene. The setSpawnPoint signature warning is observed but does not require engine modification to correct this traced failure.

The same native metadata reader prefixes spawn `preview`/`previews` and minimap `file`. Their seven affected references are4level previews,2spawn previews and1minimap. The old `_preview.png` request was the fallback after an invalid spawn-image path. Correctly relative references resolve the actual existing source images; no fabricated fallback artwork is necessary.

Installed evidence hashes:

- `core/levels.lua`: `20d3586500d85dcf3ee554e5cc7b0959f68616088e2049c29e9da88975f0c123`.
- `freeroam/freeroamConfigurator.lua`: `8284592b01a402efdab0ef8fb1cf2d078af5403ff7c05759e0a6f483790977fb`.

Exact evidence and proposed metadata: `reports/p24r_selector_engine_analysis/`. Independent session review: `reports/p24r_selector_runtime_qa/`.

## Minimal correction

New `tools/p24r_selector_fix.py` writes fresh `build/p24r_akina/release03` and identical repeat `release04`. It preserves the tested package and rejects overwriting releases, changed source evidence/native implementation, missing/unsafe images or unexpected metadata fields.

The sole runtime change is **seven values in `levels/not_so_japan_toge/info.json`**: remove the already supplied level prefix because the native UI owns it. Every value still targets exactly the same packaged canonical image bytes. No scene/spawn identity, scene transform, original archive, DAE, texture, material slot, collision or controller is changed. All1103other payloads,744DAE,1,047scene records/1,008TSStatic and44,024forest placements/20types are byte-identical. Registry/source metadata remain unchanged. No new art, landscape or connector is introduced.

Revised package:308,943,922bytes, SHA-256 **`a8402b7912d5ec2693232860a190185865837bb1c38ff1f95a447fe6f8452130`**. Static path resolution now finds every validation image and the native `main/` entrypoint, plus both spawn images and minimap. This is **Verified static resolution**, not successful native selection or load.

## Verification and next gate

19/19 targeted tests Passed (7metadata/native-contract regressions,12runtime guards). Independent comparison confirms exact one-file delta and complete deterministic repeat;1136mechanical assertions comprise32summary/consistency checks plus1104ZIP/tree payload comparisons, not1136engine tests. No old preservation verifier is weakened and no accepted binary resource is rebuilt.

```powershell
python -m unittest discover -s tests -p "test_p24r_selector*.py" -v
python tools/p24r_selector_fix.py verify --output build/p24r_akina/release03
python reports/p24r_selector_fix_qa/review.py
```

Build reproduction requires unused release directories; completed release03/release04 are never overwritten. Source/UI manifests and reports reside in their respective `manifests/selector_correction.json`. The inherited `p24r_resolution`/component manifests remain historical terrain/behavior evidence; this new explicit UI overlay identifies the exact metadata correction.

The next proposal uses fresh `BeamNG_P24R/akina02`, preserving failed `akina01` unchanged. One empty bootstrap establishes its actual isolated path before staging; one conditional corrected complete-Akina attempt follows reviewed evidence. The new collector requires **exactly one canonical mission load**, records wrong missions explicitly and separates failed test observations from source/protected integrity errors. No new staging/start is authorized until renewed approval of `P2_4R_SELECTOR_RUNTIME_PROPOSAL.md`.
