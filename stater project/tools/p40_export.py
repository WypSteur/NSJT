"""Boundary-contract export for generated soil, never original source assets.

Every material/collision partition of a logical chunk uses its declared origin.
Shared identity checks use the actual serialized positions and index streams.
Float32 models are conditional stress tests, not measured BeamNG behavior.
"""
from __future__ import annotations

import hashlib
import json
import copy
import xml.etree.ElementTree as ET
import numpy as np

from p30_backend import NS
from p40_road_visual import textured_dae

SCHEMA = 'nsjt-terrain-export-contract/2'
BACKEND_MINIMUM_TWICE_AREA = 1e-10
MODELS = ('serialized_float64', 'local_float32', 'local_and_origin_float32')


def mesh_fingerprint(vertices, triangles):
    """Unambiguous platform-independent numeric binding, distinct from NPZ hash."""
    h = hashlib.sha256()
    for array, dtype in ((vertices, '<f8'), (triangles, '<i8')):
        a = np.ascontiguousarray(array, dtype=dtype)
        h.update(json.dumps(a.shape).encode()); h.update(b'\0'); h.update(a.tobytes())
    return h.hexdigest()


def _indices(triangles):
    t = np.asarray(triangles)
    if not np.issubdtype(t.dtype, np.integer):
        raise ValueError('Integer topology required; index truncation is forbidden')
    return t.astype(np.int64, copy=True)


def deterministic_origin(vertices):
    """Order-independent bounded midpoint, chosen once before partitioning."""
    v = np.asarray(vertices, float)
    if v.ndim != 2 or v.shape[1] != 3 or not len(v) or not np.isfinite(v).all():
        raise ValueError('Finite nonempty 3D chunk required')
    return v.min(0) + (v.max(0)-v.min(0))/2


def serialized_geometry(raw):
    """Resolve the actual COLLADA VERTEX source and triangle index offsets."""
    root = ET.fromstring(raw); tag = lambda s: '{'+NS+'}'+s
    meshes = root.findall('.//'+tag('mesh'))
    if len(meshes) != 1: raise ValueError('Exactly one generated mesh required')
    mesh = meshes[0]; streams = mesh.findall(tag('triangles'))
    if len(streams) != 1: raise ValueError('Exactly one triangle partition required')
    tri = streams[0]; inputs = tri.findall(tag('input'))
    source = [i for i in inputs if i.get('semantic') == 'VERTEX']
    if len(source) != 1: raise ValueError('Unambiguous VERTEX input required')
    vert = mesh.find(tag('vertices')+"[@id='%s']" % source[0].get('source', '')[1:])
    if vert is None: raise ValueError('Missing vertices reference')
    pos = [i for i in vert.findall(tag('input')) if i.get('semantic') == 'POSITION']
    if len(pos) != 1: raise ValueError('Unambiguous POSITION reference required')
    src = mesh.find(tag('source')+"[@id='%s']" % pos[0].get('source', '')[1:])
    if src is None: raise ValueError('Missing position source')
    acc = src.find(tag('technique_common')+'/'+tag('accessor'))
    if acc is None or int(acc.get('stride', '0')) != 3 or int(acc.get('offset', '0')) != 0:
        raise ValueError('Unsupported position accessor')
    fa = src.find(tag('float_array')+"[@id='%s']" % acc.get('source', '')[1:])
    if fa is None: raise ValueError('Missing position array')
    values = np.fromstring(fa.text or '', sep=' ')
    if len(values) != int(fa.get('count')) or len(values) != int(acc.get('count'))*3:
        raise ValueError('Position array count mismatch')
    v = values.reshape(-1, 3)
    stride = 1+max(int(i.get('offset', '0')) for i in inputs)
    indices = np.fromstring(tri.findtext(tag('p')) or '', sep=' ', dtype=np.int64)
    count = int(tri.get('count'))
    if len(indices) != count*3*stride: raise ValueError('Triangle index count mismatch')
    t = indices.reshape(-1, stride)[:, int(source[0].get('offset', '0'))].reshape(-1, 3)
    if not np.isfinite(v).all() or np.any(t < 0) or np.any(t >= len(v)):
        raise ValueError('Invalid serialized positions or indices')
    return v, t


def _normals(v, t):
    return np.cross(v[t[:, 1]]-v[t[:, 0]], v[t[:, 2]]-v[t[:, 0]])


def _stress(local, origin):
    f = local.astype(np.float32)
    return {'serialized_float64': local+origin,
            'local_float32': f.astype(float)+origin,
            'local_and_origin_float32': (f+origin.astype(np.float32)).astype(float)}


class ExportSession:
    """One qualified soil mesh, its fixed interfaces and actual emitted partitions.

    The producer owns semantic/physical qualification. Export never promotes it:
    a geometry-bound contract and an explicit qualified-soil gate are mandatory.
    Declared edge participants are logical chunk IDs. All actual common vertices
    across *any* partitions are additionally checked, even if not listed as edges.
    """
    def __init__(self, vertices, triangles, contract):
        contract = copy.deepcopy(contract)
        self.v = np.asarray(vertices, float).copy(); self.t = _indices(triangles)
        if self.v.ndim != 2 or self.v.shape[1] != 3 or not np.isfinite(self.v).all():
            raise ValueError('Finite 3D vertices required')
        if self.t.ndim != 2 or self.t.shape[1] != 3 or np.any(self.t < 0) or np.any(self.t >= len(self.v)):
            raise ValueError('Valid indexed triangles required')
        canonical_faces = np.sort(self.t, axis=1)
        if len(np.unique(canonical_faces, axis=0)) != len(self.t):
            raise ValueError('Duplicate qualified facets are not an exportable soil mesh')
        if contract.get('schema') != SCHEMA: raise ValueError('V2 export contract required')
        if contract.get('geometry_fingerprint') != mesh_fingerprint(self.v, self.t):
            raise ValueError('Export contract does not bind this geometry')
        self.ids = contract.get('vertex_ids', [])
        if len(self.ids) != len(self.v) or any(not isinstance(i, str) or not i for i in self.ids) or len(set(self.ids)) != len(self.ids):
            raise ValueError('One unique stable nonempty vertex identity per vertex required')
        q = contract.get('qualified_soil', {})
        self.qualification_mode = contract.get('qualification_mode', 'production')
        if self.qualification_mode not in ('production', 'export_probe'):
            raise ValueError('Explicit supported export qualification mode required')
        allowed_status = ('Unknown',) if self.qualification_mode == 'export_probe' else ('Passed',)
        if q.get('status') not in allowed_status or q.get('geometry_fingerprint') != contract['geometry_fingerprint'] or not q.get('evidence_sha256'):
            raise ValueError('Geometry-bound qualified soil evidence required')
        limits = contract.get('precision', {})
        self.required = limits.get('required_models', [])
        if not self.required or any(m not in MODELS for m in self.required) or 'serialized_float64' not in self.required:
            raise ValueError('Explicit supported precision stress models required')
        self.error_limit = float(limits['maximum_vertex_error_m'])
        self.seam_limit = float(limits.get('maximum_shared_vertex_gap_m', 0))
        if not np.isfinite([self.error_limit, self.seam_limit]).all() or min(self.error_limit, self.seam_limit) < 0:
            raise ValueError('Nonnegative finite declared precision budgets required')
        chunks = contract.get('chunks', [])
        self.chunks = {c['id']: c for c in chunks}
        if len(chunks) != len(self.chunks) or not chunks: raise ValueError('Unique logical chunks required')
        covered = np.zeros(len(self.t), np.int64)
        self.chunk_faces = {}; self.origins = {}
        for key, c in self.chunks.items():
            first, last = c['triangle_range']
            if not isinstance(first, int) or not isinstance(last, int) or not 0 <= first < last <= len(self.t):
                raise ValueError('Valid nonempty chunk ranges required')
            covered[first:last] += 1
            self.chunk_faces[key] = {tuple(map(int, f)) for f in self.t[first:last]}
            origin = np.asarray(c['origin'], float)
            if origin.shape != (3,) or not np.isfinite(origin).all(): raise ValueError('Explicit finite chunk origin required')
            self.origins[key] = origin
        if np.any(covered != 1): raise ValueError('Chunks must partition every qualified facet exactly once')
        self.interfaces = contract.get('interfaces', [])
        self.collisions = contract.get('face_collisionType', [])
        self.roles = contract.get('face_material_roles', [])
        self.bindings = contract.get('material_bindings', {})
        if len(self.collisions) != len(self.t) or any(c not in ('None', 'Visible Mesh Final') for c in self.collisions):
            raise ValueError('Explicit typed collision contract per facet required')
        if len(self.roles) != len(self.t) or any(r not in self.bindings or not self.bindings[r] for r in self.roles):
            raise ValueError('Explicit canonical material role bindings per facet required')
        if any(not isinstance(names,list) or any(not isinstance(n,str) or not n for n in names)
               or len(set(names)) != len(names) for names in self.bindings.values()):
            raise ValueError('Material role bindings require explicit distinct runtime-name lists')
        self.face_index = {tuple(f): i for i, f in enumerate(self.t.tolist())}
        identities = set(self.ids)
        for edge in self.interfaces:
            if len(edge.get('vertex_ids', [])) != 2 or len(set(edge['vertex_ids'])) != 2 or not set(edge['vertex_ids']) <= identities:
                raise ValueError('Explicit valid interface vertex identities required')
            if len(set(edge.get('chunks', []))) < 2 or not set(edge['chunks']) <= set(self.chunks):
                raise ValueError('Interface must name actual distinct chunks')
        declared_edges = {}
        for edge in self.interfaces:
            key = tuple(sorted(edge['vertex_ids']))
            if key in declared_edges: raise ValueError('Duplicate interface identity')
            declared_edges[key] = set(edge['chunks'])
        actual_edges = {}
        for key, faces in self.chunk_faces.items():
            for f in faces:
                for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
                    edge = tuple(sorted((self.ids[a], self.ids[b])))
                    actual_edges.setdefault(edge, set()).add(key)
        shared = {e: cs for e, cs in actual_edges.items() if len(cs) > 1}
        if shared != declared_edges:
            raise ValueError('Common boundary graph must explicitly cover every shared chunk edge')
        self.contract = contract; self.partitions = []; self.emitted = {k: {} for k in self.chunks}

    def partition(self, label, triangles, material, collision, chunk_id):
        if chunk_id not in self.chunks: raise ValueError('Unknown export chunk')
        if any(p['label'] == label for p in self.partitions): raise ValueError('Duplicate export partition label')
        faces = _indices(triangles)
        if faces.ndim != 2 or faces.shape[1] != 3 or not len(faces): raise ValueError('Nonempty indexed partition required')
        if len(np.unique(np.sort(faces, axis=1), axis=0)) != len(faces):
            raise ValueError('Duplicate facets within export partition')
        for face in map(tuple, faces.tolist()):
            if face not in self.chunk_faces[chunk_id]: raise ValueError('Partition facet outside declared chunk')
            if face in self.emitted[chunk_id]: raise ValueError('Facet emitted in multiple partitions')
            i = self.face_index[face]
            if collision != self.collisions[i]: raise ValueError('Export collision differs from qualified facet role')
            if material not in self.bindings[self.roles[i]]: raise ValueError('Export material differs from canonical role binding')
        used, inverse = np.unique(faces, return_inverse=True); t = inverse.reshape(-1, 3)
        origin = self.origins[chunk_id]
        raw = textured_dae(self.v[used]-origin, t, self.v[used, :2]/8., material, label)
        local, actual_t = serialized_geometry(raw)
        if not np.array_equal(t, actual_t) or not np.array_equal(local, self.v[used]-origin):
            raise ValueError('Actual serialization changed indexed geometry')
        worlds = _stress(local, origin); reference_n = _normals(self.v[used], t)
        stats = {}; failures = []
        for model, w in worlds.items():
            normal = _normals(w, actual_t); area = np.linalg.norm(normal, axis=1)
            bad = np.flatnonzero((area < BACKEND_MINIMUM_TWICE_AREA) | (np.einsum('ij,ij->i', normal, reference_n) <= 0))
            error = float(np.linalg.norm(w-self.v[used], axis=1).max(initial=0))
            stats[model] = {'maximum_vertex_error_m': error, 'minimum_twice_area_m2': float(area.min()),
                            'collapsed_or_reversed_facets': bad.tolist()}
            if model in self.required and (len(bad) or error > self.error_limit): failures.append(model)
        if failures: raise ValueError('Export precision gate failed: '+','.join(failures))
        for face in map(tuple, faces.tolist()): self.emitted[chunk_id][face] = label
        row = {'label': label, 'chunk': chunk_id, 'material': material, 'collisionType': collision,
               'origin': origin.tolist(), 'vertex_ids': [self.ids[i] for i in used],
               'triangles': actual_t, 'worlds': worlds, 'raw_sha256': hashlib.sha256(raw).hexdigest(),
               'precision': stats}
        self.partitions.append(row)
        return raw, origin.copy()

    def verify(self):
        for key, faces in self.chunk_faces.items():
            if set(self.emitted[key]) != faces: raise ValueError('Incomplete exported soil chunk '+key)
        vertices = {m: {} for m in MODELS}; edges = {k: set() for k in self.chunks}; seam_stats = {}
        for p in self.partitions:
            ids = p['vertex_ids']
            for f in p['triangles']:
                for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
                    edges[p['chunk']].add(tuple(sorted((ids[a], ids[b]))))
            for model, world in p['worlds'].items():
                for identity, point in zip(ids, world): vertices[model].setdefault(identity, []).append(point)
        for edge in self.interfaces:
            key = tuple(sorted(edge['vertex_ids']))
            if any(key not in edges[c] for c in edge['chunks']): raise ValueError('Declared shared edge absent from actual export')
        for model, groups in vertices.items():
            # Complete pair diameter: proximity to a first occurrence does not
            # bound two opposite rounding errors (and is not a welding rule).
            maximum = max((max((float(np.linalg.norm(np.asarray(p[i+1:])-p[i],axis=1).max())
                                for i in range(len(p)-1)),default=0.) for p in groups.values()),default=0.)
            seam_stats[model] = maximum
            if model in self.required and maximum > self.seam_limit:
                raise ValueError('Cross-partition shared vertex precision gate failed: '+model)
        report = {'schema': 'nsjt-terrain-export-verification/2', 'export_validity': 'Passed',
                'qualification_mode': self.qualification_mode,
                'soil_qualification': self.contract['qualified_soil'], 'partitions': [
                    {k: p[k] for k in ('label', 'chunk', 'material', 'collisionType', 'origin', 'raw_sha256', 'precision')} for p in self.partitions],
                'actual_shared_edges': len(self.interfaces), 'maximum_shared_vertex_gap_m': seam_stats,
                'required_models': self.required, 'native_precision_and_contact': 'Unknown; conditional stress only'}
        if self.qualification_mode == 'export_probe':
            report['production_ready'] = False
            report['qualification_limit'] = 'Actual serialized export only; soil/landscape qualification is not established'
        return report
