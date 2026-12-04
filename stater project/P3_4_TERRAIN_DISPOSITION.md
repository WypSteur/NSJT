# P3.4 — Offline terrain disposition after native observation

2026-11-25. **Targeted investigation complete; native rotated-world gate remains blocked.** No new staging/start, asset conversion, stage movement or original/profile/installation change occurred. The user’s acknowledgment did not renew runtime authorization.

## What is established

The P3.4 fixture supplied nonzero TerrainBlock matrices, but the native getters returned diagonal bases for both yaw instances. The exact scene-load contract failed. Native post-registration setter behavior is still Unknown; the shipped Lua inspected here does not contain the responsible native C++ implementation. This evidence does not establish a universal ban on all terrain rotation mechanisms.

The official [TerrainBlock reference](https://documentation.beamng.com/modding/levels/level_classes/terrainblock/) describes heightfield position, materials and dimensions. The [terrain format reference](https://docs.beamng.com/modding/levels/level_formats/terrain/) describes squareSize/maxHeight sizing rather than object scaling. The [scene format reference](https://documentation.beamng.com/modding/levels/level_formats/items/) qualifies common rotation fields by applicability and supplies identity-only terrain examples. None of these pages establishes working arbitrary TerrainBlock yaw on the pinned installed engine. Absence of a documented guarantee is not proof of impossibility.

Installed excerpts and hashes are retained in `D:\NotSoJapanToge_Geodata\p34\terrain_contract01\installed_methods.json`: terrain import uses setPosition, object APIs expose generic rotation operations, and objectTool excludes terrains from specific surface-alignment operations. Those exclusions are not a universal rotation rule. The generic `core_terrain` helper caches the first terrain and must not be used for multi-region height selection.

## Distinguish the flat source terrain from mountain driving geometry

Reused P2.5 spatial evidence, without re-auditing archives:

| Source stage | Flat terrain near edge Y | Primary-road category maximum Y | Conservative Y separation |
|---|---:|---:|---:|
| Akina | 3202.08301 m | 2325.154 m | 876.92901 m |
| Akagi | 3202.08301 m | 1972.03 m | 1230.05301 m |

The retained flat source terrain does not overlap these primary-road category bounds in source XY. Road relief and road collision are represented by their separate preserved mesh chains. This does **not** prove the flat terrain has no physical/scenery role elsewhere, nor authorize its removal. Scope is this road category, not every scene object. Rigid common placement preserves the geometric separation.

Ignoring the yaw would still change the finite terrain footprint. For the native-observed nominal 3584 m tile span and the exact source basis, the maximum corner displacement due to missing yaw is approximately 18.994 m for Akina and 63.775 m for Akagi. Planar footprint symmetric differences are approximately 96,093 m² and 321,232 m². These are offline geometric calculations at the same origin, **not measured renderer/collision discrepancies**. Small angular values are insufficient reason to silently leave the terrain behind.

## Implemented offline placement gate

`tools/p34_terrain_contract.py` records a version-specific contract from five fixed evidence files and checks a placement proposal against it. It reconstructs all contract fields from those paths before trusting a supplied contract. Missing/duplicate/extra evidence, substituted stages, altered witness facts, unknown engine identity and invalid source scale fail closed.

The contract lives at `D:\NotSoJapanToge_Geodata\p34\terrain_contract01\contract.json`. It includes the five observed omitted-field witnesses, scoped road/terrain separation, native yaw rejection and explicit collision/visual Unknowns. It does not alter source records or normalize missing fields in the compiler.

The standalone preflight rejects both actual selected P3.3 placements without modifying them. A zero-yaw test exercises translation-only transform suitability; it still returns `full_world_runtime_ready: false`. This tool is a reusable offline gate for the next compiler revision, not a claimed integration into an already released whole-world exporter. No complete rotated-world release is emitted.

Reproducible checks, from the repository:

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B -m unittest discover -s tests -p 'test_p34*.py' -v
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B tools\p34_terrain_contract.py check 'D:\NotSoJapanToge_Geodata\p34\terrain_contract01\contract.json' 'D:\NotSoJapanToge_Geodata\p33\engineering03\haruna_akagi_3_7500_3301\placements.json'
```

Twenty tests Passed, zero skips. The second command deliberately returns a failure status with both unsupported yaw placements listed. Original P3.4 package determinism and source payload checks still pass. Independent QA first found an empty-evidence/third-stage bypass in the new gate; it was corrected by exact reconstruction, with three new negative regressions. The independent reviewer reran all 20 tests and confirmed the bypass now rejects. Evidence is in `reports/p34_contract_qa01`.

## Next options, without an implicit source intervention

| Option | Advantage | Required evidence / limitation |
|---|---|---|
| Investigate a supported post-registration terrain transform | Could preserve the native heightfield, terrain materials and existing binary representation | Generic SceneObject setter call sites do not prove TerrainBlock support. A genuinely different, separately approved bounded test would need actual before/after transforms, effective camera read-back and identifiable collision controls. Do not rerun P3.4 unchanged. |
| Separately design a project-owned exact planar mesh representation | Can represent the original finite flat surface under the same rigid transform without heightfield resampling | Merely matching a plane does not preserve terrain shader/projection, terrain-query behavior or contact semantics. Active substitution needs an explicit source-disposition decision, verified physical/material mapping and native acceptance. No such replacement is built or approved here. |

Recommended order: retain canonical road/scenery/forest resources and the P3.3 route geometry; isolate this narrow terrain representation contract. Establish whether a supported terrain-specific load/setter path exists before preparing a different native test. If no supported path is found, make the planar alternative concrete before requesting a technical representation decision. Do not solve the blocker by zeroing geographic yaw, dropping a source terrain, hiding a floor, changing maxHeight or rewriting the original grid.

No artistic decision is needed for this investigation. The accepted P3.1S continuous drive remains reproducible and all source/canonical geometry remains unchanged. No action or game restart is currently required from the tester.
