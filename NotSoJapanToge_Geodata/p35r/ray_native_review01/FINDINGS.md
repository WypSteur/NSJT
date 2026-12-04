# Independent native ray-comparison review

**Verified within the bounded read-only observation scope:** the native session exited 0, the raw log and collector contain exactly the same 64 observations (one context, three objects and sixty ray readouts), one Begin and one Complete marker, and no Stop marker. All twenty frozen session files were rehashed unchanged.

The actual loaded package remains SHA-256 `73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d`; the twenty-query contract remains `f3e0e349140821cdd095756f7a352aeccfd503bf290514af0a915865581590f5`. Raw log SHA-256 is `40f566edac1b1adf2e4ec3d03bb740411c60207e90eae96c121d4f0866731cd5`.

## Actual outcomes

The independent comparison uses actual packaged DAE vertices under this session's captured native object bases/positions/scales, and the previously proven empty-segment source/Forest/generated-geometry exclusions. It does not infer results from the collector's protocol verdict.

| Comparison | Result |
| --- | --- |
| Game-engine collision-geometry query versus finite geometry | **20/20** hit/miss results match; positive hit points within 2 mm of independently calculated intersections |
| Game-engine render-geometry query versus finite geometry | **20/20** match, with the same point tolerance |
| Physics `castRayStatic` versus finite geometry | **16/20** match |
| Physics versus finite geometry plus the observed downward z=0-crossing term | **20/20** match; empirical characterization only |

The four finite-geometry / physics-query differences are:

| Query | Finite geometry | Game collision | Game render | Physics |
| --- | --- | --- | --- | --- |
| akina_outside | No intersection | Miss | Miss | 5 m from z=5, implying z=0 |
| akina_unrotated_only | No intersection | Miss | Miss | 5 m from z=5, implying z=0 |
| zero_far_a at [10000,−10000] | No intersection | Miss | Miss | 5 m from z=5, implying z=0 |
| zero_far_b at [−20000,−20000] | No intersection | Miss | Miss | 5 m from z=5, implying z=0 |

The elevated-far, wholly above-zero and wholly below-zero rays miss in all three methods. All three upward/reverse negative rays also miss in all three methods. The known positive deck ray succeeds in all methods. The loaded context contains one Forest, zero TerrainBlocks and zero GroundPlanes.

Actual game-engine return fields observed on positive hits are `pt`, `norm` and the scalar `dist`. No native hit-object identity field was returned by the bounded logger. Consumer identity therefore remains inferred only from the separate finite-geometry exclusion, not directly observed through the API.

## Supported conclusion and limits

**Observed:** downward physics rays crossing z=0 return a hit at z=0 at two widely separated, statically isolated far XY positions, as well as outside Akina's finite plane. Both game-engine methods correctly miss those same finite-empty segments. The effect is therefore broader than the two Akina finite-geometry samples; an Akina-only finite-plane footprint defect cannot by itself explain all four observations.

**Not established:** the native engine implementation causing these returns, behavior throughout untested world space, a literal infinite physical collision floor, tire support at z=0, or exact contact/friction. A physics-query result is not a vehicle drop/contact test. The observed directional pattern is consistent with a one-way downward zero-height query contribution; it does not identify whether that contribution is a fallback, boundary, internal collision object or another implementation mechanism.

The evidence no longer supports treating the previous two physics returns as proof that the authored finite plane geometry extended outside its polygon. Both game-engine methods now match the actual finite footprint. The original integrated STOP and two failed footprint assertions remain historical failures and must not be rewritten as Passed.

## Justified next integrated precheck

Prepare a **new versioned contract** for a separately authorized integrated session, without editing the previous helper or results:

1. Preserve mandatory mission/package/engine/source-transform/material/Forest-count and native-basis assertions.
2. Test finite footprints with both supported game-engine query modes, checking expected hit/miss, actual positive hit elevation and positive/negative controls. Classify this as native query-geometry evidence, not tire-contact acceptance.
3. Retain the physics readouts separately as an **explicit characterized query model**, limited to these exact coordinates, directions, lengths and engine context. The four observed z=0 returns are expected diagnostic observations in that new contract, not finite-surface hits or a waived collision error. Unexpected new disagreement still stops the precheck.
4. Preserve the physical-contact and continuous-traversal acceptance gates for the stock vehicle and both original-road junctions. Only actual driving can establish the requested bounded support/steering/braking result.

No source/planar geometry, terrain, materials or vegetation change is justified by this query evidence. There is no need to repeat an isolated ray session merely to establish the already observed API distinction. A future integrated precheck plus continuous crossing is the next meaningful proposed gate, requiring fresh explicit authorization and profile. Full experimental terrain contact remains separately unverified.

## Artifacts

`result.json` binds exact native/package/contract/helper inputs. `query_comparison.json` retains all twenty independent comparisons, hit-point errors and empirical-model predictions. `native_geometry.json` records actual DAE/native-box relationships. `frozen_session_before.json` preserves the twenty original file hashes.

`analyze.py` writes only this new ignored review directory. No game launch, staging, profile/source/build/code modification or frozen-session rewrite occurred during the independent review.
