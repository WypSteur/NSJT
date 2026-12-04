# P3.5 — Class-qualified defaults and complete rigid placement

2026-11-26. **Observed:** BeamNG0.40.6 P34 supplied five native constructor witnesses. **Verified by test:** the new compiler consumes only their class/field-qualified evidence. **Unknown:** native registration/rendering/contact of the newly rotated complete world has not been tested.

The immutable evidence is `D:\NotSoJapanToge_RuntimeEvidence\p34_terrain02\recovery_diagnostic01\observations.local.json`, SHA-256 `5cd14ad4b8a5db995e5ff1fcb1a90d50bf15fc4b47086e98a2399d744c620deb`. The compiler fails closed on a changed evidence file. It does not reinterpret P34's failed terrain-yaw result as a missing-default failure.

| Witness class | Actual observations | Permitted use |
|---|---|---|
| TSStatic, two witnesses | Omitted position returned origin; omitted rotation returned identity | These exact omitted fields on retained TSStatic instances |
| SFXEmitter, two witnesses | Omitted position returned origin; omitted rotation returned identity; authored scale100 retained | Class-specific evidence available; existing shared rain/thunder emitters remain one world owner and do not consume stage-local defaults |
| SFXSpace, one witness | Authored position retained; omitted rotation returned identity | Missing rotation only; never infer a missing SFXSpace position |

The resulting source disposition contains 1,273 spatial records consuming observed defaults: 1,270 TSStatic rotation fields, 1,264 TSStatic position fields and three SFXSpace rotations. Counts overlap within records. Source omissions remain in the ledger. No field is filled globally across unrelated classes.

## Transform dispatch

For each retained stage-local spatial record, recover its **source-local** point and matrix from the original ZIP, not by inverse-transforming a rounded previous world position. With the selected source anchor `[0,0]`, apply `p_world = Rz(yaw) p_source + translationXYZ`, and the frozen P33 row-major matrix convention `M_world = Rz(yaw) M_source`. Retain authored scale and every other canonical nontransform field, including omitted collision fields. The slightly nonidentity authored terrain basis is baked into the new plane vertices, not normalized and not applied twice.

The exact technical placements remain:

| Stage | TranslationXYZ(m) | Yaw(degrees) | Stage scale |
|---|---|---:|---:|
| Akina | `[-9440.535050117756,49.0582584380536,0]` | −0.2147142705823267 |1 |
| Akagi | `[-1937.9754357450165,2682.166562877188,688.008350025001]` | −0.7209316360563326 |1 |

No pitch, roll, regrading or source geometry edit is introduced. Matrix math is statically verified; this is not independent native proof of the full serialized orientation convention.

- **TSStatic, spawns, spotlights, local emitters/spaces:** explicit source position/matrix or qualified observed default. Unwitnessed missing fields reject.
- **PointLight:** preserve an omitted rotation; it is documented as omnidirectional. Transform its authored position. This does not establish a generic omitted-orientation default for SpotLight or other classes. [Official light class documentation](https://documentation.beamng.com/modding/levels/level_classes/lights/).
- **DecalRoad:** transform all1,782 original nodeXYZ values independently; preserve all widths/order and serialized source object fields. These nodes are world-coordinate geometry, not children moved by a SimGroup. No MeshRoad node interpretation is applied.
- **Forest:** transform all69,337 item positions and matrices from the source placements, retain all35 type-file relationships and each item's scale/ctxid/other metadata. Do not move the Forest manager as a substitute. [Official forest file format](https://documentation.beamng.com/modding/levels/level_formats/forest/).
- **Sites/parking:** preserve all97 records, metadata and scales. Transform positions and compose world yaw with original xyzw quaternion without normalizing source authored values. Both retained locations/zones arrays are empty; nonempty unsupported dialects reject.
- **SimGroup:** organizational only. No assumption that it transforms world-coordinate children; unexpected spatial group fields reject.
- **Global environment/audio:** retain existing Akina-owned unification and the12 inactive Akagi world-owner dispositions. Three clouds, one LevelInfo/sky/time/weather/Forest/wind owner; no second CK controller. Rain/thunder global ownership is explicit rather than accidental stage-local displacement.

Actual-source automated comparisons cover all2,395 transformed spatial source records (Akina1,021; Akagi1,374),2,382 effective matrices,1,782 AI nodes,97 parking positions and every forest item. Four original spawn definitions remain. The source ledger still accounts for all2,448 records, including the20 source groups,11 retained world-owned records,12 unified Akagi records,eight approved shells andtwo terrain proposals. No source record is silently dropped to satisfy these counts.
