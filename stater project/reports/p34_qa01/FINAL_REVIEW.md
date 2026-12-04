# P3.4 independent fixture and native-guard review

2026-11-25. **Passed within static diagnostic preparation scope. No remaining blocking finding in the reviewed fixture/wrapper.** No native behavior is accepted by this review. The rotated complete-world release remains Blocked. No game was staged or launched, no runtime profile created or modified, and no source archive, installation file, accepted package or historical report was changed by this review.

## Reviewed final fixture

`D:\NotSoJapanToge_Geodata\p34\fixture03\nsjt_p34_terrain.zip`, 119,636 bytes, SHA-256 `a21106817e6729684eff288b0fb211553fd8b3c8dce8d53731ba1756284d5bfa`.

The earlier fixture02 received 104 independent actual-artifact checks plus 40 actual dependency checks. Fixture03 differs from it in exactly one ZIP member and one record field: SpawnSphere.position moves the vehicle spawn about100m away from the interior ray. All other package payloads, contract, input manifest and accepted source payload hashes are unchanged. Independent minimum XY distance from spawn to any of the16 probes is99.9999821m. A fresh three-file fixture03 rebuild is byte-identical. This small delta preserves the earlier checks rather than relabeling a broad repeat as new evidence.

Verified from actual package bytes and original records:

- Four TerrainBlocks have independently recomposed exact source XYZ/matrices at the selected P3.3 yaw poses and separate yaw0 reference poses. Source small matrix deviations, squareSize/maxHeight and omission of scale are preserved. The16 point membership predictions are independently reproduced, with no other terrain at any ray XY. Flat single-layer material/height orientation remains explicitly Unknown.
- Terrain/material/texture payloads equal their accepted archive members. Akina terrain equals the complete original .ter bytes. Akagi retains the accepted material-name derivative; its original height/layer binary prefix is exact. The two actual TerrainMaterial internal names are distinct and resolve without the original ASPHALT collision.
- Two selected TSStatic consumers retain source omitted position/rotation and other relevant source fields with byte-identical accepted resource closure. Actual DAE material symbols, instance targets, Material names/mapTo, XML IDs/internal references and textures resolve.
- Two SFXEmitters and one SFXSpace retain the qualified source transform omissions. Their disclosed diagnostic derivatives have no file/track/ambience resource bindings or audio payloads; emitters explicitly disable playOnAdd and retain volume0. No source audio behavior equivalence is claimed.
- The scene has unique names/IDs and the intended exact class counts, no ground/support plane, forest, roads or source controllers. The sole packaged Lua file is the tiny inert project-owned mainLevel.lua. Scene and material paths close inside the ZIP using the accepted cooked-texture convention.

## Native wrapper and logger review

Reviewed `tools/p34_fixture.py`, `tools/p34_runtime.py`, `tools/p34_native.ps1`, `tools/nsjtP34Terrain.lua` and the two P3.4 test files. Exact reviewed hashes are retained in `reviewed_code_hashes.local.json`. PowerShell parser validation passed. Six P3.4 tests pass independently, zero skips, final1.392s; see `tests_fixture03.txt`.

Two initial guard findings were fixed during review:

1. Capacity JSON could report passed:false with successful CLI exit, while the wrapper checked only exit status. Capacity now raises; an independent zero-free-bytes CLI negative invocation confirms rejection.
2. Initial scope checks omitted mods/db/package destination descendant aliases. Scope now applies assert_plain to those paths, logger destination and screenshots, including ancestors. Thus the inherited reparse check runs before native staging.

The final wrapper requires nonadministrator native PowerShell, no existing BeamNG process, explicit Approved switch and exact recorded one-start approval. Immutable scope and code/input/package hashes, protected-state comparison, disk reserves, fresh profile/session paths and empty bootstrap mods are checked. Authorization is consumed before the attempt; failure is retained without retry. Diagnostic requires a separately reviewed successful bootstrap and actual current/frozen log hashes. There is no automatic next launch. The manual logger performs one capture, reports unsupported getter calls as Unknown, observes named terrain direct queries/transforms/bounds/materials, and treats static rays as distance-only with object/ground association Unknown. Four explicit view calls only move the camera. Measurements/collection completeness are never automatic native acceptance.

The reviewed prepare function also requires this independent Passed review and exact tool hashes before writing plan evidence. Historical protected-state drift is reported separately without attribution/restoration. `final_review.local.json` records all four tool and two test hashes and the exact fixture03 hash. The final runtime plan has not been prepared or independently inspected by this review; root preparation must retain unauthorized flags/budgets0 until exact user approval. Review that concrete plan, capacities and protected baseline before requesting the two conditional starts. This report grants no staging/launch approval.

## Retained evidence and limits

`artifact_checks.local.json`, `dependency_checks.local.json`, `fixture03_addendum.local.json`, `capacity_final_negative.local.json`, `tests.txt`, `tests_fixture03.txt`, the three independent check scripts and both fresh repeat directories are retained here. Scripts were run with approved `D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe -B`. Only `reports/p34_qa01` was written by the independent reviewer.

Terrain yaw rendering, direct sampling, collision, bounds, actual material binding and omitted native class defaults remain Unknown until the exact approved native diagnostic is observed and reviewed. Uniform source layer/height orientation, ground/tire physics, transformed complete-world integration, performance and artistic acceptance remain outside this static pass. Source archives remain local-only/rights restricted; self-contained technical packaging is not redistribution permission.
