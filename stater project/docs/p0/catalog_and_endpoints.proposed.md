# Proposed — catalog and endpoint contract, P0 draft 1

This is a project data contract, not a BeamNG file format or API. It extends the ideas in `schemas/stage.sample.json` without changing that file. `catalog.proposed.json` seeds the 12 observed sources/stages and four pilot inspection candidates. It is deliberately incomplete as an asset catalog; the inventory retains all member paths. No endpoint has been measured.

## Proposed — common rules

- Root: `schema_version: "p0-draft-1"`, `status: "Proposed"`, `sources: Source[]`, `assets: Asset[]`, `stages: Stage[]`.
- Interpretive claims use an evidence object: `{status, value, evidence_refs, method, uncertainty}`. Identity fields and directly inventoried base metadata inherit their record's evidence references; unvalidated frames/policies are explicitly labeled as unknown/proposed. `status` is exactly `Observed`, `Verified by test`, `Proposed`, or `Unknown`. References point to a local report plus archive/member and optional object name/line. Unknown scalar/vector/matrix values are `null`; unknown collections are empty with an explicit unknown reason.
- Archive and member paths preserve original spelling. Also store a slash-normalized, lowercase comparison key for conflict detection. The comparison key is not a replacement runtime path. ZIP member lookup must detect duplicates before using a key.
- Identity: source ID is the archive SHA-256; asset ID is source SHA-256 plus exact member path. A later member SHA-256 strengthens byte identity. CRC32+size is only a heuristic; never deduplicate solely on it. IDs do not depend on display names.
- Keep metadata in the repository; raw third-party assets remain local and restricted. A catalog record is not permission to reuse its asset.

## Proposed — Source (required unless explicitly nullable)

| Field | Type / rule |
|---|---|
| `source_id` | String, archive SHA-256, unique |
| `archive_name`, `local_path` | Strings, exact local provenance |
| `archive_size_bytes`, `archive_sha256` | Nonnegative integer; 64 lowercase hexadecimal characters |
| `level_root` | Observed ZIP prefix string, trailing `/` |
| `source_url`, `declared_version` | Nullable strings; local filename is not an upstream version |
| `declared_authors` | Evidence object; attribution text is not a rights determination |
| `rights` | Separate `private_local_use`, `modification`, `redistribution`: `unknown/allowed/forbidden`; `handling: restricted-local-only/cleared/forbidden`; nullable `holders`, `permission_evidence`, `conditions`, `credits`; evidence required for any allowed action |
| `integrity_evidence_refs` | Array of before/after source hash manifest references |

## Proposed — Asset

| Field | Type / rule |
|---|---|
| `asset_id`, `source_id` | Unique string; valid Source reference |
| `member_path`, `virtual_path_key` | Exact ZIP member string and normalized comparison key |
| `format`, `kind` | Observed format/suffix and category; distinguish forest data, managed forest definitions, materials, scene JSONL, binary terrain, Lua, audio, texture, mesh |
| `size_bytes`, `zip_crc32`, `member_sha256` | Nonnegative integer, eight hexadecimal characters, nullable SHA-256 |
| `role` | Evidence object; `road-candidate/collision-candidate/scenery/vegetation/terrain/controller/unknown`, never infer drivable surface from filename alone |
| `material_bindings` | Array of `{definition_member, key, name, mapTo, mesh_slot, evidence_refs}`; nullable fields where not parsed |
| `dependencies` | Array of `{literal_reference, target_asset_id, scope, resolution, evidence_refs}`. Scope: `same-source/other-supplied-source/base-game/external/unknown`; resolution: `exact/case-only/extension-alternative/unresolved/unknown`. Do not equate unresolved with absent at runtime |
| `scene_instances` | Array of `{scene_member, object_name, object_id, parent, raw_transform, collision_fields, evidence_refs}`; nullable unknowns; retain source transform conventions explicitly |
| `rights_override` | Nullable per-asset restrictions or separate upstream origin; inherit restrictive source handling by default |
| `observations`, `unknowns` | Evidence array and string array |

Do not merge material declarations by equal `name` or `mapTo`: track definition identity separately from binding identity. Deduplication requires byte/provenance/semantic review and permission, not a name match.

## Proposed — Stage

| Field | Type / rule |
|---|---|
| `stage_id`, `display_name`, `source_id` | Stable catalog string, human label, valid Source reference |
| `local_frame` | `{frame_id, units, up_axis, handedness, forward_axis, north_reference, source_to_frame, evidence_refs}`. Values nullable. Sample COLLADA declarations go in `authored_hints`, not validated frame fields |
| `bounds` | Nullable `{frame_id, min_xyz, max_xyz, method, uncertainty, evidence_refs}`; no bounds from file sizes or map names |
| `road_asset_ids`, `collision_asset_ids` | Arrays of valid Asset IDs; mark candidates separately until verified |
| `road_representation`, `terrain_representation`, `collision_representation` | Evidence objects; describe observed configuration separately from verified behavior |
| `preservation_policy` | Rigid placement only; uniform scale fixed at 1 after unit validation; preserve road geometry, relative object placement, collision/ground-model associations and checkpoints. No final placement chosen in P0 |
| `placement` | Nullable rigid transform `{source_frame_id, world_frame_id, translation_m, rotation_matrix_3x3, approved_by, evidence_refs}`. Document row/column convention before any populated value; no speculative identity default |
| `endpoints` | Endpoint array, currently empty |
| `observations`, `unknowns` | Evidence array and string array |

## Proposed — Endpoint (P1 record, no measured instances in P0)

| Field | Type / rule |
|---|---|
| `endpoint_id`, `stage_id`, `frame_id` | Unique string, Stage reference, validated source-local frame ID |
| `role`, `travel_direction` | `entry/exit/bidirectional/candidate`; route-relative direction, not guessed compass bearing |
| `road_asset_ids`, `scene_object_refs` | Exact surface and placement evidence, not merely spawn-point names |
| `position_m` | Nullable 3-vector at road surface center; method and tolerance required when populated |
| `outward_tangent_unit`, `surface_normal_unit` | Nullable 3-vectors in that frame; nonzero unit vectors, tangent directed from stage into connector, surface normal convention documented |
| `cross_section` | `{left_edge_m, right_edge_m, drivable_width_m, lane_count, crossfall_radians, grade_radians}`; nullable vectors/numbers, widths positive when known; define left/right looking along outward tangent |
| `surface` | `{collision_asset_ids, ground_model, shoulder_policy, evidence_refs}`; unknown until inspected/tested |
| `connector_clearance` | Nullable corridor/polygon in same frame; protect source stage and scenery; no invented clearance thresholds |
| `validation` | `{status, method, tool_version, evidence_refs, position_uncertainty_m, angular_uncertainty_radians, in_game_verified, artistic_acceptance}`. `in_game_verified` is false in P0; tolerances null until measured |
| `constraints`, `unknowns` | String arrays; include endpoint ambiguity, route branching and preservation boundaries |

Proposed unknown-only example (shape illustration, not an actual stage endpoint):

```json
{
  "endpoint_id": "example-only",
  "stage_id": "gameproject_akina_day_dry",
  "frame_id": null,
  "role": "candidate",
  "travel_direction": null,
  "road_asset_ids": [],
  "scene_object_refs": [],
  "position_m": null,
  "outward_tangent_unit": null,
  "surface_normal_unit": null,
  "cross_section": {
    "left_edge_m": null, "right_edge_m": null,
    "drivable_width_m": null, "lane_count": null,
    "crossfall_radians": null, "grade_radians": null
  },
  "surface": {"collision_asset_ids": [], "ground_model": null, "shoulder_policy": null, "evidence_refs": []},
  "connector_clearance": null,
  "validation": {
    "status": "Unknown", "method": null, "tool_version": null,
    "evidence_refs": [], "position_uncertainty_m": null,
    "angular_uncertainty_radians": null, "in_game_verified": false,
    "artistic_acceptance": null
  },
  "constraints": ["Preserve original stage surfaces and relative placement"],
  "unknowns": ["No endpoint selected or measured in P0"]
}
```

Proposed acceptance checks for later implementation: unique IDs; references resolve; hash syntax; exact member exists once; nullable unknowns remain distinct from zero; frame validation precedes transforms; vectors/rotations satisfy the documented convention; no endpoint becomes approved without measurement evidence; rights and artistic gates remain separate from technical tests. No validator/importer/exporter is implemented here.
