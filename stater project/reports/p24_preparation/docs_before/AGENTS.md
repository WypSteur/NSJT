# Repository operating contract — Codex

## Mission
Create one coherent fictional Japanese open-driving world for BeamNG.drive using permitted existing touge stages as immutable high-quality anchors. Connecting routes may be shortened, fictional, mostly highway/tunnels, or scenic. The user retains artistic direction and final approval.

## Non-negotiable rules
**Current integration policy (P2.3, 2026-11-08):** Build one self-contained authored level from canonicalized source resources. Original stages are source repositories, not twelve runtime level systems. Original ZIPs remain immutable. Explicit material/reference identity rewrites are authorized only in generated derivatives, with structural/numerical and exact attribute-span byte-preservation checks; geometry, attributes, topology, LOD relationships and physical semantics remain protected. P2.2R native carG import/registration and the P2.2S red/blue renderer-facing discriminator passed for the tested canonical TSStatic consumers. Source-equivalent visual parity, stipple cause and unrelated consumer types remain unverified. P2.2S is complete within that diagnostic scope; both starts are consumed and its profile/evidence must be preserved. The existing four small canonical road/marking patches are unchanged. P2.3 native Bootstrap, canonical Akina Control and canonical road Pair completed on0.40.5/D3D12 with exit0, preserved declared collision/material fields, independently reviewed evidence and human-confirmed support/rolling/steering/braking on both small patches in one mission. All three starts are consumed, authorizations false/budgets0; preserve completed roads01. No further staging/launch is authorized. Only human-operated ordinary native PowerShell outside Codex may run approved starts, with actual evidence and contact review between gates. F8/F7 Akagi placement must be explicitly approved as diagnostic access only. Tinted diagnostics must never replace source-equivalent registry semantics. Exact tire-ground/friction equivalence, all surface regions and full-stage behavior remain Unknown. The user attributes later vehicle-body damage to an expected excessive-height F7 test placement; no unexpected road-contact defect was reported. Cached mod-size metadata is documented without repair. Next proposed scope is complete Akina canonical importer/control preparation using existing full-stage manifests, with no implementation or native testing authorized by P2.3 closure. Runtime staging/launch always requires renewed explicit approval. Preserve all failed and successful builds/profiles/evidence; no full-stage conversion, connectors or terrain generation yet. Prior dependency and skin experiments remain evidence, not production prerequisites.

0. **Single-world architecture:** The final product is one BeamNG level containing all 12 original stages and generated connecting environments in one world coordinate system. Roads must support uninterrupted driving between all regions. No mission changes, map switching, loading transitions, portals or region teleportation. Background streaming/LOD is acceptable only inside that same loaded mission. Isolated development fixtures are temporary tests, never the final architecture.
1. **Facts vs hypotheses:** Mark everything as `Observed`, `Verified by test`, `Proposed`, or `Unknown`. Never claim BeamNG compatibility or good road physics without evidence.
2. **Preserve stage gameplay:** Do not deform, scale, overwrite, or modify original stage road meshes, collisions, ground models or checkpoints without express approval. Prefer transform-based placement and independently generated connectors.
3. **Rights and data provenance:** Third-party map/SEGA assets are never copied into Git or redistribution outputs by default. A port author's permission may be insufficient for original game assets. Track data rights separately per source, per intended use. If unclear, treat as local-only and restricted.
4. **Determinism:** Every generator accepts a seed, versioned config and asset catalog. Re-running yields the same output and does not silently duplicate objects.
5. **Quality:** A visually pleasing screenshot is not proof of correct collisions. A successful unit test is not proof of correct BeamNG behavior. Distinguish tests, in-engine observation and human artistic acceptance.
6. **Safety:** Read originals, write generated outputs. Never delete/move source archives, write into the BeamNG installation, publish code/assets, push commits or install external tools without explicit authorization.
7. **Truthfulness:** Do not invent BeamNG Lua API signatures, file formats, measured FPS, or source-file contents. Verify with installed tools/docs or report the gap.
8. **Scope:** Implement one bounded milestone at a time. Before changing files state expected outcomes, files touched, acceptance tests and exit conditions. After editing, run tests and report exact commands and results.
9. **Review:** For nontrivial architectural or import changes, delegate a separate independent agent for review when parallel work makes sense. Never have concurrent agents edit the same files.
10. **Art direction gate:** Stop for explicit user decisions on region identity, city placement, visual references, major roads, and final design. Auto-generate alternatives; never silently choose a final aesthetic.

## Workflow
Read `ROADMAP.md`, `docs/ART_DIRECTION.md`, `docs/QUALITY_GATES.md`, and `docs/DATA_POLICY.md` before major work.
Prioritize a safe level inventory and schema discovery before implementing merge, extraction or generation.
Start with a tiny Akina–Akagi prototype, then prove seamless driving, physical continuity, performance and art quality before scaling.

## Preferred output contract
- Goal and bounded scope
- Observed evidence and unknowns
- Implementation / generated artifacts
- Test commands and real results
- Potential regression, license and performance risks
- Questions requiring art-direction approval
