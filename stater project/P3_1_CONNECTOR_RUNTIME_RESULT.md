# P3.1 — Connector runtime result, 19 November 2026

**Verdict: Failed — visible usable connector and continuous crossing.** The native process exited 0, but the user reports no road visible and traversal impossible. All three screenshots show the vehicle over a blank surface/void with some original scenery visible. These images do not establish whether collision is absent.

Frozen session: `reports/p31_runtime01/session_crossing01/`. One mission: `/levels/not_so_japan_toge/main.level.json`. Loading: 56.429 seconds. Stock configuration recorded: `vehicles/vivace/ardente_S_410Q_DCT.pc`.

Both generated DAEs reached the importer and both objects have bounds. Nevertheless, the engine explicitly reports:

- `engine::SceneStaticManager::_rebuildNodes| Shape with invalid detail levels: .../deck.dae`
- `engine::SceneStaticManager::_rebuildNodes| Shape with invalid detail levels: .../viaduct_support.dae`

Log SHA-256: `aabaf120cea55d5e7960bb1f6696d00641ee745a33981070178ee01ebc38d739`. Its 275 error-severity lines comprise these two errors and 273 shutdown D3D12MA records. The latter do not establish a project-specific memory leak.

Both Lua commands executed. The start marker checked object presence, paths, owner counts and material registration. It did not check valid native details, appearance, tire support or traversal. The frozen collector missed the invalid-detail pattern; `TestFailures: []` is not acceptance. Derived review: `reports/p31_crossing_review01/review.local.json`. Original reports, logs, screenshots, package and consumed plan remain unchanged.

| Check | Disposition |
|---|---|
| Isolation / native exit | Observed, exit 0 |
| One mission / stock configuration | Observed |
| Two generated imports and bounds | Observed; insufficient for rendering acceptance |
| Valid native detail levels | Failed for both shapes |
| Usable visible road | Failed, screenshots and user report |
| Continuous crossing | Failed / not completed |
| Tire support along connector and both seams | Unknown |
| Effective generated draw bindings | Unknown; three definitions register |
| Shell-exclusion visual acceptance | Unknown |
| Numerical physical equivalence | Unknown |
| Integrity closure | 13 archives, 22,550 retained files and protected bytes verified |

The field readback `isRenderEnabled: false` alone is inconclusive: prior P2.5R evidence reports false for all 11 investigated source objects, including nine not hidden. Method versus field semantics are not established here. No speculative visibility/material/renderer changes are applied.

Both starts are consumed; the game is closed. No retry, staging or launch is authorized. See `P3_1_LOD_FIX.md`.
