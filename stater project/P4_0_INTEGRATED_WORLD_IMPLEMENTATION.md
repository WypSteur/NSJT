# P4.0 integrated landscape implementation

2026-12-01 — Working offline partial build; integrated native readiness **Blocked**.

The implemented pipeline operates on the real frozen Haruna–Akagi route and existing `not_so_japan_toge` world. It now generates broad regional geometry, agricultural polygons, clustered vegetation, road appearance resources and a canonical scene overlay. This is substantial generated data, but it is **not a completed valley or a runtime-approved package**.

Immutable inheritance:

- `D:/NotSoJapanToge_Geodata/p35r/integrated01/not_so_japan_toge.zip`
- SHA-256 `73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d`
- Original 1,355 DAE resources, 2,448 source records, 69,337 Forest placements, 35 types, both finite Option B planes, selected stage transforms and shell-exclusion policy remain unchanged.
- The accepted P3.1S package/registry and all 13 original archives remain separately retained and hash-verified.

The current output is `D:/NotSoJapanToge_Geodata/p40/canonical_overlay04`, with `overlay/levels/not_so_japan_toge`, append-only `registry.json`, resource mapping, forest alias mapping, source-disposition overlay and manifest. It inherits the immutable ZIP **during offline compilation**, not original stage ZIPs at runtime. There is one world, one inherited Forest, one inherited controller and no new mission.

Only two inherited containers are extended: `main/MissionGroup/items.level.json` appends independent generated groups, and `art/forest/managedItemData.json` appends six new aliases while preserving the original values. All original scene rows, Forest members, meshes, controller and level metadata are inherited unchanged. New group folders have child `items.level.json` files. The generated DAE identity editor changes only parser-located material identity/reference spans in project-authored meshes; it is not a third-party mesh re-exporter.

Independent review found missing canonical Forest-definition files/group folders in an early overlay, then multiline JSON where native per-line records were required. Those outputs remain frozen as failed engineering evidence. The corrected **04** uses complete compact JSON objects per line for scene and Forest records. Negative regression tests prevent recurrence. Independent review then found 5,917 shared vertices with local-origin UV phase jumps in version03; version04 anchors generated terrain/foundation UVs to world XY/8. All 5,977 reviewed same-material shared vertices now have zero UV phase error; original road/source UVs are untouched.

The build is configured by `configs/p40_landscape.json`; schema labels version mapping, terrain, rural environment, resources and verification. Generation refuses an existing output directory. Canonical existing entries and source aliases are not renumbered; reusable shape/texture payloads are not copied again. The overlay contains 512 additional canonical resources, 499 new static objects, seven independent materials and six new Forest aliases.

| Gate | Actual status |
|---|---|
| Source/road preservation, registry continuity | Verified offline |
| Canonical serialization/reference closure | Verified offline for emitted overlay over pinned baseline |
| Repeat build | 531 files byte-identical, including reports/registry/overlay |
| Regional geometry, zones, parcels, placements | Implemented and generated |
| Source-boundary continuity | **Blocked: 21 conflicts, ten competing frozen constraints** |
| Driver-view terrain envelope | **Incomplete: initial buffer and 124/168 risk rays** |
| Full source scenery/canopy intersection and interpolation-error limits | Open mandatory verification |
| Native rendering, new Forest aliases, off-road contact, performance | Unknown; no new game run |

The immediate next implementation should address source-qualified generated-only collars, then view-derived regional envelope/refinement and complete geometric clearance. Roadside ditches, access tracks and fine parcel boundaries remain limited; no unsupported hydrology is invented. These are engineering tasks, not questions requiring a final artistic layout now.

No full playable P4 ZIP or `P4_0_RUNTIME_PROPOSAL.md` is produced while mandatory gates fail. No assets were staged, no game launched, no profiles/installation/settings touched and no old evidence or generated output deleted. A future useful combined landscape session should include the four still-missing planar views, original-road preservation and newly qualified method-specific terrain observations. It must not reuse the previous exact Z=0 query pattern or consumed starts.
