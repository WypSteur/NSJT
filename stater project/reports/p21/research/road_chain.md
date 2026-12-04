# P2.1 independent road-chain investigation

**Observed, static only:** Source ZIP JSONL and COLLADA were read in memory. No source extraction, installation/profile edit, game launch, or supplied Lua execution was performed. `road_chain.json` stores exact source scene records, asset/ZIP hashes, material/texture candidate chains and triangle-supported inspection anchors. Both current ZIP SHA-256 values match P0/P1 pins.

## Smallest meaningful selected chain

Use the first numbered roadway shape **and its separate road-marking overlay** in each pilot. All four shapes have one normal geometry instance at `base00/start01/node_a400`, metre units, Z_UP and identity internal and serialized scene transforms. They are not nested `colmesh` geometry. Original names/case spelling are preserved in the JSON report.

| Pilot | Asset suffix | Source exported JSONL line | Triangles | Original collisionType | Original isRenderEnabled | Slots |
|---|---|---:|---:|---|---|---|
| Akina | `sm_akina_dry_road_00_0a4b6d79_01ad46b0.dae` | 673 | 40 | Visible Mesh Final | false | MI_akina_dry_road_00 |
| Akina | `sm_akina_dry_roadline_00_579f59ef_516383a2.dae` | 733 | 120 | None | false | MI_akina_dry_roadline_00 / _01 |
| Akagi | `sm_akagi_dry_road_00_6a158619_61066039.dae` | 1084 | 816 | Visible Mesh Final | false | MI_akagi_dry_road_00 / _01 / _02 |
| Akagi | `sm_akagi_dry_roadlinea_00_4d4fb694_1d232bd6.dae` | 1144 | 683 | Visible Mesh Final | false | MI_akagi_dry_roadLine_00 |

Roads are under each source level's `art/gameproject/` shape/course directories; materials are in that level's `art/gameproject/unrealengine.materials.json`. The Akina chain reaches 3 material definitions / 13 distinct cooked DDS candidates; Akagi reaches 4 / 17. Original material references use PNG paths with mixed case, while package candidates are same-stem lowercase DDS. This is a candidate resolution chain, not proof of actual texture binding. Material ground types are Akina road ASPHALT_OLD; Akagi road00/02 ASPHALT_OLD and road01 CONCRETE; both overlays omit groundType. Do not silently assign one to overlays.

**Important observed overlap:** At Akagi source XY [1996.26392, 1900.34314], roadway height is 463.2797963051174 m and roadline height 463.28960392254584 m. The separate marking overlay sits about 9.808 mm above and is itself serialized Visible Mesh Final. Its contact precedence is Unknown. Omitting it or changing its collision mode would simplify the actual source relationship. Akina's noncolliding marking at source XY [69.5515442,58.9617691] sits 0.01 m above the road.

## Rendering uncertainty

Every serialized original TSStatic sets isRenderEnabled:false: Akina 1,008 / 1,008, Akagi 1,354 / 1,354. This includes scenery seen in accepted runtime screenshots. No source mainlevel.lua mention of isRenderEnabled was found. No road_00 shape reference exists in either stage's forest4 files or managedItemData; those contain foliage families. No separate road render representation was identified in the supplied records. **Unknown:** whether isRenderEnabled has the assumed engine meaning in this source/import path, and how rendering was enabled in the original runtime.

**Proposed:** preserve the road/marking scene settings in the faithful control; verify engine field semantics separately. If rendering requires a second isRenderEnabled:true instance, identify it explicitly as a generated diagnostic render instance, retain the source-configured collision instance, and disable collision on the diagnostic duplicate. Never call this an unchanged reproduction of original scene data or proof of unchanged original runtime behavior. Do not alter DAE bytes or slots.

## Separate whole-stage collision is not a prerequisite at these patches

Akina `collsision.dae` is serialized at [975.833984,1590.45239,862.367004]; its transformed XY min is [104.316984,283.91039], disjoint from road00 XY max [97.22869,87.24703]. Akagi `collision.dae`, serialized at [1431.11401,624.244995,237.389999], has transformed Y max 1786.654995, below road00 Y min1835.29. Those whole-stage colmesh AABBs cannot cover these patches. Neither should be added as a substitute collider for road00. Other source scene objects are deliberately excluded from this minimal probe so they cannot mask road collision.

At the chosen Akina anchor, a mountain underside is about 18.9 m below and noncolliding, the road is 1130.02 m, and the noncolliding marking is1130.03 m. At Akagi anchor, only selected road and marking cross that XY among colliding scene mesh hits; the noncolliding satellite map is above at597.605 m. These are static triangle intersections, not contact measurements. No template terrain/support floor should remain under the selected roads.

## Triangle-supported interior anchors

Akina source [69.5515442,58.9617691,1130.02], road triangle26, barycentric [.39197460363878955,.0062187296576072665,.6018066667036032], normal[0,0,1]. Static semantic road-width cross section5.59882062366486 m. Local route hint42.731012° from+X. Akagi source [1996.26392,1900.34314,463.2797963051174], road triangle124, barycentric [.7158324785133189,.2766212936260558,.007546227860625357], normal[-.00166596,-.09425806,.9955464], route hint-87.771713° from+X. AI data nominated XY and direction; actual triangle intersection establishes support. Neither anchor certifies vehicle spawn clearance/orientation, driving width or a safe maneuver zone. BeamNG vehicle forward/yaw conventions must be verified before deriving a SpawnSphere rotation.

## Dry-controller findings

Neither onClientStartMission calls setDryWetMaterials: Akina lines188–233; Akagi179–211. Both initialize isWet=0. Startup loads recorded wetmat tables, emissive data, cubemap and lights. Dry/wet material writes occur in weather UI and editor hooks. Dry restoration uses saved v[3] groundType values, with ASPHALT (Akina) / ASPHALT_OLD (Akagi) fallback only for empty/0 saved values; it does not generally replace all source road ground types. No setDryWetMaterials/Switching Materials entry was found in either completed baseline log; Akina's unrelated initializeEmissive entries must not be confused with road-ground changes. No packaged groundmodel definitions were found in P1. **Unknown:** actual runtime material groundType and wheel-selected ground model. Omitting source controller avoids its current-level/global-name assumptions but does not establish full physical equivalence.

## Boundary

**Proposed readiness:** a two-shape source chain per pilot is sufficient for a meaningful bounded road/marking material/contact experiment, subject to resolving original render-field semantics and actual foreign-level material registration. This does not establish whole-stage coexistence, wet-weather behavior, barriers, ground-model contact precedence, controller parity or physics preservation. No runtime action is authorized by this research file.
