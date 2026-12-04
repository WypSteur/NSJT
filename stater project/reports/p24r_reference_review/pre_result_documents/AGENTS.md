# Repository operating contract â€” Codex

## Mission
Create one coherent fictional Japanese open-driving world for BeamNG.drive using permitted existing touge stages as immutable high-quality anchors. Connecting routes may be shortened, fictional, mostly highway/tunnels, or scenic. The user retains artistic direction and final approval.

## Non-negotiable rules
**Current integration policy (P2.4, 2026-11-09):** The user authorizes complete Akina canonical-import implementation and static QA using the accepted P2.2/P2.3 registry, byte-preserving conversion and self-contained architecture. Preserve all original ZIPs and completed builds, evidence and profiles. Complete scene, forest, terrain, dependencies and behavior dispositions; explicitly reject unsupported required resources. Initial Akina transform is identity (translation0, yaw0, scale1), preserving source object fields and omissions. Build one deterministic project-owned level/controller for eventual all12-stage coexistence. No connectors, new landscape, artistic layout, runtime staging or launch is authorized. Prepare a fresh guarded runtime proposal only when ready; any staging/launch needs renewed explicit approval. P2.3 is accepted only for four small canonical road/marking consumers and basic human contact, not full-stage compatibility.

**P2.4 static result (2026-11-13):** Complete-source engineering compilation is in ignored build/p24_akina/release02, with a byte-identical release03 repeat.253 tests and independent27/27 comparisons pass, including744DAE/1047scene/44024forest preservation. Complete-stage release is BLOCKED: duplicate/stale TerrainMaterial lookup, unresolved cloud cubemap and FMOD event declarations, clone provenance and disabled satellite author URI. No runtime ZIP, staging or launch; preflight refuses. Optional CK dynamic features remain disabled with a full behavior ledger. Original13archives and2898history files are unchanged. Historical normal-profile snapshot drift predates resumption (23changed+31added;35→66files); do not claim it unchanged or restore it. New66file static-work snapshot is separately identical. See P2_4_AKINA_IMPORT_IMPLEMENTATION.md, P2_4_VERIFICATION.md and P2_4_AKINA_RUNTIME_PROPOSAL.md. No source-reference or full-stage native approval exists.

**P2.4R current boundary (2026-11-13):** Targeted static terrain/environment investigation and guarded original-source reference preparation are authorized. Static evidence proves a source ASPHALT registration collision but not the material bound to TerrainBlock. P24 canonical IDs/builds remain unchanged; no complete-stage ZIP is released. New original-reference plan reports/p24r_runtime01/plan.local.json targets fresh BeamNG_P24R/terrain01, pinned0.40.5, two conditional human-operated native gates (empty Bootstrap then source Reference). Both approvals false/budgets0 until explicit renewed user approval; no source/reference staging or launch has occurred. Manual pinned GE logger reads actual terrain material pointers/fields and bounded cloud/FMOD metadata without editor/mutation.11 tests and independent30 checks pass. New66file protected baseline is reviewed; retain historical Nov9/13 drift without attribution/restoration. No Akagi, connectors, geography, layout or production source-ZIP dependency. See P2_4R_TERRAIN_RESOLUTION.md, P2_4R_ENVIRONMENT_CONTRACTS.md and P2_4R_ORIGINAL_REFERENCE_PROPOSAL.md.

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
Start with a tiny Akinaâ€“Akagi prototype, then prove seamless driving, physical continuity, performance and art quality before scaling.

## Preferred output contract
- Goal and bounded scope
- Observed evidence and unknowns
- Implementation / generated artifacts
- Test commands and real results
- Potential regression, license and performance risks
- Questions requiring art-direction approval
