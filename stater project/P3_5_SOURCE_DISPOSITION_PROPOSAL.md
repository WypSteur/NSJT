# P3.5 — Source terrain representation decision

2026-11-26. **Proposed, not adopted.** The concrete engineering variant is `D:\NotSoJapanToge_Geodata\p35\integrated03`; it is an overlay recipe, not an approved playable ZIP. No game launch, runtime staging or source deletion occurred.

## Decision

| Alternative | Evidence | Present disposition |
|---|---|---|
| A. Retain native TerrainBlock with supported rigid yaw | P34's tested load path did not retain submitted yaw. Five installed terrain consumers establish translation after registration, not a supported terrain-specific yaw mechanism. Other native implementations remain Unknown. | No credible implementation to promote. Keep original resources and evidence. Do not repeat generic setters without a new supported hypothesis. |
| B. Project-owned finite planar mesh for each flat source terrain | Implemented: two DAE surfaces preserve the authored near-identity basis, source altitude, nominal finite span supported by native object bounds and the exact selected P33 rigid placement. Serialized geometry, typed dependencies and full-world static transforms pass. | **Recommended for the next controlled technical candidate, subject to explicit user approval.** Native footprint, rendering, shader/projection, contact and terrain-query behavior remain separate gates. |
| C. Omit both planes | All original road/forest/spawn/AI consumers inspected are spatially disjoint; no direct source Lua terrain query was found. Some noncolliding/hidden source scenery intersects the planes. This does not establish complete visual/off-road/editor irrelevance. | Not justified and not approved. No omission policy is implemented. |

Approval requested under the user's P3.5 §9: permit **B as an experimental active representation in a future controlled candidate**. Preserve both original .ter binaries, original TerrainMaterial resources and complete source records; activate one generated mesh surface per source plane instead of overlapping a native TerrainBlock at that location. This is not source archive editing, permanent removal, full physical equivalence, final layout approval or permission to stage/start the game. A separately reviewed exact native scope must follow.

## What stays and what changes

| Contract | Status |
|---|---|
| Original 1,355 DAE resources, source collision meshes, source mesh slots, UVs and topology | **Verified by immutable accepted-package pin:** reused unchanged; no reconversion or copy of the accepted library |
| 2,448 source scene records | **Verified by test:** every record has an explicit disposition; existing global ownership and approved eight-shell exclusion remain recorded |
| 69,337 forest instances | **Verified by test:** source-derived rigid positions and rotations, distinct instances, original scales/ctxid/type relationships retained |
| Two mathematical flat surfaces | **Verified by test against the bounds-supported reference:** four corners, finite footprint, plane, normal, area and authored matrix match actual serialized DAE within 2.04e−12m |
| Native finite terrain rendering/contact footprint | **Unknown:** observed getWorldBox dimensions are not contact/render proof; 3584m is the evidence-supported candidate span |
| TerrainBlock → TSStatic | **Proposed engine representation change:** two upward triangles each, Visible Mesh Final, no invented thickness; no native height/layer APIs |
| TerrainMaterial → mesh Material | **Proposed:** same existing DDS paths and ASPHALT association, explicit project mesh shader settings/UVs; shader/projection equivalence Unknown |
| Required source terrain queries | **Observed:** no direct query in either original Lua controller; engine/editor helpers can still require a TerrainBlock. No blanket API-equivalence claim. |
| Native wheel support/friction and edge contact | **Unknown:** cannot be inferred from topology, ASPHALT declarations or ray distance alone |

The mathematical reference is a 3584m nominal square with its authored basis retained. Native object bounds strongly distinguish it from the former 3570m proxy, but physical/rendering extent still needs discriminating native controls. This uncertainty is explicitly part of B; it is not hidden by the word “exact.”

## Readiness

The complete P33 world can be **prepared statically** through the implemented compiler without another route search, accepted-asset conversion or multi-gigabyte reconstruction. It cannot yet be promoted to an accepted runtime release: alternative active representation approval, a complete discriminating native fixture/helper and later native acceptance are outstanding. The broader valley is also unfinished, but its landscape polish does not block this narrow representation decision.

The P31S accepted traversable release remains independent and byte-identical. All previous runtime approvals remain consumed. See `P3_5_INTEGRATED_WORLD_COMPILER.md`, `P3_5_DIAGNOSTIC_METHOD.md` and `P3_5_VERIFICATION.md` for the concrete artifacts, checks and next gate.
