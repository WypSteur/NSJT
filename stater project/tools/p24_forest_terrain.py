"""Source-preserving Akina forest and terrain compiler (private, no runtime I/O).

The caller owns resource registration and the one Forest/TerrainBlock scene
records. This module reads immutable sources, verifies the existing P2.2
preparation, and returns deterministic bytes; it never stages or starts BeamNG.
TerrainMaterial is a distinct resource class, not a mesh Material.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import struct
import zipfile


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT.parent / "Initial D The Arcade Map Ports/gameproject_akina_day_dry.zip"
PREPARED = ROOT / "build/p22/preparation02/control"
SOURCE_SHA256 = "77c4c49f70443f873c80d9c72af1a91ca44df4eca89817fd18d6e6d4d27d4b4e"
SOURCE_LEVEL = "levels/gameproject_akina_day_dry/"
DEFINITION_MEMBER = SOURCE_LEVEL + "art/forest/managedItemData.json"
TERRAIN_MEMBER = SOURCE_LEVEL + "terrain.ter"
TERRAIN_METADATA_MEMBER = SOURCE_LEVEL + "terrain.terrain.json"
TERRAIN_MATERIAL_MEMBER = SOURCE_LEVEL + "art/terrain/main.materials.json"
FOREST_DOC = "https://documentation.beamng.com/modding/levels/level_formats/forest/"
TERRAIN_DOC = "https://documentation.beamng.com/modding/levels/level_formats/terrain/"
TERRAINBLOCK_DOC = "https://documentation.beamng.com/modding/levels/level_classes/terrainblock/"
EXPECTED = {"forest_placements": 44024, "forest_types": 20, "forest_files": 20,
            "forest_managers": 1, "terrain_blocks": 1}
IDENTITY_FIELDS = {"name", "internalName", "shapeFile"}
# Deliberately explicit. A new path-bearing field needs a typed handler.
TERRAIN_TEXTURE_FIELDS = {"diffuseMap", "normalMap", "detailMap", "macroMap",
                          "baseColorBaseTex", "baseColorDetailTex", "baseColorMacroTex",
                          "normalBaseTex", "normalDetailTex", "normalMacroTex",
                          "roughnessBaseTex", "roughnessDetailTex", "roughnessMacroTex",
                          "aoBaseTex", "aoDetailTex", "aoMacroTex",
                          "heightBaseTex", "heightDetailTex", "heightMacroTex"}


def _sha(payload):
    return hashlib.sha256(payload).hexdigest()


def _file_sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def normalize_path(value):
    return str(value).replace("\\", "/").lstrip("/").casefold()


def _json_bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8")


def _json(payload):
    return json.loads(payload.decode("utf-8-sig"))


def _lines(payload):
    return [(number, json.loads(line)) for number, line in
            enumerate(payload.decode("utf-8-sig").splitlines(), 1) if line.strip()]


def _prepared_name(key):
    return "p22_akina_" + _sha(("forest:" + key).encode())[:20]


def _definition_name(key, names, kind):
    value = names.get((kind, key), names.get(kind + ":" + key, names.get(key)))
    if value is None:
        value = "NSJT_AKINA_" + kind.upper() + "_" + _sha(key.encode())[:20]
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value):
        raise ValueError(f"Invalid canonical {kind} identity for {key}: {value!r}")
    return value


def _canonical_asset(source, asset_paths, level):
    normalized = {}
    for key, value in asset_paths.items():
        k = normalize_path(key)
        if k in normalized and normalized[k] != value:
            raise ValueError("Conflicting case-normalized asset mapping: " + str(key))
        normalized[k] = value
    target = normalized.get(normalize_path(source))
    if not isinstance(target, str) or not target:
        raise ValueError("Unresolved required resource path: " + source)
    target = "/" + target.replace("\\", "/").lstrip("/")
    parts = PurePosixPath(target).parts
    if ".." in parts or "." in parts or not target.startswith("/levels/" + level + "/"):
        raise ValueError("Resource must resolve inside the canonical current level: " + target)
    return target


def parse_terrain(payload):
    """Read only the encountered v9 schema, including its length-prefixed names."""
    if len(payload) < 9 or payload[0] != 9:
        raise ValueError("Only verified source terrain v9 is supported")
    size = struct.unpack_from("<I", payload, 1)[0]
    if size != 256:
        raise ValueError("Unexpected Akina terrain grid size")
    count = size * size
    offset = 5 + count * 3
    if len(payload) < offset + 4:
        raise ValueError("Truncated terrain height/layer arrays")
    heights = struct.unpack_from("<" + "H" * count, payload, 5)
    layers = payload[5 + count * 2:offset]
    material_count = struct.unpack_from("<I", payload, offset)[0]
    if material_count > 254:
        raise ValueError("Unsupported terrain material count")
    offset += 4
    names = []
    for _ in range(material_count):
        if offset >= len(payload):
            raise ValueError("Truncated terrain material name")
        length = payload[offset]
        offset += 1
        if offset + length > len(payload):
            raise ValueError("Truncated terrain material name")
        names.append(payload[offset:offset + length].decode("utf-8"))
        offset += length
    if offset != len(payload):
        raise ValueError("Unrecognized terrain trailing data")
    if any(index != 255 and index >= material_count for index in layers):
        raise ValueError("Invalid terrain layer material index")
    return {"version": 9, "size": size, "height_sample_count": count,
            "stored_height_u16_min": min(heights), "stored_height_u16_max": max(heights),
            "layer_histogram": {str(k): layers.count(k) for k in sorted(set(layers))},
            "material_count": material_count, "material_names": names,
            "sha256": _sha(payload), "size_bytes": len(payload)}


def _path_values(value, field=""):
    if isinstance(value, dict):
        for key, child in value.items():
            yield from _path_values(child, field + "." + str(key) if field else str(key))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from _path_values(child, f"{field}[{index}]")
    elif isinstance(value, str) and ("/" in value or "\\" in value):
        yield field, value


def _load_source(source_zip, verify_source_hash=True):
    source_zip = Path(source_zip or SOURCE)
    digest = _file_sha(source_zip)
    if verify_source_hash and digest != SOURCE_SHA256:
        raise ValueError("Immutable Akina source archive hash mismatch")
    with zipfile.ZipFile(source_zip) as archive:
        members = {normalize_path(n): n for n in archive.namelist()}
        if len(members) != len(archive.namelist()):
            raise ValueError("Case-ambiguous source archive members")
        payloads = {member: archive.read(members[normalize_path(member)]) for member in
                    (DEFINITION_MEMBER, TERRAIN_MEMBER, TERRAIN_METADATA_MEMBER, TERRAIN_MATERIAL_MEMBER)}
        definitions = _json(payloads[DEFINITION_MEMBER])
        forest_files = []
        for member in sorted(archive.namelist()):
            if member.endswith(".forest4.json"):
                payload = archive.read(member)
                forest_files.append({"member": member, "payload": payload, "records": _lines(payload)})
        scene = []
        for member in sorted(archive.namelist()):
            if member.endswith("items.level.json"):
                for line, record in _lines(archive.read(member)):
                    if record.get("class") in {"Forest", "TerrainBlock"}:
                        scene.append({"member": member, "line": line, "record": record})
    return {"source_zip": str(source_zip), "source_sha256": digest, "members": members,
            "definitions": definitions, "forest_files": forest_files, "scene": scene,
            "payloads": payloads, "terrain": parse_terrain(payloads[TERRAIN_MEMBER]),
            "terrain_metadata": _json(payloads[TERRAIN_METADATA_MEMBER]),
            "terrain_materials": _json(payloads[TERRAIN_MATERIAL_MEMBER])}


def _verify_preparation(source, prepared_dir):
    """Compare every placement/type back to originals, not only advertised totals."""
    prepared = Path(prepared_dir or PREPARED)
    manifests = json.loads((prepared / "manifests/akina_forest_sources.json").read_text(encoding="utf-8"))
    placements = _lines((prepared / "prepared_forest.jsonl").read_bytes())
    definitions = json.loads((prepared / "prepared_forest_types.json").read_text(encoding="utf-8"))
    expected_defs = {}
    for key, definition in source["definitions"].items():
        value = copy.deepcopy(definition)
        value["name"] = value["internalName"] = _prepared_name(key)
        expected_defs[_prepared_name(key)] = value
    if definitions != expected_defs:
        raise ValueError("Prepared forest definitions differ from immutable source")
    expected_manifests = []
    index = 0
    for file in source["forest_files"]:
        expected_manifests.append({"member": file["member"], "offset": index,
                                   "count": len(file["records"]), "sha256": _sha(file["payload"])})
        for _, original in file["records"]:
            expected = copy.deepcopy(original)
            if original.get("type") not in source["definitions"]:
                raise ValueError("Source placement references missing forest type")
            expected["type"] = _prepared_name(original["type"])
            if index >= len(placements) or placements[index][1] != expected:
                raise ValueError(f"Prepared forest placement differs at stable index {index}")
            index += 1
    if index != len(placements):
        raise ValueError("Prepared forest placement count loss/addition")
    if manifests != expected_manifests:
        raise ValueError("Prepared source forest file ranges/hashes differ")
    terrain_manifests = json.loads((prepared / "manifests/akina_terrain.json").read_text(encoding="utf-8"))
    if len(terrain_manifests) != 1 or terrain_manifests[0]["sha256"] != source["terrain"]["sha256"]:
        raise ValueError("Prepared terrain provenance differs")
    actual = {"forest_placements": index, "forest_types": len(definitions),
              "forest_files": len(source["forest_files"]),
              "forest_managers": sum(s["record"]["class"] == "Forest" for s in source["scene"]),
              "terrain_blocks": sum(s["record"]["class"] == "TerrainBlock" for s in source["scene"])}
    if actual != EXPECTED:
        raise ValueError("Incomplete source forest/terrain scope: " + repr(actual))
    return actual


def inspect_requirements(source_zip=None, prepared_dir=None, *, verify_source_hash=True):
    """Return typed source definitions and dependencies for the caller's registry.

    Every terrain dictionary entry is returned, including the conflicting stale
    duplicate. This function does not decide that a missing texture is inactive.
    """
    source = _load_source(source_zip, verify_source_hash)
    counts = _verify_preparation(source, prepared_dir)
    references, definitions = [], []
    for index, (key, definition) in enumerate(source["definitions"].items()):
        definitions.append({"kind": "forest_type", "source_member": DEFINITION_MEMBER,
                            "source_key": key, "source_index": index, "definition": definition})
        for field, value in _path_values(definition):
            if field != "shapeFile":
                raise ValueError("Unhandled forest definition resource field: " + field)
            references.append({"source_member": DEFINITION_MEMBER, "source_key": key,
                               "field": field, "source_path": value, "kind": "shape", "required": True,
                               "source_member_exists": normalize_path(value) in source["members"]})
    for index, (key, definition) in enumerate(source["terrain_materials"].items()):
        if definition.get("class") not in {"TerrainMaterial", "TerrainMaterialTextureSet"}:
            raise ValueError("Unhandled terrain definition class")
        definitions.append({"kind": "terrain_material" if definition["class"] == "TerrainMaterial" else
                            "terrain_texture_set", "source_member": TERRAIN_MATERIAL_MEMBER,
                            "source_key": key, "source_index": index, "definition": definition})
        for field, value in _path_values(definition):
            if field not in TERRAIN_TEXTURE_FIELDS:
                raise ValueError("Unhandled terrain material resource field: " + field)
            references.append({"source_member": TERRAIN_MATERIAL_MEMBER, "source_key": key,
                               "field": field, "source_path": value, "kind": "texture", "required": True,
                               "source_member_exists": normalize_path(value) in source["members"]})
    references.append({"source_member": TERRAIN_METADATA_MEMBER, "field": "datafile",
                       "source_path": source["terrain_metadata"]["datafile"], "kind": "terrain",
                       "required": True, "source_member_exists": True})
    metadata = []
    for field, value in _path_values(source["terrain_metadata"]):
        if field == "datafile":
            continue
        if field != "heightmapImage":
            raise ValueError("Unhandled terrain metadata resource field: " + field)
        metadata.append({"source_member": TERRAIN_METADATA_MEMBER, "field": field,
                         "source_path": value, "required": False,
                         "disposition": "retained-source-metadata-only",
                         "reason": "Optional/exported image; .ter is the native height input",
                         "evidence": TERRAIN_DOC,
                         "source_member_exists": normalize_path(value) in source["members"]})
    for scene in source["scene"]:
        for field, value in _path_values(scene["record"]):
            if scene["record"]["class"] != "TerrainBlock" or field != "terrainFile":
                raise ValueError("Unhandled forest/terrain scene resource field: " + field)
            if normalize_path(value) != normalize_path(TERRAIN_MEMBER):
                raise ValueError("Unexpected terrain scene binary association")
    return {"schema_version": "p24-forest-terrain-requirements-1", "counts": counts,
            "source_archive_sha256": source["source_sha256"], "definitions": definitions,
            "asset_references": references, "metadata_references": metadata,
            "terrain_material_names": source["terrain"]["material_names"], "material_names": [],
            "source_scene_resources": copy.deepcopy(source["scene"]), "terrain": source["terrain"]}


def compile_forest_terrain(asset_paths, resource_names=None, level="not_so_japan_toge", *,
                           source_zip=None, prepared_dir=None,
                           provenance_only_terrain_definitions=None, verify_source_hash=True,
                           defer_terrain_registration=False):
    """Compile exact complete forest and terrain resources into an in-memory map.

    asset_paths maps source VFS paths (case/slash insensitive) to canonical
    /levels/<level>/ paths. resource_names accepts (kind,key), 'kind:key', or
    source key; distinct classes never share implicit registration. The caller
    registers returned terrain_material_definitions once in its material bridge.

    A conflicting source terrain dictionary entry can only be excluded with an
    explicit {source_key: {reason: ..., evidence: ...}} disposition. Missing
    runtime paths otherwise fail closed. Such exclusion remains visible in the
    report and is not a claim that source native behavior was verified.
    defer_terrain_registration preserves every definition as blocked provenance,
    emits no active TerrainMaterial, and marks the output unready. It exists for
    a reviewable blocked engineering tree, never a complete/runtime candidate.
    """
    if not re.fullmatch(r"[a-z0-9_]+", level):
        raise ValueError("Invalid canonical level identifier")
    resource_names = resource_names or {}
    dispositions = provenance_only_terrain_definitions or {}
    if defer_terrain_registration and dispositions:
        raise ValueError("Deferred terrain registration cannot also exclude a source definition")
    source = _load_source(source_zip, verify_source_hash)
    counts = _verify_preparation(source, prepared_dir)
    requirements = inspect_requirements(source_zip, prepared_dir, verify_source_hash=verify_source_hash)
    if set(dispositions) - set(source["terrain_materials"]):
        raise ValueError("Unknown terrain definition disposition")
    files, type_mapping, output_definitions, definition_ledger = {}, {}, {}, []
    for index, (key, definition) in enumerate(source["definitions"].items()):
        name = _definition_name(key, resource_names, "forest_type")
        if name in output_definitions:
            raise ValueError("Forest definitions may not be merged by a resource-name collision")
        out = copy.deepcopy(definition)
        out["name"] = out["internalName"] = name
        out["shapeFile"] = _canonical_asset(definition["shapeFile"], asset_paths, level)
        if {k: v for k, v in out.items() if k not in IDENTITY_FIELDS} != {
                k: v for k, v in definition.items() if k not in IDENTITY_FIELDS}:
            raise ValueError("Forest nonidentity field changed")
        output_definitions[name] = out
        type_mapping[key] = name
        definition_ledger.append({"source_member": DEFINITION_MEMBER, "source_index": index,
                                  "source_key": key, "source_name": definition.get("name"),
                                  "source_internalName": definition.get("internalName"),
                                  "canonical_name": name, "source_shape": definition["shapeFile"],
                                  "canonical_shape": out["shapeFile"],
                                  "preserved_nonidentity_sha256": _sha(_json_bytes({k: v for k, v in
                                      definition.items() if k not in IDENTITY_FIELDS}))})
    prefix = "levels/" + level + "/"
    definition_path = prefix + "art/forest/managedItemData.json"
    files[definition_path] = _json_bytes(output_definitions)
    ledger, file_ledger, stable_index = [], [], 0
    for file in source["forest_files"]:
        # Filename and type stem agree for the native resource-checker convention.
        original_stem = PurePosixPath(file["member"]).name.removesuffix(".forest4.json")
        if original_stem not in type_mapping:
            raise ValueError("Unknown source forest placement file/type association")
        output_path = prefix + "forest/" + type_mapping[original_stem] + ".forest4.json"
        output_lines = []
        source_lines = file["payload"].decode("utf-8-sig").splitlines()
        start = stable_index
        for output_line, (source_line, original) in enumerate(file["records"], 1):
            if original.get("type") not in type_mapping:
                raise ValueError("Unresolved source forest placement type")
            out = copy.deepcopy(original)
            out["type"] = type_mapping[original["type"]]
            # Replacing only the string token preserves all attribute bytes,
            # positions, rotation, scale, ctxid, unknown fields and source order.
            source_text = source_lines[source_line - 1]
            pattern = r'("type"\s*:\s*)' + re.escape(json.dumps(original["type"]))
            output_text, replaced = re.subn(pattern, lambda m: m.group(1) + json.dumps(out["type"]), source_text)
            if replaced != 1 or json.loads(output_text) != out:
                raise ValueError("Forest type token replacement is ambiguous")
            output_lines.append(output_text + "\n")
            ledger.append({"stable_index": stable_index, "source_member": file["member"],
                           "source_line": source_line, "output_member": output_path,
                           "output_line": output_line, "source_type": original["type"],
                           "canonical_type": out["type"],
                           "preserved_attributes_sha256": _sha(_json_bytes({k: v for k, v in
                               original.items() if k != "type"}))})
            stable_index += 1
        files[output_path] = "".join(output_lines).encode("utf-8")
        file_ledger.append({"source_member": file["member"], "source_sha256": _sha(file["payload"]),
                            "canonical_member": output_path, "canonical_sha256": _sha(files[output_path]),
                            "stable_index_start": start, "count": len(output_lines)})
    if stable_index != counts["forest_placements"] or len(file_ledger) != counts["forest_files"]:
        raise ValueError("Complete forest output count loss")

    terrain_path = _canonical_asset("/" + TERRAIN_MEMBER, asset_paths, level)
    if not terrain_path.endswith(".ter"):
        raise ValueError("Canonical terrain binary must retain .ter extension")
    files[terrain_path.lstrip("/")] = source["payloads"][TERRAIN_MEMBER]
    terrain_metadata = copy.deepcopy(source["terrain_metadata"])
    if terrain_metadata.get("materials") != source["terrain"]["material_names"]:
        raise ValueError("Terrain metadata/binary material lookup mismatch")
    terrain_metadata["datafile"] = terrain_path
    # Retain the exact source pointer in the report, but never activate a stale
    # foreign-level authoring reference in the self-contained current level.
    terrain_metadata.pop("heightmapImage", None)
    metadata_path = terrain_path[:-4] + ".terrain.json"
    files[metadata_path.lstrip("/")] = _json_bytes(terrain_metadata)
    terrain_definitions, terrain_definition_ledger = {}, []
    resolved_internal_names = set()
    for key, definition in source["terrain_materials"].items():
        if defer_terrain_registration:
            terrain_definition_ledger.append({"source_key": key, "source_member": TERRAIN_MATERIAL_MEMBER,
                                              "source_definition": copy.deepcopy(definition),
                                              "disposition": "blocked-pending-typed-registration",
                                              "reason": "Duplicate ASPHALT lookup and unresolved source texture require supported disposition",
                                              "canonical_name": _definition_name(key, resource_names, "terrain_material")})
            continue
        if key in dispositions:
            entry = dispositions[key]
            if not isinstance(entry, dict) or not entry.get("reason") or not entry.get("evidence"):
                raise ValueError("Terrain provenance-only disposition needs explicit reason and evidence")
            terrain_definition_ledger.append({"source_key": key, "source_member": TERRAIN_MATERIAL_MEMBER,
                                              "source_definition": definition,
                                              "disposition": "explicit-provenance-only", **entry})
            continue
        kind = "terrain_material" if definition["class"] == "TerrainMaterial" else "terrain_texture_set"
        name = _definition_name(key, resource_names, kind)
        out = copy.deepcopy(definition)
        out["name"] = name
        # Binary lookup names are immutable. Namespacing this field would require
        # changing the source .ter; using an ordinary Material alias cannot fix it.
        for field, path in _path_values(definition):
            if field not in TERRAIN_TEXTURE_FIELDS:
                raise ValueError("Unhandled terrain material path field: " + field)
            out[field] = _canonical_asset(path, asset_paths, level)
        internal = out.get("internalName")
        if internal in resolved_internal_names:
            raise ValueError("Ambiguous duplicate TerrainMaterial internalName needs explicit disposition: " + str(internal))
        resolved_internal_names.add(internal)
        if name in terrain_definitions:
            raise ValueError("Canonical terrain resource name collision")
        terrain_definitions[name] = out
        terrain_definition_ledger.append({"source_key": key, "source_member": TERRAIN_MATERIAL_MEMBER,
                                          "canonical_name": name, "canonical_internalName": internal,
                                          "disposition": "canonical-typed-definition",
                                          "preserved_binary_lookup": internal in source["terrain"]["material_names"]})
    if not defer_terrain_registration and not set(source["terrain"]["material_names"]).issubset(resolved_internal_names):
        raise ValueError("Terrain binary material names have no typed TerrainMaterial definition")
    report = {"schema_version": "p24-forest-terrain-1", "status": "Verified by static source comparison",
              "ready": not defer_terrain_registration,
              "terrain_registration_deferred": bool(defer_terrain_registration),
              "blockers": ([{"code": "TERRAIN_TYPED_REGISTRATION_UNRESOLVED",
                             "reason": "Both source TerrainMaterial entries retained without choosing a winner; duplicate ASPHALT internalName and missing st_kamuro_judge diffuseMap remain unresolved",
                             "source_member": TERRAIN_MATERIAL_MEMBER,
                             "required_references": [entry for entry in requirements["asset_references"]
                                                     if entry["source_member"] == TERRAIN_MATERIAL_MEMBER]}]
                           if defer_terrain_registration else []),
              "runtime_verified": False, "level": level, "source_archive_sha256": source["source_sha256"],
              "counts": counts, "omitted_forest_placements": 0, "forest_definitions": definition_ledger,
              "forest_files": file_ledger, "forest_placements": ledger,
              "terrain": {**source["terrain"], "canonical_member": terrain_path.lstrip("/"),
                          "binary_byte_identical": True, "source_metadata": source["terrain_metadata"],
                          "canonical_metadata_member": metadata_path.lstrip("/"),
                          "metadata_references": requirements["metadata_references"],
                          "material_definitions": terrain_definition_ledger,
                          "scene_records": [s for s in source["scene"] if s["record"]["class"] == "TerrainBlock"],
                          "documented_flat_height_m": 0,
                          "native_maxHeight_zero_behavior": "Unknown; no runtime launch performed",
                          "near_identity_rotation": "Preserved; not rounded or normalized"},
              "ownership": {"forest_manager": "theForest", "forest_manager_count": 1,
                            "terrain_block_count": 1, "scene_records_emitted_here": 0,
                            "scene_owner": "caller", "forest_current_level_discovery": FOREST_DOC},
              "official_references": [FOREST_DOC, TERRAIN_DOC, TERRAINBLOCK_DOC],
              "runtime_unknowns": ["full forest discovery/appearance/wind/contact",
                                   "native maxHeight=0 terrain behavior/alignment/contact",
                                   "typed TerrainMaterial registration and source duplicate behavior"]}
    if _file_sha(source_zip or SOURCE) != source["source_sha256"]:
        raise ValueError("Source archive changed during forest/terrain compilation")
    return {"files": files, "report": report, "terrain_material_definitions": terrain_definitions,
            "forest_type_names": type_mapping,
            "scene_resource_rewrites": {"/" + TERRAIN_MEMBER: terrain_path}}
