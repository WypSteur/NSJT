> **Current policy clarification — 2026-11-20:** The user now permits rigid XYZ translation plus yaw. Original source-local geometry, relative elevations, grades and banking remain immutable. Literal GSI altitudes are reference data, not a mandatory stage/world height. The fixed-absolute-Z/~977m release blocker below is superseded; the v1 results remain historical. Current implementation/reassessment: [P3_2_GAMEPLAY_SCALE_RELIEF.md](P3_2_GAMEPLAY_SCALE_RELIEF.md). Old JSON evidence, APIs and tests are retained under their v1 contract.

# P3.2 stage geometry invariants

**Verified by test and independent source comparison:** original 13 ZIP identities match the earlier source inventory at their new D: location. Accepted P3.1S package remains SHA-256 `77fd6c91836803652e8bdb70140bb14896c12e0c1f79af3785c39beeac1d5de3`. Accepted registry entries are unchanged; no original DAE or canonical asset was reconverted.

The stage analysis accounts for 2,448 source scene records, 1,355 DAE members and 69,337 forest placements. Akina contributes 1,047 records/744 DAE/44,024 forest placements; Akagi contributes 1,401/611/25,313. Generated placement analyses are separate metadata; the accepted complete-stage scene, forest, collision and material files remain intact.

Rigid yaw/XY invariance follows from an orthogonal XY rotation and exact Z copy: original 3D lengths, grades, relative heights and normal vertical components are invariant, apart from floating arithmetic in transformed XY. This does not establish untested engine-class semantics.

Actual four measured source-terminal road chains were checked in `reports/p32_stages01/road_invariants.local.json`. Maximum reported edge-length difference is below 1.9×10⁻¹² m, grade-ratio difference below 3.2×10⁻¹³ and face-normal vertical-component difference below 4.4×10⁻¹⁴. Original topology and source payload bytes were read only. These tiny residuals are arithmetic comparison results, not measured game precision. Native contact under proposed yaw remains Unknown.

Automated negative tests reject nonunit scale, Z translation, pitch/roll, unsupported fields, missing default evidence and TerrainBlock yaw. Forest transforms preserve placement identity, ctxid, type/resource associations, scale and other metadata; they do not deduplicate instances. AI widths remain source values. Omitted source fields retain their original disposition instead of being fabricated as zero.

The new partial corridor has no source-stage seam. It cannot inherit P3.1S crossing acceptance. Full-width source joints, protected-object collision clearance and new native physical behavior remain Unknown; see `P3_2_BLOCKERS.md`. Original banking and endpoint frames remain available to the accepted seam generator when a permissible attached alignment is found.
