# P3.4 — Native terrain/default diagnostic result

2026-11-25. **Partial evidence acquired; rotated-world release remains BLOCKED.** Both approved starts are consumed. No further start or staging is authorized. The accepted P3.1S world/crossing is unaffected.

## What the tester saw

The user reported « il y avait rien ». All four supplied session screenshots were inspected. Each shows a flat gray/brown textured plane, a horizon and a dark triangular edge, rather than the intended overhead footprint comparison. This small fixture deliberately contained no imported stage scenery, forest or roads. That explains the lack of a playable environment, but does not excuse the inadequate diagnostic views.

The logger requested four camera poses and logged their requested quaternions; it did not read back the effective camera orientation. Installed `commands.setFreeCamera` selects/seeds/resets the camera; `core_camera.setPosRot` checks whether free camera is active. A switch/update timing issue is a hypothesis, not an established cause. Neither the logged quaternion nor these screenshots establish the intended top-down view, terrain footprint, culling or texture orientation. Do not repeat these same view instructions as a validated procedure.

## Native observations and verdicts

| Contract | Actual evidence | Disposition |
|---|---|---|
| Launch/isolation | Exit 0; exact isolated current path, pinned 0.40.6 build 312033, D3D12, one generated package; original ZIPs absent | Verified within watched scope |
| Scene/capture | Correct mission loaded; four TerrainBlocks, nine observations, capture-complete marker and four view requests; no P34_STOP | Verified registration/capture, not visual/contact acceptance |
| Terrain translation | Native positions agree with submitted XYZ to float precision; Akagi native Z 533.00836181641 m versus requested 533.008350025001 m | Observed |
| Terrain yaw | Both submitted nonzero matrices return diagonal native bases, matching the reference bases | Failed: submitted yaw is not retained in the reported native transforms |
| Bounds | All native extents remain approximately [3584,3584,0] m | Corroborates unrotated native representation; renderer footprint unknown |
| Terrain material attachment | Akina points to NSJT_TERRAIN_MATERIAL_474b…/internal ASPHALT; Akagi to NSJT_TERRAIN_MATERIAL_c223…; expected canonical texture paths, definitions and groundmodelName ASPHALT | Verified native pointer/field readings, not wheel-ground or texture orientation |
| Direct height/normal | Flat heights returned even outside controls. Akagi yaw normal is zero at rotated-only point and [0,0,1] at unrotated-only point | Raw evidence follows unrotated sampling; height alone cannot identify valid domain |
| Static collision rays | All eight Akina returns are 50 m, including outside controls; all eight Akagi returns are 100 m/no-nearer-hit, including inside controls | Unknown: controls do not discriminate target terrain collision; no tire-contact acceptance |
| Omitted transforms | Five witnesses found with identity native bases. Four omitted positions return [0,0,0]; SFXSpace retains its authored position | Verified for these classes/fields/fixtures on this engine only |
| Visual footprint/texture orientation | Four horizon-level screenshots; original terrain is flat and uniform | Unknown |

Submitted P3.3 yaw values were −0.2147142705823267° (Akina) and −0.7209316360563326° (Akagi). Native yaw-case off-diagonal terms are zero, versus submitted magnitudes about 0.00374746 and 0.01258230 respectively. This is a measured discrepancy in this load path, not proof that every possible native terrain representation must reject rotation.

The fixture has maxHeight=0 inherited from the original flat source. No source height or collision data was changed. The outside-ray false positives and elevated-terrain misses prevent attributing static rays to the intended blocks. Do not convert these observations into claims of working terrain contact, exact physical equivalence, global terrain collision failure or a proven ray API defect.

## Collection failure and evidence recovery

The game closed normally; the wrapper's subsequent Python collection failed. Its frozen closure retains `CollectionErrors: ["Evidence/preflight failed: 1"]`; TestFailures is empty because collection never produced a result, not because acceptance passed.

Read-only investigation reproduced `ImportError: cannot import name 'classify_mission_load' from 'p31_native_health'`. The frozen P3.4 collector imports that unavailable symbol in its Diagnostic branch. The installed project helper actually exports `scene_failures` and `acceptance`. This is a collector defect missed by the seven preparation tests, separate from the native terrain discrepancy. Frozen scripts, approvals and session files were not patched or rerun.

`tools/p34_result_review.py` independently reads the existing log, validates integrity and copies the four existing PNGs into the new sibling `D:\NotSoJapanToge_RuntimeEvidence\p34_terrain02\recovery_diagnostic01`. It never launches the game, stages content, overwrites a review or modifies the original session. The supplemental manifest verifies all retained original-session bytes after recovery. It explicitly keeps failed yaw and Unknown contact/visual verdicts.

Integrity review passed all 15 source/accepted pins, 14 frozen toolchain pins and three preparation pins. Staged package/logger match their approved hashes; mods contain only db.json plus the fixture ZIP. The 63 watched protected files match bootstrap-after→diagnostic-before→diagnostic-after→current under the approved identical-byte INI timestamp exception. This is not a whole-system audit. No BeamNG process remained during review.

## Reproduction and independent review

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B -m unittest discover -s tests -p test_p34_result_review.py -v
```

Four actual-evidence regression tests Passed: capture parsing/completeness, actual yaw rejection versus reference agreement, exclusion of echoed commands, and refusal to overwrite review evidence.

The executed recovery command was:

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B tools\p34_result_review.py 'D:\NotSoJapanToge_RuntimeEvidence\p34_terrain02\recovery_diagnostic01'
```

Exit 0; nine measurements/four view requests/four screenshot copies recovered. Reusing that output is deliberately refused. Original session: `D:\NotSoJapanToge_RuntimeEvidence\p34_terrain02\session_diagnostic01`. Bootstrap result remains separately retained in P3_4_BOOTSTRAP_RESULT.md.

An independent read-only agent inspected all four actual screenshots, frozen log, expected fixture transforms and installed camera call sites. It independently confirmed the unretained yaw, unrotated Akagi sampling, nondiscriminating collision controls and insufficient effective-camera evidence. It recommends keeping rotated TerrainBlock support blocked and investigating the supported terrain transform contract offline before proposing a different bounded native test.

Independent recovery QA also Passed: four tests rerun, all four original/copy screenshot SHA-256 pairs matched, and the entire frozen-session manifest rechecked unchanged. Its record is `recovery_diagnostic01/independent_qa.local.json`. The reviewer's explicit limit is that this script's fixed verdict applies only to this pinned result, not to future fixtures.

## Next engineering decision

Do not release the rotated complete world using the unverified TerrainBlock transform assumption. Retain the P3.3 route/landscape components and the accepted P3.1S drivable baseline unchanged. Investigate the terrain-specific load/transform behavior offline; distinguish a serialization limitation from a native axis-aligned terrain constraint. If needed, separately design a source-preserving world representation policy with explicit terrain disposition. No resampling, omission, conversion or source geometry adaptation is approved by this result.

Before another native diagnostic, correct the collector in a separately versioned toolchain, add coverage for its actual Diagnostic branch, and obtain effective camera pose/forward/FOV read-back after update. Collision testing needs independently identifiable inside/outside controls. A new package/profile/scope must be reviewed and explicitly authorized; the completed P3.4 session must not be retried. No action is currently required from the tester.
