# P3.5R — Native ray comparison result

2026-11-28. **Passed within the read-only capture scope. Both starts consumed. Continuous driving and terrain wheel-contact acceptance remain open.**

## Verified session

- BeamNG 0.40.6 / D3D12; native exit0, no wrapper or collection failures.
- One loaded `/levels/not_so_japan_toge/main.level.json`; isolated `D:\NotSoJapanToge_Runtime\rural_ray01\current`.
- Only the unchanged generated `not_so_japan_toge.zip` active, SHA-256 `73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d`; neither original stage ZIP mounted.
- Twenty bounded ten-metre segments, three installed ray methods, sixty valid observations, one complete single-use capture.
- Both plane consumers retained expected shape, collision field, native basis, position and scale; existing independent control retained.
- Source/accepted inputs, pinned code, frozen previous evidence, staged ZIP/helper/contract and67watched protected files verified. New review freezes20session files and the three staged inputs.
- No driving, camera, editor, visibility, material, geometry or collision changes were performed by the diagnostic.

The native log already shows normal closure. No further closure/start is needed for this session.

## Actual measurements

Each gameengine cell records collision-mode / renderGeometry-enabled-mode hit results. The latter includes render geometry; it is not asserted to be an exclusive rendering-only query. Native results supply point/normal and a scalar `dist`, but no consumer identity was captured.

| Segment | Static finite expectation | Physics distance (m) | Gameengine collision / render-enabled |
| --- | --- | ---: | --- |
| akina_inside | Hit z0 |5| Hit / Hit |
| akina_edge_inside | Hit z0 |5| Hit / Hit |
| akina_outside | Miss |5| Miss / Miss |
| akina_rotated_only | Hit z0 |5| Hit / Hit |
| akina_unrotated_only | Miss |5| Miss / Miss |
| akagi_inside | Hit z533.008350025 |5| Hit / Hit |
| akagi_edge_inside | Hit z533.008350025 |5| Hit / Hit |
| akagi_outside | Miss |10| Miss / Miss |
| akagi_rotated_only | Hit z533.008350025 |5| Hit / Hit |
| akagi_unrotated_only | Miss |10| Miss / Miss |
| independent_positive_control | Hit z100 |5| Hit / Hit |
| independent_negative_control | Miss |10| Miss / Miss |
| zero_far_a, XY[10000,-10000], z5→−5 | Miss |5| Miss / Miss |
| zero_far_b, XY[-20000,-20000], z5→−5 | Miss |5| Miss / Miss |
| elevated_far, z538.00835→528.00835 | Miss |10| Miss / Miss |
| zero_above_only, z15→5 | Miss |10| Miss / Miss |
| zero_below_only, z−5→−15 | Miss |10| Miss / Miss |
| akina_outside_reverse, z−5→5 | Miss |10| Miss / Miss |
| akina_unrotated_only_reverse, z−5→5 | Miss |10| Miss / Miss |
| zero_far_a_reverse, z−5→5 | Miss |10| Miss / Miss |

Both gameengine modes match all20finite expectations, including the twelve original probes:40/40 comparisons. The physics method matches16/20finite expectations. Its four disagreements are the two Akina outside segments and the two far-empty downward z0 crossings. All gameengine hit normals are [0,0,1]; captured Akagi hit elevation is533.00836181641m, consistent with native float precision.

The eight new/reverse segments were independently excluded from all known finite physical and authored mesh surfaces before this session, using2,367captured TSStatic bounds, actual nominated mesh geometry/polygon envelopes and freshly calculated69,337Forest bounds. Their static isolation remains separate from these actual engine returns.

## What this resolves

**Observed / Verified:** The unexpected physics returns are not confined to the Akina plane's neighbourhood or AABB. The same method returns a downward z0 hit in two far-empty locations while both gameengine modes miss. Above-only, below-only and upward-crossing controls miss. At the sampled segments, finite-geometry gameengine queries agree with the intended source-equivalent footprint and yaw.

**Engineering interpretation:** The old integrated precheck used a distance-only physics ray as a finite-polygon footprint discriminator at z0. This session shows that it cannot uniquely serve that purpose for this world/context. A z0 return is insufficient to attribute a footprint error to Akina. This resolves that specific diagnostic ambiguity; it does not erase the historical `P35RI_STOP` or upgrade its aborted traversal.

**Unknown:** Exact native implementation responsible for the wider direction-dependent returns; whether the underlying behavior is query-only or represents a physical floor; wheel contact/friction on the experimental finite terrain planes; full corrected-world visuals and continuous crossing. No engine-source implementation was exposed, and no vehicle was driven onto these query locations. Do not call the result proof of an infinite drivable surface or proof that physics contact is identical to gameengine ray geometry.

## Next useful integrated gate

No geometry correction is justified by these observations alone. Reuse the unchanged complete-world ZIP and preserve the old helper/profile/evidence. A separately versioned future integrated precheck should:

1. Retain mandatory source-derived scene/Forest/material/world-ownership and integrity checks.
2. Assess finite planar footprint with the now-observed installed gameengine queries, checking actual hit points/normals as well as misses. Keep their method/representation explicit.
3. Preserve physics rays as a separate measured contract, including far-empty z0, above/below and reverse controls. Fail on unrecognized deviations or unavailable evidence rather than dropping inconvenient returns. Do not convert those checks into wheel-contact acceptance.
4. Require an explicitly authorized uninterrupted stock-car crossing to establish actual road/junction support, steering and braking; retain the four finite-plane visual observations and all experimental terrain-contact limitations.

This is a design recommendation, not a prepared/authorized new start. No changes were made to frozen integrated code, generated assets or gates in this observation review. New implementation/review and an exact scope are required before another native launch. The accepted P3.1S driving reference remains preserved.

## Evidence

- Frozen session: `D:\NotSoJapanToge_RuntimeEvidence\p35rr_rays01\session_observation01`.
- Native log SHA-256: `40f566edac1b1adf2e4ec3d03bb740411c60207e90eae96c121d4f0866731cd5`.
- Contract SHA-256: `f3e0e349140821cdd095756f7a352aeccfd503bf290514af0a915865581590f5`.
- Coordinator review: `D:\NotSoJapanToge_RuntimeEvidence\p35rr_rays01\review_observation01`, containing frozen-session/staged fingerprints, full method comparison and integrity summary.
- Replay implementation: `reports/p35rr_observation_review01/review.py`; refuses to overwrite the recorded review. It independently re-evaluated the frozen native log through the pinned collector and compared the result with the wrapper's saved collection.
- Pre-native independent code/protocol QA: `D:\NotSoJapanToge_Geodata\p35r\ray_comparison01\independent_qa01\review.json`;17tests Passed before execution. No converter or generator was changed, so those static tests were not unnecessarily re-run during this evidence review.
- Independent finite-query isolation: `D:\NotSoJapanToge_Geodata\p35r\integrated_stop_geometry02\result.json`, SHA-256 `a9490060a573b553e7f8c85efda52fca44a67a9d50bd96e120a167664d867916`.
- Independent post-native analysis: `D:\NotSoJapanToge_Geodata\p35r\ray_native_review01\result.json`. It independently parsed the raw60native rows, compared them with the saved collection, rechecked actual packaged plane vertices/native bases, confirmed20/20finite matches per gameengine method and the four physics differences, and rehashed all20frozen session files unchanged. Its empirical finite-plus-directional-z0 model matches20/20observations; that remains a bounded model fit, not engine implementation proof.
