# P3.1S — First continuous Akina–Akagi crossing accepted

**Passed within the bounded native and human-observed scope, 20 November 2026.** The user confirms: “Traversée complète, route visible et conduite normale”, in response to the question covering the specified stock car, no F7/teleport, both supported joints and ordinary steering/braking. Complete Akina and Akagi remain inside one self-contained `not_so_japan_toge` mission. This is the first accepted traversal of the generated 4.871 km technical connector, not approval of a final artistic layout or exact numerical physics.

## Frozen evidence

- Session: `D:\NotSoJapanToge_RuntimeEvidence\p31s_runtime01\session_crossing01`.
- Coordinator result and human record: `D:\NotSoJapanToge_RuntimeEvidence\p31s_runtime01\review_crossing01\result.local.json`.
- Independent native review: `reports/p31s_qa01/crossing_review.local.json`, 26/26 checks Passed.
- Separate human-acceptance addendum: `reports/p31s_qa01/crossing_human_acceptance.local.json`. The earlier machine-only report remains unchanged.
- Package: `build/p31_lod_fix/release01/not_so_japan_toge.zip`, SHA-256 `77fd6c91836803652e8bdb70140bb14896c12e0c1f79af3785c39beeac1d5de3`, 578,086,629 bytes; unchanged from the reviewed repair.

## Evidence classifications

| Check | Result and evidence |
|---|---|
| Native load/exit | Verified: BeamNG0.40.6 build312033/D3D12, expected D: isolated userpath, exit0, no wrapper/collection/test failure. |
| One authored world | Verified: one level load; start/final observations identify `/levels/not_so_japan_toge/main.level.json`. One Forest and two TerrainBlocks observed. |
| Self-containment | Verified: only generated `not_so_japan_toge.zip` and mod database active; original stage ZIPs absent. Staged package/helper match their source hashes. |
| Connector objects | Observed: expected DAE paths, source-derived positions/bounds, deck `Visible Mesh Final`, support `None`; no invalid-detail, NoMesh or native cache-write failure. |
| Materials/ground fields | Observed: three project definitions registered from the generated material file; asphalt `ASPHALT_OLD`, earth `DIRT`, concrete `CONCRETE`. These fields do not measure tire-ground selection or friction. |
| Vehicle | Observed: `vivace`, `vehicles/vivace/ardente_S_410Q_DCT.pc`, same vehicleID22177 at start/final; matches the prescribed stock selection. |
| Visible roadway and full traversal | Human-observed Passed: complete Akina→connector→Akagi crossing, normal contact/steering/braking, without F7 or teleportation. Two logged positions alone would not prove continuity. |
| Source/retention/protected state | Verified by collector and reviewed: 13 original archives, 25,511 retained records, 46-file protected contents/registry; only permitted identical-byte global INI timestamp bookkeeping. |
| Photographic comparison | Unknown: zero screenshots collected. No independent image-based seam, texture or support-structure acceptance. |

The start vehicle position is `[1798.9382324219,1986.244140625,665.22668457031]`; final is `[6671.1010742188,1700.6499023438,450.58013916016]`. These are native world-position observations, not a recorded trajectory.

## Preserved diagnostic discrepancy

Both generated objects report `isRenderEnabled="false"` and native method `false`, with `hidden="0"`, at start/final, despite their generated scene expectation of `true`. The user nevertheless reports a visible roadway and successful crossing. Preserve both facts. The meaning/cause of this readback discrepancy remains Unknown; do not treat registration markers as proof of rendering, silently mutate visibility, or reject human observations solely from this field. The support structure's actual appearance remains unverified. No additional start is justified solely to repeat this successful traversal.

## Runtime health and measurements

The engine reports **33.094 seconds** for level load including player/fade; the earlier `Level loaded` marker occurs before those final phases. Whole-process sampling recorded281 samples, maximum working set **4,149,694,464 bytes (3.865 GiB)** and private bytes **6,478,249,984 bytes (6.033 GiB)**, without sample-read errors. These are one-session observations, not a controlled benchmark, stage-specific resource cost or VRAM/FPS measurement.

All263 error-severity lines are D3D12MA `UNFREED ALLOCATION` shutdown diagnostics; no other error-severity lines were observed. Sixty-two transient-render warnings are also retained. Neither count establishes a project-specific memory leak. Source/native appearance, forest completeness, unvisited barriers/route regions, numerical physical equivalence, optional source behavior, VRAM/frame time and native shell-exclusion appearance remain outside this acceptance.

## Closure and next engineering scope

Both P3.1S starts are consumed, approvals false and budgets zero. No retry, additional runtime start, third-stage import or artistic redesign is authorized. Original archives, accepted canonical assets, registry, completed profiles and earlier failures remain preserved. No source conversion or world rebuild was needed for this session.

The next useful milestone is to make this accepted connector a reusable regression baseline for the automated port/route/junction/overlay workflow. Investigate the render-readback contract first through installed code/documentation, retaining separate registration, visual and physical acceptance. Extend the reusable system under a new bounded scope; background polish should be combined with a later meaningful runtime gate rather than another redundant visual-only session. All twelve regions must ultimately inhabit this same world, with physically drivable connections and no regional mission switching or teleportation.
