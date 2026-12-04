# P3.5R2 — Independent precheck contracts

2026-11-28. Schema `nsjt-p35r2-integrated-contract/1`; no geometry release change.

## New implementation

- `tools/p35r2_contract.py`: source/evidence-bound receipt and deterministic contract; exact-anchor replay.
- `tools/nsjtP35R2Integrated.lua`: new native helper; bounded source/world snapshot, independent ray groups, continuous-driving evidence and four associated camera views.
- `tools/p35r2_collect.py`: independent offline interpretation of observations, receipts, actual copied image hashes and exit; no native game start.
- `tools/p35r2_runtime.py` and `tools/p35r2_native.ps1`: new isolated context, exact asset/toolchain pins, separate approvals/budgets, reviewed Bootstrap and guarded staging/collection.

No consumed P35RI/P35RR execution module is imported or invoked. Proven source routines are copied into the new version where appropriate; common low-level profile/log/hash/space utilities remain shared. Old execution files are evidence, never patched or used to retry a consumed session.

Artifacts: `D:\NotSoJapanToge_Geodata\p35r2\protocol01\contract.json` and `evidence_receipt.json`. Only contract/helper are staged beside the unchanged world ZIP; receipt verification occurs offline and its exact identity is bound into the native contract.

## A — Source/world hard gate

Retain all2,410required consumers and2,384source/plane native basis expectations, positions, scales, shapes/collision fields,134material registrations and physical-field expectations, one Forest, zero active TerrainBlocks/GroundPlanes under approved Option B,69,337native Forest placements,35types and six source-qualified effective Forest witnesses. Expected bases are recomputed from original native columns and yaw, not solely from generated scene matrices.

One authored mission, exact unchanged package/executable and source/protected/frozen integrity are enforced by the wrapper/collector as well as the helper's bounded context. Wrong ownership, source basis, missing/ambiguous Forest item or resource mismatch remains a hard STOP.

## B — Finite planar geometry hard gate

Twenty exact ten-metre segments, each queried using installed `castRay(from,to,false,false)` and `castRay(from,to,false,true)`. Keep both methods distinct. Require exact method arguments and segment identity; finite expected hit/no-hit, actual positive point/elevation within0.03m and upward normal within0.003component, plus on-segment validation. Seven positive and thirteen negative controls include both source planes and the isolated positive deck.

No returned consumer identity is invented. These measurements establish bounded query/geometry consistency, not the physical surface selected by a tire.

## C — Physics behavior hard gate

Query all twenty segments using `castRayStatic(start, normalized_direction, 10)`. Require every frozen expected hit/miss and distance within0.03m, finite/bounded values, correct segment/direction/API arguments and inferred hit elevation. Only the four individually enumerated receipt entries receive `observed_z0_query_behavior`. Their real hits remain in the log and in a distinct classified result; all other entries remain `ordinary_finite_match`.

Any deviation, missing control, changed classification, unavailable native method or nonfinite value stops. No blanket condition such as “ignore z0” is allowed. The physical method is not replaced by the gameengine methods; their purposes and results are kept separate.

## D — Driving and views

Only after all three independently checked groups pass and the specified stock vehicle is verified does the helper emit `P35R2_START_PASSED`. Eleven ordered progression checkpoints, stable vehicle/configuration, mission identity, motion samples, explicit reset events and large-jump checks protect continuous-crossing evidence. They do not establish grip/friction numerically.

After arrival at Himeyuri Parking, four views use delayed effective camera readback with three stable frames, bounded FOV and source-qualified view targets. Contract order is `akagi_whole`, `akagi_edge`, `akina_whole`, `akina_edge`; helper, collector and printed instructions agree. Each requires a new successful native full/color screenshot job, a newly saved file and bounded position/forward/FOV readback before `P35R2_IMAGE_RECORDED`. File/job identity, bytes and pose are checked against actual copied evidence. Next view/resume remains blocked until image association completes. No screenshot, publication, vehicle movement or editor action is initiated by the helper.

The camera return command must execute exactly once after all four views and before finish. Installed `commands.setGameCamera()` switches camera context; the helper does not independently read back delayed active-camera ownership. Screenshot association does not prove unchanged roll or exact FOV, only the specified position, forward direction and FOV bounds. Native job-ID reuse across screenshot runs has not been observed; collector deduplication fails closed if it occurs.

The collector requires retained vehicle samples, independently recomputes the helper's position-jump heuristic, ties every checkpoint to its immediately preceding sample, verifies stock identity/configuration and both original parking regions, and rejects views before arrival. Samples are nominally emitted each second of real time; no maximum telemetry gap is enforced. These are continuity checks, not exhaustive proof against all discontinuities or a contact sensor. `P35R2_CAPTURE_COMPLETE` means automated protocol completion only. The human must separately report road visibility, support/steering/braking, impacts, both seams, stage/vegetation preservation, holes/voids, rural driving feel and landscape continuity.

## Separate final verdicts

Keep source transformations, finite geometry/query, observed physics pattern, planar visual appearance, planar wheel contact/friction, continuous route traversal and landscape completeness separate. Automated success leaves human driving/visual acceptance pending. Remote finite planes are never declared wheel-tested from road traversal or aerial images.

Missing/unassociated images, failed collection, abnormal exit, stale/substituted receipt or any genuine source/geometry/physical-query mismatch fails its relevant gate. Historical STOP remains stopped and all old budgets remain consumed.
