# P2.4R — evidence-driven complete Akina technical candidate

2026-11-13. **Dry-freeroam technical candidate prepared; full-stage native acceptance Unknown.** This completes the existing P2.4 compiler through a versioned incremental pass, not a new import architecture or asset re-export. Final production remains one self-contained `not_so_japan_toge` level for all12 stages.

## Implementation and preservation

`tools/p24r_finalize.py` consumes the hash-pinned accepted `build/p24_akina/release02` and the actual direct terrain attachment observation. It refuses mismatching evidence, disagreement between native attachment methods, changed registry/source inputs, unexpected source contracts, unresolved required paths or overwriting any release. The old compiler and deep preservation verifier remain unchanged.

Fresh output: `build/p24r_akina/release01/`, deterministic repeat `release02/`. Runtime payload is `runtime_tree/levels/not_so_japan_toge/`; private package is `not_so_japan_toge.zip`.

Compared with the accepted engineering tree, the only payload changes are:

1. Add one existing canonical typed TerrainMaterial resource file.
2. Add `art/terrain/main.materials.json` as the native discovery bridge for that selected definition.
3. Update `info.json` title/description/features to describe this bounded technical test, rather than advertise unverified races/weather/traffic.

No output is removed. All744DAE,1,047scene records/1,008TSStatic,44,024forest placements/20types, source media, terrain bytes, collision flags/omissions, both spawns, AI metadata and project-owned controller remain byte-identical to accepted outputs. Stage translation/yaw0, scale1. No substitute collision floor.

Registry bytes and all accepted identities remain unchanged: SHA-256 `305513c988f3e6ef21943f78f1f4fdf08c9c8caa596b6c02239f5ac8b114edd9`. No ID migration or new mesh conversion is needed. Existing terrain reservations are activated explicitly; the conflicting inactive reservation remains provenance-only.

## Terrain registration

The active canonical definition preserves the source class, persistentId, internalName ASPHALT and groundmodelName ASPHALT. Only `name` and the source texture reference are canonicalized. The DDS is the already imported516-byte Akina payload. The `.ter` binary remains196,625bytes, SHA-256 `cec7446f08428f7dd5fb1bb06ccbfe4d0630c104f7e757ab3b519cef80a11104`, retaining its ASPHALT lookup and256grid. No terrain binary editing API is introduced.

Native discovery is through the original supported `*.materials.json` convention, not an invented registration API. The canonical `.json` typed record is a registry payload, not a second automatically discovered material table. Only one TerrainMaterial is actively declared. Native canonical attachment must still be observed through the TerrainBlock material pointer/vector, not just global name lookup.

## Exact dependency/behavior disposition

`manifests/p24r_resolution.json` resolves all7 historical blocker records through exact source/class/field policies. Existing component manifests retain their original pre-resolution blockers as historical evidence; the explicit overlay controls **dry-freeroam readiness only**, not full behavioral acceptance.

| Contract | Current disposition |
|---|---|
|Duplicate ASPHALT + missing foreign terrain DDS|Mandatory terrain definition resolved from actual original attachment; other definition retained, not actively registered here|
|CloudLayer cubemap0 / cloneOrigin|Source-scoped dynamic metadata retained; native effect Unknown; no invented object or cubemap|
|Airplanes ambience|Emitter retained; binding/playback Unknown; optional audio limitation|
|Satellite author URI|Accepted derivative retains declared unresolved author URI mapping; hidden source object/geometry/cooked raster preserved; optional source bigmap disabled|
|Wet/weather/time/emission/races/editor|Existing project-owned controller's explicit unsupported-operation ledger retained; no unchanged source CK controller execution|

For the already accepted `testclouds1.cloneOrigin`, the compiler's deterministic provenance-name remap is retained **without claiming native inheritance semantics**. The nonexistent `clouds` literal remains unchanged. Original literal values remain in source/scene provenance. No accepted scene is rewritten to fix an unknown cloud effect.

`manifests/required_dependencies.json` verifies declared required canonical path closure. The exact disabled satellite authoring edge is separately unresolved/optional, not claimed resolved. Base-game declaration/hash boundaries and opaque audio internals remain explicit. The package contains only authored-level resources and no original stage ZIP or original stage-level root.

## Readiness and remaining impact

- **Engineering assembly complete:** accepted static source dispositions remain valid; no geometry/scenery/forest/terrain removed.
- **Dry-freeroam technical candidate:** prepared for the first fresh native test. Registration, full rendering, forest discovery, terrain contact, load/memory/performance and complete-stage road/barrier behavior remain Unknown.
- **Full source-behavior acceptance:** incomplete. Dynamic source gameplay/environment/editor/audio contracts require later scoped evidence or separately accepted equivalents.

Mandatory static terrain closure is resolved. The highest usability risks are now native full-stage mesh/forest/material discovery, source terrain alignment/contact, hidden satellite import behavior and actual resource cost. Optional unknown ambience/cloud metadata and disabled dynamic gameplay must not be advertised as complete equivalence. A native load or mandatory-resource failure stops the gate; no retries or geometry/material workarounds.

## Reproducible build and verification

Build commands require unused output directories; completed releases are never overwritten:

```powershell
python tools/p24r_finalize.py build --output build/p24r_akina/release01
python tools/p24r_finalize.py build --output build/p24r_akina/release02
python tools/p24r_finalize.py verify --output build/p24r_akina/release01 --deep
python -m unittest discover -s tests -p "test_p24r*.py" -v
python reports/p24r_candidate_qa/review_candidate.py
```

The deep verifier reruns the unchanged source-preservation verifier on accepted release02 and checks every candidate payload against the exact permitted delta. Independent QA separately compares actual sources to the candidate. Native acceptance is never inferred from these static results.

The concrete next scope and pinned private ZIP are in `P2_4R_AKINA_RUNTIME_PROPOSAL.md`. No canonical profile staging or native launch has occurred.
