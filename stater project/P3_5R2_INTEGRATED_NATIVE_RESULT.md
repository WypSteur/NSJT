# P3.5R2 — Integrated driving evidence and interrupted capture protocol

2026-11-30. **Both starts consumed. Native exit 0; complete automated protocol remains Failed/Stopped. No retry or new start authorized.**

The useful result is retained: all eleven ordered route checkpoints precede the user-triggered vehicle reset, and the user confirms normal support, both seams, steering and braking. This is bounded progression/contact evidence; it does not rewrite the failed collector result or complete the four missing planar views.

## Session and immutable assets

Session: `D:\NotSoJapanToge_RuntimeEvidence\p35r2_runtime01\session_integrated01`.

Profile: `D:\NotSoJapanToge_Runtime\rural_r2_01\current`. BeamNG 0.40.6.0.312033 / D3D12, expected native Bin64 executable/CWD and suppression flags. Exactly one mission loaded: `/levels/not_so_japan_toge/main.level.json`. Only the generated world ZIP was active; no original source ZIP dependency.

The unchanged ZIP retains SHA-256 `73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d`. Staged ZIP, new helper and contract hashes still match their reviewed pins. Sources, accepted baseline/registry, historical evidence and code pins pass. Native log SHA-256: `02c755f487b8ad592b2c73fe5c7643942a930be686acfefe7d3a46b28e98d925`.

## Evidence and separate verdicts

| Item | Result | Scope / limit |
| --- | --- | --- |
| Load / exit / isolation | Verified, exit 0 | One authored mission, exact isolated userpath/version/D3D12 and native flags |
| Source/world precheck | PassedAutomatedEvidence | 2,410 consumers, 2,384 source/plane bases, 134 materials, one Forest, 69,337 native placements, 35 types and six effective Forest witnesses |
| Finite geometry | 40/40 expected observations | Both installed gameengine modes, actual query arguments/points/normals; not tire contact |
| Physics pattern | 20/20 frozen expectations | Exactly four named Z=0 differences retained as `observed_z0_query_behavior`; cause remains Unknown |
| Ordered route progression | Verified before reset | Eleven checkpoints, same stock vehicle/configuration and 263 retained samples; not exhaustive continuous contact telemetry |
| Human basic driving/contact | Confirmed functional | User reports normal road/two-seam support, steering and braking; attributes accident to own parking-entry driving |
| Complete automated protocol | **Failed / interrupted** | Reset hard STOP, no final summary/vehicle, no required four views or capture-complete marker |
| Four planar visual views | Not captured | Ten incidental driving screenshots cannot substitute for prescribed effective-camera views |
| Remote planar wheel contact / exact friction | Not tested / Unknown | The driven mountain/connector road is distinct from the remote flat planes |
| Complete visual/landscape acceptance | Open | Visible provisional corridor, exposed edges/voids and incomplete landscape blending |

## Reset chronology and preserved progression

The helper emitted `P35R2_START_PASSED` after all three separate gates. It recorded the original Akina Parking checkpoint at elapsed 1.001 s and Akagi Himeyuri arrival checkpoint at elapsed **259.324 s**, before the reset. Himeyuri's recorded position is 49.3305 m from its 60 m checkpoint center; it proves entry into the arrival region, not successful parking.

The final pre-reset sample is at elapsed 263.327 s. All 263 samples retain stock `vivace` / `vehicles/vivace/ardente_S_410Q_DCT.pc`, vehicle ID 22195. Independently checked timing, checkpoint/sample correspondence, radii and the declared position-jump heuristic show no mismatch before STOP. Maximum observed sample gap is 1.024628 s. These checks do not prove every wheel remained in contact at every instant.

First STOP: `Test vehicle reset; no continuous-driving acceptance`. The two later view commands correctly refuse an already stopped gate. The user reported pressing Inser after a vehicle accident, then clarified that support, both seams, steering and braking were functional and the accident was their own driving error entering a parking area. That is a human report of cause, not an instrumented accident reconstruction. No evidence here establishes a map defect as the cause.

The frozen collector completed normally and returned its expected Failed result with 25 diagnostic failures: STOP, absent final records and absent camera/capture evidence. Wrapper `CollectionErrors` is empty and the native process exited 0. This is an interrupted test protocol, not an observed game crash or a collector implementation crash. Its result, logs and start budgets were not patched or reinterpreted as a complete pass.

## Screenshots reviewed

All ten copied Ctrl+P images were visually inspected and source/copy hashes verified. They show the actual car on the grey technical connector, brown corridor surfaces and subsequent textured Akagi road/vegetation. Images include `12-18-18`, `12-19-16`, `12-20-54`, `12-21-19`, `12-21-30` and `12-21-36`; full paths/hashes remain in `session_integrated01/screenshots.local.json`.

Visible limitations include plain provisional road/ground appearance, faceted corridor edges, exposed landscape boundaries and sky/void around portions of the scene. Their precise object attribution and production treatment are not established. No arbitrary mesh, terrain, shader, vegetation or background change was made. The last two screenshots provide local Akagi scenery evidence; they are not exhaustive stage/Forest preservation evidence, views of Akina Parking, or the prescribed four plane inspections.

## Runtime health and measurements

Log loading interval: **30.784 s** between the actual Level loading and Level loaded timestamps. It excludes later resource/impostor warmup. Across 563 process-memory samples, maximum working set was **3.937 GiB** and maximum private bytes **6.044 GiB**. These are single-session sampled maxima, not controlled performance comparisons or VRAM measurements. FPS/frame-time/VRAM remain unmeasured.

No recognized NoMesh, invalid-detail, COLLADA/XML import or missing scene-child failure was found by the retained checks. Six scene-octree error lines concern `BeamNGSpecialSpotlight` and explicitly report `Octree fixed` / `Render octree fixed`; cause and user-visible effect are Unknown. Retain 62 transient-pool warning records and 264 D3D12MA shutdown unfreed-allocation records. Counts alone do not prove a project-specific memory leak, collision failure or crash.

## Integrity and independent review

Coordinator review: `D:\NotSoJapanToge_RuntimeEvidence\p35r2_runtime01\review_stop01\review.json`, SHA-256 `f8c784b5746a1eb438da709da16ffd86b5fc875abf429ef5d3d7fe8812f81ae0`. Sources/accepted resources, exact staged inputs and 67 protected files pass reviewed-Bootstrap→before→after→current comparisons; only the permitted identical-byte INI timestamp exception applies. Session/image fingerprints preserve the actual output.

Independent native replay: `D:\NotSoJapanToge_Geodata\p35r2\native_partial_review01\result.json`, SHA-256 `47cf1ae437d21c794387a31390d129f1db6e57c3a8103b464b573cc7e31eaa95`. It independently reproduces the exact frozen collector failures and verifies the successful three prechecks and bounded pre-reset sample/checkpoint sequence. No frozen tool, evidence or runtime profile was edited by that review.

`review_stop01/human_confirmation_exact.local.json` retains the exact later user reply. `review_input_addendum.json` documents that the mutable plan hash in the review was captured before a status-only update; the original hash is retained and the reconstructed prior-state JSON is explicitly semantic, not a byte-identical restoration. Frozen session logs/results, scope, approvals and consumed budgets are unchanged.

No new production/test implementation was necessary; the existing collector's fail-closed branch operated as designed. No additional game start, staging, rebuild or cleanup occurred during review.

## Next action

Preserve the functional pre-reset route evidence and the human driving confirmation. Do not require another full 7.5 km crossing solely to recover the four missing camera images. If planar visual closure remains necessary, prepare a separately reviewed, minimal camera-only successor scope using the same unchanged world, explicit saved-image evidence and renewed authorization; it must not modify or replay this consumed gate. No such new scope is authorized here.

Landscape polish, remote planar contact/friction, optional source behavior, unvisited stage areas and broader physical equivalence remain separate open work. This phase does not authorize geometry changes or another stage import.
