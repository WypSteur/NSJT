> **Current policy clarification — 2026-11-20:** The user now permits rigid XYZ translation plus yaw. Original source-local geometry, relative elevations, grades and banking remain immutable. Literal GSI altitudes are reference data, not a mandatory stage/world height. The fixed-absolute-Z/~977m release blocker below is superseded; the v1 results remain historical. Current implementation/reassessment: [P3_2_GAMEPLAY_SCALE_RELIEF.md](P3_2_GAMEPLAY_SCALE_RELIEF.md). Old JSON evidence, APIs and tests are retained under their v1 contract.

# P3.2 stage orientation and coordinate policy

**Verified mathematical implementation:** `tools/p32_stage.py` accepts only source-anchor XY, yaw, XY translation and scale exactly 1. Formula is `XY_world = Rz(yaw) * (XY_source - anchorXY) + translationXY`; `Z_world` is copied verbatim. Rotation matrices compose as `Rz * R_source`. Parent SimGroups are organizational; each world-coordinate child is transformed explicitly. Forest records retain all nonspatial fields, source Z, scale and independent placements.

Proposals in the local metric frame, true east/north **at origin** lon139°, lat36.48°:

| Stage | Source anchor XY | Proposed yaw | Proposed translation XY, m |
|---|---|---:|---|
| Akina | [0,0] | −0.2147142706° | [−9440.53505,49.05826] |
| Akagi | [0,0] | −0.7209316361° | [13092.22342,5349.24405] |

These values identify reproducible hypotheses, not geographic precision. Current accepted runtime placements remain Akina identity and Akagi `[4760.9279,0,0]`, yaw0, scale1. No proposal is applied to the accepted release.

**Observed via installed PROJ:** EPSG:6677 native axis order Northing/Easting; `always_xy` returns Easting/Northing. Origin grid convergence −0.4954746768°; projected-to-local rotation +0.4954746768°. Unit/inverse/yaw-sign tests cover this contract. OSM epoch uncertainty remains; horizontal projection does not transform GSI height or calibrate arcade-stage Z.

**Blocked:** nonzero TerrainBlock yaw rendering/collision semantics are not verified. Also, omitted rotation fields on 697 Akina and 578 Akagi source records lack accepted class-specific default evidence for nonzero yaw; one omitted-position record per stage remains blocked. The two terrain records are blocked independently. SFXEmitter/SFXSpace and affected TSStatic defaults are explicit, not filled silently. Native TSStatic omitted-position evidence already retained in P2.5 is used only for the supported class, not generalized to every object type.

`reports/p32_stages01/geographic_transform_audit.local.json` enumerates all affected records and reasons. `placement_hypotheses.local.json` supplies reproducible proposals for audit/invariant commands. An algorithmic rigid fit is not proof that every BeamNG scene class accepts that transform. The rotated-world release gate stays closed; GIS analysis and generated-only component work can proceed.
