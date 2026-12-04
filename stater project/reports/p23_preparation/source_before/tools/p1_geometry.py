"""Read-only COLLADA/scene inspection; not a BeamNG importer or exporter.

Matrices multiply column vectors. COLLADA XML matrices are written row by row;
node transforms postmultiply in document order, then compose parent @ local.
Raw geometry coordinates are retained; unit/up-axis conversion is NOT implicit.
Scene rotationMatrix defaults to row-major (BeamNGpy's documented serialization).
An alternative transpose is available for independent convention checks.
"""
from __future__ import annotations

import json
import math
import xml.etree.ElementTree as ET
import numpy as np

NS = {"c": "http://www.collada.org/2005/11/COLLADASchema"}


def local_name(element):
    return element.tag.rsplit("}", 1)[-1]


def numbers(text, dtype=float):
    return np.fromstring(text or "", sep=" ", dtype=dtype)


def apply_transform(vertices, matrix):
    """Apply affine column-vector matrix; preserve arbitrary (...,3) shape."""
    points = np.asarray(vertices, dtype=float)
    mat = np.asarray(matrix, dtype=float)
    if points.shape[-1:] != (3,) or mat.shape != (4, 4):
        raise ValueError("Expected (...,3) points and a 4x4 affine matrix")
    if not np.all(np.isfinite(mat)) or not np.allclose(mat[3], [0, 0, 0, 1]):
        raise ValueError("Non-affine or nonfinite transform")
    return points @ mat[:3, :3].T + mat[:3, 3]


def scene_transform(obj, convention="row_major"):
    """Return T @ R @ S, without recursively transforming organizational groups.

    Official items.level.json documentation identifies SimGroup as organization;
    these objects have authored absolute scene positions. This function does not
    assume parent transforms behave as COLLADA node transforms.
    """
    if convention not in ("row_major", "column_major"):
        raise ValueError("Unknown scene rotation convention")
    pos = np.asarray(obj.get("position", [0, 0, 0]), dtype=float)
    scale = np.asarray(obj.get("scale", [1, 1, 1]), dtype=float)
    rot = np.asarray(obj.get("rotationMatrix", np.eye(3).ravel()), dtype=float)
    if pos.shape != (3,) or scale.shape != (3,) or rot.size != 9:
        raise ValueError("Invalid scene transform dimensions")
    rot = rot.reshape(3, 3)
    if convention == "column_major":
        rot = rot.T
    mat = np.eye(4)
    mat[:3, :3] = rot @ np.diag(scale)
    mat[:3, 3] = pos
    if not np.all(np.isfinite(mat)):
        raise ValueError("Nonfinite scene transform")
    return mat


def load_scene_records(archive):
    """Read all supplied scene JSONL members without extraction or execution.

    This inventories members, not an emulation of the game's recursive loader.
    """
    result = []
    for member in sorted(archive.namelist()):
        if not member.lower().endswith("items.level.json"):
            continue
        for line_no, line in enumerate(archive.read(member).decode("utf-8-sig").splitlines(), 1):
            if line.strip():
                item = json.loads(line)
                if not isinstance(item, dict):
                    raise ValueError(f"Nonobject scene line {member}:{line_no}")
                result.append(dict(item, _member=member, _line=line_no))
    return result


def _rotation(values):
    axis = values[:3]
    norm = np.linalg.norm(axis)
    if len(values) != 4 or norm == 0:
        raise ValueError("Invalid axis-angle rotation")
    x, y, z = axis / norm
    angle = math.radians(values[3])
    c, s = math.cos(angle), math.sin(angle)
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    result = np.eye(4)
    result[:3, :3] = c * np.eye(3) + (1-c) * np.outer([x,y,z], [x,y,z]) + s * k
    return result


def _node_transform(node, unsupported):
    result = np.eye(4)
    for element in node:
        tag = local_name(element)
        values = numbers(element.text)
        mat = np.eye(4)
        if tag == "matrix":
            mat = values.reshape(4, 4)
            if not np.allclose(mat[3], [0, 0, 0, 1]):
                raise ValueError("Non-affine COLLADA matrix")
        elif tag == "translate":
            if len(values) != 3:
                raise ValueError("Invalid translation")
            mat[:3, 3] = values
        elif tag == "scale":
            if len(values) != 3:
                raise ValueError("Invalid scale")
            mat[:3, :3] = np.diag(values)
        elif tag == "rotate":
            mat = _rotation(values)
        elif tag in ("lookat", "skew"):
            unsupported.append({"kind": tag, "node_id": node.get("id")})
            raise ValueError(f"Unsupported transform {tag}")
        else:
            continue
        if not np.all(np.isfinite(mat)):
            raise ValueError("Nonfinite node transform")
        result = result @ mat
    return result


def _source(source):
    accessor = source.find("c:technique_common/c:accessor", NS)
    if accessor is None:
        raise ValueError("Source without accessor")
    array_id = accessor.get("source", "").lstrip("#")
    array = next((x for x in source if x.get("id") == array_id), None)
    if array is None or local_name(array) != "float_array":
        raise ValueError(f"Unsupported/missing array {array_id}")
    raw = numbers(array.text)
    if len(raw) != int(array.get("count", len(raw))):
        raise ValueError("Float array count mismatch")
    count = int(accessor.get("count", "0"))
    stride = int(accessor.get("stride", "1"))
    offset = int(accessor.get("offset", "0"))
    params = [x.get("name") for x in accessor.findall("c:param", NS)]
    width = len(params) or stride
    if count < 0 or stride < 1 or offset < 0 or width > stride:
        raise ValueError("Invalid accessor dimensions")
    if count and offset + (count-1)*stride + width > len(raw):
        raise ValueError("Accessor exceeds float array")
    data = raw[offset + np.arange(count)[:, None]*stride + np.arange(width)]
    if not np.all(np.isfinite(data)):
        raise ValueError("Nonfinite source values")
    return {"values": data, "params": params, "count": count,
            "stride": stride, "offset": offset}


def _position_source(source):
    names = source["params"]
    if all(n in names for n in ("X", "Y", "Z")):
        return source["values"][:, [names.index(n) for n in ("X", "Y", "Z")]]
    if source["values"].shape[1] < 3:
        raise ValueError("Position accessor lacks three coordinates")
    return source["values"][:, :3]


def _triangulate_polygon(indices, positions):
    """Ear-clip a simple planar polygon, rejecting holes/degenerate ambiguity."""
    if len(indices) == 3:
        return [list(indices)]
    points = positions[indices]
    normal = np.sum(np.cross(points, np.roll(points, -1, axis=0)), axis=0)
    if np.linalg.norm(normal) < 1e-12:
        raise ValueError("Degenerate polygon")
    unit = normal / np.linalg.norm(normal)
    if np.max(np.abs((points-points[0]) @ unit)) > 1e-5:
        raise ValueError("Nonplanar polygon; triangulation ambiguous")
    flat = np.delete(points, np.argmax(np.abs(normal)), axis=1)
    area = np.sum(flat[:, 0]*np.roll(flat[:, 1], -1)-flat[:, 1]*np.roll(flat[:, 0], -1))
    sign = 1 if area > 0 else -1
    def cross(a, b, c):
        u, v = b-a, c-a
        return float(u[0]*v[1]-u[1]*v[0])
    remaining, triangles = list(range(len(indices))), []
    while len(remaining) > 3:
        for k, mid in enumerate(remaining):
            a, b, c = remaining[k-1], mid, remaining[(k+1) % len(remaining)]
            if sign*cross(flat[a], flat[b], flat[c]) <= 1e-12:
                continue
            others = [i for i in remaining if i not in (a,b,c)]
            if any(all(sign*cross(flat[u],flat[v],flat[i]) >= -1e-12
                       for u,v in ((a,b),(b,c),(c,a))) for i in others):
                continue
            triangles.append([indices[a], indices[b], indices[c]])
            remaining.pop(k)
            break
        else:
            raise ValueError("Polygon cannot be reliably triangulated")
    triangles.append([indices[i] for i in remaining])
    return triangles


def _primitive(element, sources, vertices):
    kind = local_name(element)
    inputs = element.findall("c:input", NS)
    if not inputs:
        raise ValueError("Primitive without inputs")
    stride = 1 + max(int(x.get("offset", "0")) for x in inputs)
    position_id, position_offset = None, None
    resolved = []
    for inp in inputs:
        semantic, source_id = inp.get("semantic"), inp.get("source", "").lstrip("#")
        offset = int(inp.get("offset", "0"))
        attrs = vertices.get(source_id, []) if semantic == "VERTEX" else [(semantic, source_id)]
        if not attrs:
            raise ValueError(f"Missing vertices {source_id}")
        for role, target in attrs:
            if target not in sources:
                raise ValueError(f"Missing source {target}")
            resolved.append((role,target,offset))
            if role == "POSITION":
                position_id, position_offset = target, offset
    if position_id is None:
        raise ValueError("No POSITION input")
    positions = _position_source(sources[position_id])
    polys, raw_indices = [], []
    for p in element.findall("c:p", NS):
        raw = numbers(p.text, np.int64)
        if len(raw) % stride:
            raise ValueError("Interleaved index length mismatch")
        tuples = raw.reshape(-1, stride)
        for role, target, offset in resolved:
            refs = tuples[:, offset]
            if len(refs) and (refs.min() < 0 or refs.max() >= sources[target]["count"]):
                raise ValueError(f"Out-of-range {role} index into {target}")
        idx = tuples[:, position_offset]
        raw_indices.append(tuples)
        if kind in ("triangles", "lines"):
            width = 3 if kind == "triangles" else 2
            if len(idx) % width:
                raise ValueError(f"Invalid {kind} index count")
            polys.extend(idx.reshape(-1, width).tolist())
        elif kind == "polygons":
            polys.append(idx.tolist())
        elif kind == "polylist":
            counts = numbers(element.findtext("c:vcount", default="", namespaces=NS), np.int64)
            if np.any(counts < 3) or counts.sum() != len(idx):
                raise ValueError("polylist vcount/index mismatch")
            cursor = 0
            for count in counts:
                polys.append(idx[cursor:cursor+count].tolist())
                cursor += count
    if element.find("c:ph", NS) is not None:
        raise ValueError("Polygon holes unsupported")
    declared = int(element.get("count", len(polys)))
    if declared != len(polys):
        raise ValueError(f"Primitive count mismatch {declared} != {len(polys)}")
    triangles, untriangulated = [], []
    if kind != "lines":
        for number, poly in enumerate(polys):
            try:
                triangles.extend(_triangulate_polygon(poly, positions))
            except ValueError as exc:
                # Preserve exact topology and bounds, without guessing how the
                # engine tessellates warped polygons (observed in satview.dae).
                untriangulated.append({"polygon":number,"reason":str(exc)})
    tri_indices = np.asarray(triangles, dtype=np.int64).reshape(-1, 3)
    line_indices = np.asarray(polys, dtype=np.int64).reshape(-1, 2) if kind == "lines" else np.empty((0,2),dtype=np.int64)
    return {"kind": kind, "material": element.get("material"), "source_id": position_id,
            "original_count": declared, "positions": positions,
            "polygon_indices": polys if kind != "lines" else [],
            "referenced_positions": positions[np.unique([i for poly in polys for i in poly])]
                if polys else np.empty((0,3)),
            "untriangulated_polygons": untriangulated,
            "position_indices": tri_indices, "triangles": positions[tri_indices],
            "line_indices": line_indices, "lines": positions[line_indices],
            "inputs": resolved, "index_stride": stride}


def parse_dae(data):
    """Parse full float/accessor/index data and active visual-scene instances.

    If no active scene is declared, inventory all visual scenes and explicitly
    mark this fallback in visual_scene_selection; do not infer runtime selection.

    Errors and unsupported features are explicit; callers must not treat partial
    output as complete if these lists are nonempty. Materials identify original
    slots/instance targets; no source slot is changed or inferred as drivable.
    """
    root = ET.fromstring(data)
    result = {"version": root.get("version"), "geometries": {}, "instances": [],
              "nodes": [], "unsupported": [], "errors": []}
    result["materials"] = {m.get("id"): {"id":m.get("id"),"name":m.get("name"),
        "effect": next((e.get("url") for e in m.findall("c:instance_effect", NS)), None)}
        for m in root.findall("c:library_materials/c:material", NS)}
    asset = root.find("c:asset", NS)
    unit = asset.find("c:unit", NS) if asset is not None else None
    result["unit_meter"] = float(unit.get("meter", "1")) if unit is not None else 1.0
    result["unit_name"] = unit.get("name") if unit is not None else None
    result["up_axis"] = asset.findtext("c:up_axis", default="Y_UP", namespaces=NS) if asset is not None else "Y_UP"
    result["asset_metadata_declared"] = {"unit": unit is not None,
        "up_axis": asset is not None and asset.find("c:up_axis", NS) is not None}
    for geom in root.findall("c:library_geometries/c:geometry", NS):
        gid = geom.get("id")
        mesh = geom.find("c:mesh", NS)
        if mesh is None:
            result["unsupported"].append({"kind": "non-mesh geometry", "geometry_id": gid})
            continue
        record = {"id": gid, "name": geom.get("name"), "sources": {}, "primitives": []}
        result["geometries"][gid] = record
        try:
            sources = {s.get("id"): _source(s) for s in mesh.findall("c:source", NS)}
            record["sources"] = sources
            vertices = {v.get("id"): [(i.get("semantic"), i.get("source", "").lstrip("#"))
                        for i in v.findall("c:input", NS)] for v in mesh.findall("c:vertices", NS)}
            for element in mesh:
                kind = local_name(element)
                if kind in ("triangles", "polylist", "polygons", "lines"):
                    primitive = _primitive(element, sources, vertices)
                    record["primitives"].append(primitive)
                    if primitive["untriangulated_polygons"]:
                        result["unsupported"].append({"kind":"ambiguous polygon tessellation",
                            "geometry_id":gid,"polygon_count":len(primitive["untriangulated_polygons"]),
                            "note":"Exact polygon refs, source coordinates and bounds retained; no engine tessellation assumed"})
                elif kind not in ("source", "vertices", "extra"):
                    result["unsupported"].append({"kind": kind, "geometry_id": gid})
        except (ValueError, IndexError, TypeError) as exc:
            result["errors"].append({"geometry_id": gid, "error": str(exc)})
    library_nodes = {n.get("id"): n for n in root.findall(".//c:node", NS) if n.get("id")}
    def visit(node, parent, path, ancestry):
        nid = node.get("id")
        path = path + [node.get("name") or nid or "<unnamed>"]
        if nid and nid in ancestry:
            result["errors"].append({"node_id": nid, "error": "Cyclic instance_node"})
            return
        try:
            world = parent @ _node_transform(node, result["unsupported"])
        except (ValueError, IndexError) as exc:
            result["errors"].append({"node_id": nid, "error": str(exc)})
            return
        result["nodes"].append({"id":nid,"name":node.get("name"),"path":path,"matrix":world})
        for element in node:
            kind = local_name(element)
            if kind == "instance_geometry":
                gid = element.get("url", "").lstrip("#")
                if gid not in result["geometries"]:
                    result["errors"].append({"node_id": nid, "error": f"Missing geometry {gid}"})
                bindings = {b.get("symbol"): b.get("target", "").lstrip("#") for b in
                            element.findall("c:bind_material/c:technique_common/c:instance_material", NS)}
                result["instances"].append({"geometry_id":gid,"node_id":nid,"node_name":node.get("name"),
                    "node_path":path,"matrix":world,"material_bindings":bindings})
            elif kind == "node":
                visit(element, world, path, ancestry | ({nid} if nid else set()))
            elif kind == "instance_node":
                target = element.get("url", "").lstrip("#")
                if target in library_nodes:
                    visit(library_nodes[target], world, path, ancestry | ({nid} if nid else set()))
                else:
                    result["errors"].append({"node_id":nid,"error":f"Missing node {target}"})
            elif kind == "instance_controller":
                result["unsupported"].append({"kind":kind,"node_id":nid})
    active = root.find("c:scene/c:instance_visual_scene", NS)
    scene_id = active.get("url", "").lstrip("#") if active is not None else None
    result["active_visual_scene"] = scene_id
    result["visual_scene_selection"] = "declared-active" if scene_id else "all-scenes-no-active-declaration"
    scenes = root.findall("c:library_visual_scenes/c:visual_scene", NS)
    selected = [s for s in scenes if s.get("id") == scene_id] if scene_id else scenes
    if scene_id and not selected:
        result["errors"].append({"error":f"Missing visual_scene {scene_id}"})
    for scene in selected:
        for node in scene.findall("c:node", NS):
            visit(node, np.eye(4), [], set())
    for section in ("library_animations", "library_controllers"):
        if root.find("c:" + section, NS) is not None:
            result["unsupported"].append({"kind": section})
    return result
