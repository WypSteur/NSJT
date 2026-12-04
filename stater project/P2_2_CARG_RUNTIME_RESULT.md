# P2.2 carG runtime — Failed at generated COLLADA import

2026-11-08. **Prototype acceptance: Failed. Intended effective material binding: Unknown, not exercised.** BeamNG exited normally, but both generated source-derived meshes were rejected and every carG TSStatic used the engine's NoMesh placeholder. Both authorized starts are consumed/disabled. No retry, new package, pipeline edit, source modification or further runtime staging/launch was performed during this review.

## Observed runtime evidence

Native session **00:34:20–00:36:23 CET**, PID26608, **exit0**, no collection errors. Version0.40.5/build302427, D3D12, expected `C:\Users\WypSteur\BeamNG_P22\canonical01\current`, unchanged Bin64 CWD/arguments, Steam/cloud inactive and listener disabled are verified. The generated level loaded once and ended normally. This lifecycle success is not asset-import success.

Only **japan_p22_canonical.zip** is staged/active, SHA-256 `7e3f996d550e11464442b6435253f247f9cdf61068ea0eb55ae15222bed02964`. Neither original stage ZIP is mounted as a mod. Both source-derived shapes fail before material binding:

```text
Collada Shape error: Failed to load XML document from memory
Collada Shape error: Could not parse .../art/canonical/mesh/<id>.dae
Failed to load Collada shape: ...
Unable to load shape: ...
```

Four failures occur at approximately26.784–26.790s: two references per derivative, corresponding to original-flag and labelled visibility instances. All four `P22_CANONICAL_CONSUMER` records at approximately32.911s report `targets:["NoMesh"]` and material `NoMesh`, from installed `/core/art/shapes/main.materials.json`. These are not loaded original carG models.

The two `P22_CANONICAL_DEFINITION` records independently show the expected unique Material names/mapTo and distinct generated definition files. Their registered fields match the source-equivalent candidate: four maps including opacity for Akina, three maps without opacity for Akagi; all seven nonempty cooked DDS candidates exist. This verifies registration/provenance/path availability only. It cannot prove shader use, texture decoding or rendering of the intended models, because their shapes did not import.

## Acceptance record

| Criterion | Result |
|---|---|
| Fresh isolated bootstrap and native lifecycle | Verified; Bootstrap and Prototype exit0 |
| Single generated ZIP active, no original-stage mod dependency | Verified active mod set and staged hash |
| Both converted carG source meshes load | **Failed**, native XML import rejection |
| Source-equivalent prop rendering | **Failed**, NoMesh placeholders replace all four props |
| Two unique source-equivalent definitions register | Verified registered fields/provenance; DDS candidates available |
| Actual intended per-consumer material binding | **Unknown**, intended shapes unavailable |
| No fallback / no unexplained visual regression | **Not met**, engine NoMesh fallback |
| Protected geometry and source payload preservation | Static checks still pass; does not establish native importability |
| Source/profile/installation integrity | Verified within the recorded fingerprint/snapshot scope |

Six1280×720 screenshots at **00:35:07,00:35:14,00:35:20,00:35:31,00:35:41,00:35:58 CET** were visually reviewed. They show magenta **NO Mesh** placeholder geometry in the four fixture positions, with the installed blue entry pickup, floor and sky rendered. Close/medium/distant/return views do not contain actual carG body/window/wheel details. Source-prop stipple/LOD comparison is therefore **not exercised** in this attempt; do not interpret placeholder distance behavior as source LOD evidence. Screenshot source/copy hashes match; full names and hashes are in `session_prototype01/screenshots.local.json`.

## Serialization investigation — evidence-ranked hypotheses

The static converter preserved the complete parsed source XML tree except seven approved identity/reference attributes. Its serializer also changed lexical XML namespace syntax; the static verifier explicitly allowed namespace serialization normalization. That guarantee was insufficient to establish native import compatibility.

| Hypothesis | Evidence and rank | Limit |
|---|---|---|
| Native importer rejects the generated prefixed namespace spelling | **Leading candidate:** both generated files use `<ns0:COLLADA xmlns:ns0="…">` and prefix every element; successful source DAEs use default-namespace `<COLLADA xmlns="…">`. Both generated shapes fail at XML import, before intended slots are observed. | Native parser implementation/cause not established; valid namespace-equivalent XML in Python does not prove BeamNG accepts both spellings. No controlled corrected runtime test exists. |
| XML declaration quote style or removed unused xmlns:xsi declaration | **Weaker:** original uses double quotes and includes unused xmlns:xsi; serializer uses single quotes and omits that unused declaration. | Installed spawn_arrow.DAE itself has a single-quoted declaration/default namespace/no xsi. This makes these weaker leads, not proof of target parser behavior. Neither file has a BOM. |
| Identity lengths or another native derivative-import restriction | **Unknown:** generated names are longer; native shape internals were not inspected. | No length-limit/error evidence. Material objects with these names register successfully, which does not prove COLLADA IDs accept them. |
| Corrupted copy, modified sources, missing original ZIP, or material load order | **Not supported by current evidence:** staged/package/source hashes match; all generated shape payloads are present; no external DAE image dependency; independent definitions/DDS paths resolve. | Native shape import is failing first. Do not reintroduce original source ZIPs or loading-order workarounds to conceal it. |

Independent review: `reports/p22_canonical_runtime_review/independent_qa.md`. No namespace behavior, historical crash cause, graphics API defect or material-isolation success is asserted as proven.

## Diagnostics, preservation and reproducibility

Raw log **69,680 bytes**, SHA-256 **`97389a77e6f31ee7d0095ab76721b569ba81f3ea68adc28c606759f9d415a050`**, matches current/frozen bytes. Log counts **21 E /4 W**. Sixteen error lines are the four repeated shape-load failure chains. Five error lines concern the absent auto-requested `_preview.png` selector thumbnail. That is a separate generated-level packaging omission, not evidence of the DAE parse cause. The previous declared-reference closure did not include this engine-convention image request; future packaging checks must make that limitation explicit. Warnings cover swapchain extent, selector spawn signature, license-plate fallback and inactive achievements. No Material Editor or new native crash is observed, and no shutdown allocation error is inferred.

**19 evidence/integrity checks pass** in `reports/p22_canonical_runtime_review/verification.local.json`; the status expressly remains runtime **Failed**. All13 original source hashes/sizes/mtimes, 992 retained completed-history/profile fingerprints, 82 toolchain/build fingerprints and 21 installed fingerprints match. All35 protected contents/sizes and registry match; only the allowed identical-byte global version-INI timestamp bookkeeping occurred. Six source/copy screenshot pairs match. The successful Bootstrap raw log and its pre-staging copy remain intact. Fresh discovery shows no BeamNG process. The pinned static build still verifies; its153-test preparation result is retained and not relabelled as runtime success. No code changed, so no unnecessary full-suite rerun is claimed.

```powershell
python reports/p22_canonical_runtime_review/verify_session.py
python tools/p22_import.py verify build/p22_canonical/prototype02
```

The first command verifies frozen failure evidence and integrity; the second checks source-to-generated static preservation. Neither launches BeamNG, retries the failed test or establishes native compatibility. Session logs, summaries, screenshots, snapshots and failed package are retained unchanged.

## Proposed smallest next investigation

Prepare a new identity-only converter revision that retains the source default namespace and avoids unnecessary lexical XML changes, while preserving the exact seven intended attribute changes and all protected source values. Add actual-source lexical serialization checks alongside the existing structural/numerical checks. Rebuild into a new ignored output and independently compare it; never overwrite the failed package/profile or weaken the preservation verifier. Keep the intended material/texture/placement data unchanged to isolate the import variable. The missing selector preview is a separate packaging issue requiring an explicitly recorded project-authored image/convention fix, not a material workaround.

Only after concrete new candidate verification should a separately approved minimal native import test be proposed. Do not retry this package, reopen the editor, change renderer, add diagnostic tint, mount source ZIPs or proceed to roads/full stages/connectors. Even a corrected successful shape import would still need source-equivalent appearance and effective-binding evidence. **Stop: current runtime authorization is exhausted.**
