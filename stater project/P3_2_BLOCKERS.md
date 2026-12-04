> **Current policy clarification — 2026-11-20:** The user now permits rigid XYZ translation plus yaw. Original source-local geometry, relative elevations, grades and banking remain immutable. Literal GSI altitudes are reference data, not a mandatory stage/world height. The fixed-absolute-Z/~977m release blocker below is superseded; the v1 results remain historical. Current implementation/reassessment: [P3_2_GAMEPLAY_SCALE_RELIEF.md](P3_2_GAMEPLAY_SCALE_RELIEF.md). Old JSON evidence, APIs and tests are retained under their v1 contract.

# P3.2 bounded result and remaining blockers

**Outcome:** actual GIS pipeline, stage-placement analysis, three real graph-connected itineraries, twelve rejected compression/layout alternatives and an actual1.073km generated rural road/terrain/forest component are implemented. Static component QA passes. **A complete geographic Akina–Akagi runtime candidate is not ready.** The accepted P3.1S continuous technical road remains intact and usable as the regression baseline.

| Gate / issue | Evidence status | Consequence / smallest next engineering step |
|---|---|---|
| Geographic acquisition and processing | Verified by test | Cached actual GSI/MLIT/OSM data with614 verified payloads; reuse instead of broad re-acquisition. |
| Geographic stage-road correspondence | Proposed | Shape fits are useful, but zero independently named landmarks. Identify multiple source-qualified curve/landmark correspondences; keep fit alternatives. No final stage placement is applied. |
| Nonzero TerrainBlock yaw | Unknown / mandatory release blocker | Preserve both source resources. Establish installed engine rendering/collision transform semantics before building a rotated full world; no terrain replacement/resampling workaround is authorized implicitly. |
| Omitted native transform defaults | Blocked | 697 Akina +578 Akagi records missing accepted rotation-default evidence, plus one omitted-position case per stage. Resolve per class rather than synthesizing identity defaults globally. |
| Original-stage Z versus real relief | Observed mismatch / mandatory junction blocker | Lower Akagi source port≈0.0085m versus route GSI ground≈976.65m. Keep original Z. Solve a constrained generated-only altitude/terrain adaptation design; this is not an inferred datum correction. |
| Whole-route geometry/compression | Verified rejected for tested method | All3 direct alignments and12 proportional compression candidates fail declared grade/radius screening. Replace direct proportional contraction with bounded generated-only alignment optimization, preserving meaningful rural sequence. This is not proof every layout is impossible. |
| Exact original-road junctions | Unknown | Reuse accepted measured source-edge/crown/banking backend after valid alignment exists; require complete width, collision and protected-region checks. The partial component has no source seams. |
| Structures, water and obstacles | Unknown | Actual OSM bridge/tunnel tags retained; full water/road-deck/obstacle evidence absent. Acquire only targeted context near a selected alignment, never invent clearance. |
| Partial rural geometry | Verified static only | Four meshes,51 vegetation records, no terrain under lane; root/adapted-shoulder contact and continuous/full-width road design need checking. No source environment is changed. |
| Rendering/contact/performance | Unknown for P3.2 | No native launch/staging occurred. No FPS/VRAM or driving acceptance is inferred. |

This is the explicit partial-output path authorized by Gate E of the P3.2 request. It is not a replacement for the accepted world, not a second playable level and not a final artistic selection.

**Recommended next milestone:** resolve per-class transform defaults and terrain-yaw capability while improving the generated-only fixed-endpoint elevation/alignment solver. Reuse the existing real data and the successful partial geometry backend. A source-anchored feasible corridor must pass exact joint/clearance checks before a new integrated package can be pinned. Only then prepare a separately reviewed fresh native scope. No runtime approval is requested for `NOT_RUNTIME` assets, and no consumed P3.1S/P2.5R session is reused.

Artistic decisions are not required to finish these technical checks. The user will later choose stage arrangement, corridor character and travel length from genuinely viable alternatives. All12 stages remain one eventual self-contained world, no mission switching or driving transitions.
