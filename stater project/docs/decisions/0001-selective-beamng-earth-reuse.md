# ADR-0001 — Selective offline reuse of BeamNG.Earth

Date: 2026-12-02. Status: **Accepted prospective technical direction; not implemented.**

Evidence: [accepted read-only assessment](../../BEAMNG_EARTH_REUSE_ASSESSMENT.md), pinned upstream revision [`b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f`](https://github.com/TecnaGamer/BeamNG.Earth/commit/b33769b0d5ecc6f021c9debab0eb4ec8bb73f38f). No additional upstream investigation is required now. The assessment's source links, dependency findings and independent reviews remain the evidence; this record does not upgrade static review into native acceptance.

## Context and scope

The project already has a canonical asset library, immutable stage ports, spline-based alignment generation, physical road geometry and an incremental offline World Builder. Upstream offers useful numerical and geometry algorithms but also a different server-driven runtime architecture. Selective reuse should reduce duplicated engineering only where quality and reliability justify its adaptation cost.

P4.0R2 execution has completed. Its [implementation](../../P4_0R2_IMPLEMENTATION.md), [verification](../../P4_0R2_VERIFICATION.md), artifacts, actual final results and remaining blockers stay unchanged and available for review. This decision neither restarts nor extends P4.0R2. **P5 implementation is deferred until the current landscape candidate and its readiness have been reviewed and implementation separately scoped.** No new milestone is created.

## Decision: P5 numerical adapter and network contracts

Prioritize evaluation of the constrained carriageway/road-profile solver through a thin, isolated **offline** adapter. Extract the numerical Rust subset and necessary pinned dependencies, rather than importing the full upstream server or Rust application dependency graph. Retain the current World Builder, canonical registry, coordinate domains and generated resource ownership.

The future adapter must:

- Consume versioned generated-road chains, stable road/junction IDs, explicit topology/layers, stage-port constraints, road profiles, transforms and input fingerprints. Use one fixed-XY network solve for generated elevations, shared intersections and grade-separated crossing inequalities; it does not itself solve XY routing.
- Enforce immutable port elevations with hard lower/upper bounds, including equality bounds. Upstream weighted anchors are soft; native `eq` coupling means zero difference, not an arbitrary supplied offset. Preserve port tangents, complete cross-sections, widths and banking through separate existing seam/geometry checks. Never optimize source-stage geometry or silently change the frozen functional road.
- Use actual arc-length spacing with declared grade/vertical-curvature units. Recompute generated design constraints after geographic/gameplay compression; original stages remain rigid XYZ+yaw, scale 1, without pitch, roll or deformation.
- Require successful convergence **and independent residual checks** of bounds, junction equalities, clearances, grade and vertical curvature. Validate the interpolated continuous alignment and full-width swept geometry separately. Finite output is not success; reject infeasible, nonconverged or timed-out results without packaging them or silently relaxing limits.
- Produce explicit diagnostics, constraint residuals, failure reasons, provenance and deterministic build fingerprints. Pin the numerical subset/toolchain and evaluate repeatability; cooperative wall-clock limits must not select silently different accepted geometry. Upstream tolerances and bridge defaults are not project acceptance thresholds.
- Preserve rural and motorway connectivity, interchanges and grade separation under stable identities. Coincident XY must not imply a junction. Merge future navigation with preserved stage AI; invalidate only affected generated edges/resources after input or placement changes.

Shared intersection geometry should drive road surfaces, cut/return boundaries, terrain fitting and vegetation exclusions from the same accepted profiles. Bridge clearance must account for actual deck/girder envelopes and vehicle swept space; a centerline height difference alone is insufficient. Upstream render-only road ribbons cannot replace our physically collidable road backend.

## Decision: compare alignment backends before adoption

Compare upstream G2 smoothing with the existing spline generator on identical project fixtures: immutable port headings/cross-sections, constrained rural curves, motorway junctions, difficult grades, crossings and deliberate infeasible cases. Measure constraint residuals, achieved continuity, seam quality, fallback/failure detection, deterministic hashes, generation time and memory. Record dependency size, adapter complexity, regression coverage and maintenance burden alongside geometry quality.

Upstream may fall back from G2 to G1; detect and classify the actual result. Select the existing generator, the extracted implementation or a bounded combination according to measured quality, reliability, implementation complexity and maintainability. No superiority or performance gain is presumed. Static tests do not establish native road contact; any future runtime test needs its own authorization.

## Decision: retain future reuse options within existing phases

| Scope | Candidate and adoption condition |
|---|---|
| Separately scoped generated vegetation / P7 | Canopy-height thinning, deterministic placement, orchard/crop patterns; use branch-qualified soil sampling and canonical aliases, preserve all original placements and data attribution |
| P7 | Parking/vanilla parked cars, functional fuel POIs and furniture; adapt offline records, verify installed APIs/stock dependencies and actual behavior |
| P8 | Procedural buildings and Japanese signage; generic East Asia recipes and sign tables without JP do not establish Japanese support; require regional assets/rules and artistic review |
| P5 graph foundations, later traffic | Stable navigation topology merged with stage AI; traffic behavior and performance remain separate gates |
| Measured optimization / P10 | CDAE for new generated assets and RTIN for qualified single-valued generated terrain; require native/version, error, seam and collision qualification; preserve accepted source-preserving DAE/LOD payloads |

Scalar terrain grading, regular-grid sampling and RTIN cannot resolve immutable multivalued surfaces at the same XY. Shared-sampling and regression-test principles are useful references, but this record authorizes no P4.0R2 changes and treats no upstream component as a proven fix for its remaining blockers.

## Rights, alternatives and execution boundary

If source is later copied or substantially adapted, retain the pinned upstream MIT copyright, permission and warranty notice, plus notices for the actual extracted dependencies/inherited code (including Clarabel Apache-2.0 where used). Record an appropriate dependency inventory. Algorithm licensing does not clear OSM/Overture, canopy/imagery, fonts/models/textures, BeamNG stock content or original stage rights; preserve separate provenance and use/distribution restrictions.

Alternatives retained: keep existing project algorithms when they perform better or are simpler to maintain; selectively adapt upstream numerical/geometry components where evidence favors them. Wholesale upstream replacement is rejected for this stage. No upstream streaming, engine binary patches, mandatory companion server or floating-origin adoption is planned.

This is a documentation-only decision. It authorizes no code integration, dependency installation, geometry generation, staging or native game launch. Preserve completed packages, profiles, source invariants and historical receipts; do not rewrite them to reflect prospective planning.
