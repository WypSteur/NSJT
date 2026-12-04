# P2.3 — Self-contained road/marking preparation

2026-11-08. **Historical static preparation, followed by completed P2.3 native Control/Pair.** Both canonical chains loaded/rendered in one mission with original declared collision/ground fields and human-confirmed basic support/rolling/steering/braking; see `P2_3_RUNTIME_RESULT.md`. Exact tire physics/ground selection and full-stage behavior remain Unknown. All three native starts are consumed; no further staging/launch is authorized. The preparation evidence below remains unchanged in substance.

## Bounded source scope

`tools/p23_roads.py`, `configs/p23_roads.json` and eight targeted tests convert exactly the four small road/marking patches accepted in P2.1. These are not whole-stage roads, a complete stage importer or a new full-stage audit. The comparison source is frozen `build/p21/release03/pair/manifest.json`, SHA-256 `5e1f757f4e3baef739b0b16070e20d63a28e4bc4e95e09fd27e3817697fd0e77`.

| Pilot / chain | Original leaf | Triangles | Authorized identity spans |
|---|---|---:|---:|
| Akina road | `sm_akina_dry_road_00_0a4b6d79_01ad46b0.dae` |40|7|
| Akina markings | `sm_akina_dry_roadline_00_579f59ef_516383a2.dae` |120|14|
| Akagi road | `sm_akagi_dry_road_00_6a158619_61066039.dae` |816|21|
| Akagi markings | `sm_akagi_dry_roadlinea_00_4d4fb694_1d232bd6.dae` |683|7|

The unchanged v2 source-span COLLADA converter supports every selected resource. It changes49 approved material identity/reference attribute values across four files. All other byte spans, geometry numeric text, hierarchy, indices, UVs, normals, colors, matrices, topology and LOD references are preserved and independently checked. No unsupported-feature relaxation or source exporter is introduced.

## Complete observed relationships

Both source road TSStatics retain `isRenderEnabled:false` and collisionType `Visible Mesh Final`; the selected road/marking chain must be tested together. Akina markings retain collisionType `None`; Akagi markings retain `Visible Mesh Final`. Original marking rendering flags and all other source fields are retained in manifests. There are no extra visibility instances, support floors or TerrainBlocks to disguise missing source contact. Decorative markings with omitted groundType keep that omission; collision-bearing materials retain exact `ASPHALT_OLD` and `CONCRETE` values. Field preservation is not proof of native contact equivalence.

Seven complete material definitions preserve all nonidentity/nontexturepath fields. Thirty-seven referenced DDS occurrences reduce to30 proven identical payloads in the pair; nonidentical definitions remain separate. Source texture bytes are unchanged. Material PNG references target their packaged cooked DDS counterparts using installed/documented conventions. No `/levels/gameproject_*` runtime references or original ZIP dependencies remain.

The persistent registry extends the accepted source-equivalent carG registry append-only:48 resources/52 source identities (33textures,9materials,6meshes). Existing canonical IDs/runtime names/output paths remain stable; aliases and provenance grow when identical resources are reused. Diagnostic red/blue overrides are never registry inputs. Only each variant's actual active asset subset is packaged.

## Technical placement and outputs

Both variants inhabit the new temporary `japan_p23_roads` level. Yaw0°, scale1; no geometry deformation. Translation vectors match accepted P2.1 placements exactly:

| Pilot | Translation metres, serialized full precision |
|---|---|
| Akina | `[-67.91882,-59.971120000000006,-1100.02]` |
| Akagi | `[-1929.15562,-1904.2666666666667,-433.6474]` |

The pair has a25m horizontal gap calculated using the combined road/marking bounds. Road-only world bounds are Akina `[-33.01279,-31.18682,29.98]..[29.30987,27.27591,30]`, Akagi `[54.42438,-68.97667,24.7996]..[72.02438,67.76333,36.3986]`. These are disconnected test patches, not an artistic layout. UUID5 scene IDs/names are deterministic and unique. Spawns preserve the accepted calibrated headings and support clearance. No connectors are built.

| Candidate under `build/p23_roads/release01` | TSStatic / materials / DDS | Triangles | ZIP bytes | SHA-256 |
|---|---|---:|---:|---|
| `control/japan_p23_roads.zip` |2 /3 /13|160|14,790,256|`6e90b4d5e17022ae3f1e68bf792369bccc3de6e426259bd56c7ffcafba2bb980`|
| `pair/japan_p23_roads.zip` |4 /7 /30|1,659|39,960,312|`0072f835053fdb9c92b3eeaf57750b140c352ca81c56e6c5f227b72f735ba12a`|

Control25 and pair48 runtime files include only the new level and its self-contained dependencies plus verified installed environment dependencies. Every output file matches repeat `release02`, including metadata, registries and ZIPs. The reused base-game declaration is conservatively broader and contains old floor-resource evidence; **actual road scene/dependency edges contain no floor**.

Per variant, inspect `manifest.json` (source→canonical materials/meshes/textures/placements/instances), `mesh_verification.json` (exact spans and numeric equality), `dependency_report.json` (typed closure), `accepted_p21_comparison.json`, `registry.json`, `files.sha256.json`. Static tests check source chains, collision/render fields, missing/altered references, geometry corruption, registry persistence, ground fields and deterministic packaging. Independent QA separately parses original/generated XML and byte complements, without invoking the converter as its preservation oracle.

```powershell
python tools/p23_roads.py build --sources "..\Initial D The Arcade Map Ports" --template "D:\SteamLibrary\steamapps\common\BeamNG.drive\content\levels\template.zip" --output build/p23_roads/<NEW_RELEASE> --base-game build/p22r/release01/base_game_dependencies.json
python tools/p23_roads.py verify build/p23_roads/release01
python tools/p23_roads.py verify build/p23_roads/release02
python -m unittest discover -s tests -p test_p23_roads.py -v
python reports/p22s_qa/verify_candidates.py
```

## Next gate

Do not promote production material isolation until actual material diagnostic evidence passes. Then request the separate road scope in `P2_3_ROADS_RUNTIME_PROPOSAL.md`: empty bootstrap, canonical Akina control, reviewed pair. Successful carG import or static equality never substitutes for road wheel contact/ground verification. Complete Akina conversion remains gated on accepted bounded road import, binding and physical behavior; full Akagi coexistence follows separately. Forest/terrain/controller/global consumers remain outside this mechanism's proven scope.

**Runtime update:** the P2.2S renderer-facing diagnostic passed for the selected canonical carG TSStatic consumers; see `P2_2S_BINDING_RESULT.md`. The source-equivalent registry/definitions remain immutable and untinted. This removes the immediate carG identity ambiguity, without granting a canonical-road contact verdict or an isolation guarantee for unrelated consumers. These road candidates remain unstaged and unlaunched; prepare their own guarded scope and request separate approval before proceeding.
