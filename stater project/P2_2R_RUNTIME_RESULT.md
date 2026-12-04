# P2.2R runtime result — native COLLADA import Passed

2026-11-08, Europe/Paris. **COLLADA import: Passed. Material registration: Passed. Effective material isolation: Unknown.** The unmodified source-control mesh and both identity-only derivatives loaded in the same isolated level on BeamNG0.40.5/D3D12. The source-preserving converter resolves the observed import failure for these two pilot meshes. This is not full prototype acceptance: intermediate-view stippling remains unexplained and exact per-draw material identity was not observed. Both authorized starts are consumed/disabled; no further staging or launch is authorized.

## Verified runtime — native loading

Native Comparison session **2026-11-08 18:23:22–18:25:33 CET**, PID14084, exit0, no failure or collection errors. The exact pinned executable/Bin64 CWD/argv, build302427, D3D12, expected `C:\Users\WypSteur\BeamNG_P22R\carg01\current`, inactive Steam/cloud and disabled command listener are verified. The new level loaded once at approximately43.282s and ended normally at129.081s. Fresh discovery shows no BeamNG process.

Only generated **japan_p22_canonical.zip**, SHA-256 **`8f1a27321d2585d6f9b5fb97cb6b091ba7fea93932d1d7cb2ce3db10a5043aa0`**, is staged/active. No original stage ZIP is mounted as a mod. The package includes no CDAE; the fresh comparison uses the packaged DAE assets and game-created isolated data.

All six `P22R_CONSUMER` records at48.803s report actual intended shape paths and complete native target/material queries, with no inspection error:

| Mesh / instances | Native target | Outcome |
|---|---|---|
| Unmodified Akina source copy, original-flags and visibility instances | MI_Comn_car_A_00 | Real source shape present; source-control definition reported |
| Corrected Akina derivative, original-flags and visibility instances | NSJT_MATERIAL_03cee2451c279c5fbdb09450985e351c3c945299654e1694b8006fdf5da7f7ab | Real derivative present; intended canonical definition reported |
| Corrected Akagi derivative, original-flags and visibility instances | NSJT_MATERIAL_9428bf72070e82779ee0daac714d9452dd78ec5f1c4e3902aa12adf9978a18f9 | Real derivative present; intended canonical definition reported |

There is **no Collada Shape error, failed shape-load message, NoMesh consumer or NO-MATERIAL mapping error**. Seven reviewed screenshots corroborate real textured van geometry in all six positions. This distinguishes native model import from the previous exit0/NoMesh failure. Original collision/decal settings remain None; the fixture floor supports the entry pickup. No source road contact, collision, ground model or full-stage compatibility was tested here.

## Verified runtime — independent registered definitions

Three complete `P22R_DEFINITION` records and the consumer-associated material queries report the expected distinct files/names/mapTo:

- Akina canonical definition: original four maps including opacity.
- Akagi canonical definition: original three maps; opacity empty in every inspected layer.
- Test-only unmodified-source control: original MI_Comn_car_A_00 identity, Akina-equivalent properties and canonical texture references.

All definitions are non-auto-generated and retain their expected provenance. All11 nonempty compiled DDS occurrences exist across these three definitions; the package contains the same four byte-identical source DDS payloads. No registered field hybrid or fallback material is observed. The canonical registry, derivative material files and DDS payloads still match the failed baseline exactly.

These records establish **material registration**, source-equivalent fields and target/path consistency. They are not direct proof of exact per-draw Material identity. The original Akina opacity DDS is uniformly white and the common texture payloads are identical, so source-equivalent natural appearance cannot distinguish all intended bindings. No renderer-facing identity capture, Material Editor focus, diagnostic tint or shader discriminator was used. **Effective isolation remains Unknown.**

## Observed — appearance and remaining stippling

All seven captures are1280×720. Source/copy hashes and full filenames are retained in `reports/p22r_runtime01/session_comparison01/screenshots.local.json`:

| Capture CET | Observed result |
|---|---|
|18:24:32|Close view: six textured vans, recognizable body/window/wheel detail, no pink NoMesh placeholders |
|18:24:37|Receding view: several props exhibit stippling while others remain solid |
|18:24:39|Intermediate view: stippling affects multiple props/groups |
|18:24:43|Farther view: smaller props appear simplified/solid from this frame |
|18:24:50|Most distant frame: six small shapes/shadows still visible; insufficient texture detail for equivalence claims |
|18:25:00|Return intermediate view: stippling recurs |
|18:25:04|Return close view: all six vans show solid textured bodies again |

Independent QA identifies the effect across the unchanged-source control and derivatives using the known three-column layout. This weakens attributing it specifically to the seven identity edits. Actual camera coordinates, distances, FOV and active native detail IDs were not recorded, so do not invent thresholds or establish an LOD/opacity/renderer cause. The earlier original-source order_ab fixture also showed a stippled appearance. The current observations support a separate bounded source/native detail investigation; no source LOD, opacity, geometry, graphics API or material workaround was applied. Source-equivalent visual behavior at every detail range is not accepted as proven.

## What this resolves and what remains unknown

| Gate | Verdict / limit |
|---|---|
| Relocated unmodified source DAE loads without original ZIP | **Passed** for the Akina control in this fixture |
| Both corrected derivatives load with visible model details | **Passed**, no XML/shape/NoMesh failure |
| Corrected long material/effect identities accepted during import | **Passed** within these two derivatives; no arbitrary-identifier guarantee |
| Source preservation | Static seven-span/tree/numeric guarantee retained; no native vertex-buffer equality measurement |
| Independent source-equivalent material registration | **Passed**, all expected provenance/maps and omissions |
| Exact effective draw bindings | **Unknown** |
| Complete visual equivalence/absence of unexplained artifacts | **Not established**, intermediate stippling remains |
| Source collision/physical equivalence/full stages/all12 | **Not tested** |

The combined source-preserving serialization correction works for these assets and native context. It does **not** prove that ns0 prefixes alone caused the old rejection: declaration quotation, unused namespace declaration and empty-element spelling were also restored together. No extra prefix-only native retry is needed merely to label one lexical cause. Preserve the stricter byte-preserving policy for future supported imports. The shared pre-existing empty-library_images XSD error remains; native acceptance is not strict schema-conformance proof.

## Diagnostics and integrity

Frozen/current raw log: **87,171bytes**, SHA-256 **`438dceed5c8b83ab94126831a4b0900df62c75f306d5987ad5cc4e215946ccad`**. Counts **14 E /16 W**:

- Seven E lines concern the already documented missing automatic `_preview.png` selector image.
- Seven E lines are D3D12MA unfreed-allocation diagnostics at131.032s, **after** normal level end at129.081s. Similar late allocator output exists in earlier baselines; counts/allocations differ. No crash occurred, and no map-specific cause or harmlessness is established.
- Warnings include eight slow-extension entries, three selector signature entries, swapchain extent, plate fallback, inactive achievements and two live transient-render-target warnings. Preserve the latter as renderer diagnostics, not a cause assigned to the models without evidence. No FPS/RAM/VRAM/load-time benchmark is inferred.

**24 evidence/integrity checks pass** in `reports/p22r_comparison_review/verification.local.json`. All13 source archive hashes/sizes/mtimes,1375 retained failed/completed history/profile/build fingerprints,90 current tool/test/config/build pins and21 installed fingerprints match. All35 protected contents/sizes and registry observations match; only permitted identical-byte version-INI timestamp bookkeeping occurred. Seven screenshot source/copy hashes match. The successful Bootstrap log and pre-staging copy remain intact. The failed v1 package, registry records, derivative bytes and runtime evidence are retained unchanged. No pipeline code changed during this review, so the earlier174-test static result is retained without an unnecessary full-suite rerun.

Independent review: `reports/p22r_comparison_review/independent_qa.md`. Reproducible checks:

```powershell
python reports/p22r_comparison_review/verify_session.py
python tools/p22r_import.py verify build/p22r/release01
```

The first checks actual frozen runtime evidence/integrity and retains the split verdicts; the second verifies source-to-generated static preservation. Neither launches/stages or proves effective isolation by itself.

## Next bounded milestone; stop

Recommend completing canonical carG binding evidence with one separately scoped, supported renderer-facing method, while retaining the source-equivalent acceptance fixture. If a labelled diagnostic-only material discriminator is needed, prepare/review it as an additional test rather than silently altering this package or substituting it for preservation acceptance. Pair that investigation with controlled source-copy/derivative close/intermediate/return views and native detail evidence only where a supported inspection method exists. Do not infer a stipple fix or modify source opacity/LOD.

After bounded material/visual acceptance, continue the agreed sequence: canonical road/marking import, native collision/ground verification, complete Akina importer, complete Akagi coexistence, then gradual all12stage expansion and physically continuous connectors. No road/full-stage/connector work is implemented here. The final architecture remains one independently authored self-contained level with uninterrupted driving.

**Both runtime budgets are0 and authorization false. Stop after this review.**
