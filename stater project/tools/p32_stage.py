"""Strict offline P3.2 geographic stage hypotheses, not a rotated-world exporter.

Only XY translation and Z yaw are legal. Every original Z is copied verbatim.
Terrain yaw and unknown class/default contracts fail closed. Source meshes are
never rewritten. Fitting uses unit-scale planar Procrustes, never similarity.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import heapq
import json
import math
import collections
from pathlib import Path
import zipfile

import numpy as np
from p1_geometry import load_scene_records
from p22_stage_assembly import PILOTS

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = 'nsjt-geographic-stage-placement/1'
POINT_CLASSES = {'TSStatic', 'SpawnSphere', 'SpotLight', 'PointLight', 'SFXSpace', 'SFXEmitter'}
WORLD_OWNED = {'Forest', 'ForestWindEmitter', 'CloudLayer', 'LevelInfo', 'ScatterSky', 'TimeOfDay', 'Precipitation'}


def finite(values, size):
    if not isinstance(values, (list, tuple)) or len(values) != size:
        raise ValueError('Wrong coordinate dimensions')
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in values):
        raise ValueError('Nonfinite/non-numeric coordinate')
    return np.asarray(values, dtype=float)


def validate_placement(value):
    allowed = {'schema', 'yaw_degrees', 'translation_xy_m', 'source_anchor_xy_m', 'scale'}
    if set(value) - allowed or value.get('schema', SCHEMA) != SCHEMA:
        raise ValueError('Unsupported placement fields/schema; no Z/pitch/roll permitted')
    yaw = value.get('yaw_degrees')
    if isinstance(yaw, bool) or not isinstance(yaw, (int, float)) or not math.isfinite(yaw):
        raise ValueError('Finite yaw required')
    if isinstance(value.get('scale'), bool) or value.get('scale') != 1:
        raise ValueError('Original stage scale must be exactly one')
    finite(value.get('translation_xy_m'), 2)
    finite(value.get('source_anchor_xy_m', [0, 0]), 2)
    return value


def yaw_matrix(placement):
    validate_placement(placement)
    angle = math.radians(placement['yaw_degrees'])
    c, s = math.cos(angle), math.sin(angle)
    return np.array([[c, -s, 0.], [s, c, 0.], [0., 0., 1.]])


def point(value, placement):
    p = finite(value, 3)
    r = yaw_matrix(placement)
    anchor = finite(placement.get('source_anchor_xy_m', [0, 0]), 2)
    xy = r[:2, :2] @ (p[:2] - anchor) + finite(placement['translation_xy_m'], 2)
    # No floating point operation touches Z, including negative zero and ints.
    return [float(xy[0]), float(xy[1]), copy.deepcopy(value[2])]


def rotation(value, placement):
    src = finite(value, 9).reshape(3, 3)
    if placement['yaw_degrees'] == 0:
        return copy.deepcopy(value)
    return (yaw_matrix(placement) @ src).ravel().tolist()


def direction(value, placement):
    v = finite(value, 3)
    xy = yaw_matrix(placement)[:2, :2] @ v[:2]
    return [float(xy[0]), float(xy[1]), copy.deepcopy(value[2])]


def transform_record(record, placement, *, defaults=None):
    """Class-dispatched *analysis* derivative plus explicit native gate.

    Defaults require a class-qualified evidence object; TSStatic witness does
    not authorize missing transforms on lights, spawns, or other classes.
    This does not replace canonical name/reference registration.
    """
    validate_placement(placement)
    out = copy.deepcopy(record)
    cls = record.get('class')
    if cls in WORLD_OWNED:
        return out, {'status': 'Source metadata retained', 'reason': 'One existing project-owned global owner; not stage-rotated'}
    if cls == 'SimGroup':
        if any(k in record for k in ('position', 'rotationMatrix', 'nodes')):
            return None, {'status': 'Blocked', 'reason': 'Unexpected spatial SimGroup; organization is not transform inheritance'}
        return out, {'status': 'Source metadata retained', 'reason': 'Organizational only; descendants transformed independently'}
    if cls == 'TerrainBlock' and placement['yaw_degrees'] % 360 != 0:
        return None, {'status': 'Blocked', 'reason': 'TerrainBlock rigid-yaw rendering/collision semantics not established; original terrain retained unmodified'}
    if cls not in POINT_CLASSES | {'TerrainBlock', 'DecalRoad'}:
        return None, {'status': 'Blocked', 'reason': 'Unsupported spatial class: ' + str(cls)}
    if 'position' in record:
        out['position'] = point(record['position'], placement)
    else:
        entry = (defaults or {}).get(cls)
        if not entry or entry.get('position') != [0, 0, 0] or not entry.get('evidence'):
            return None, {'status': 'Blocked', 'reason': 'Missing position lacks class-specific native default evidence'}
        out['position'] = point(entry['position'], placement)
    if 'rotationMatrix' in record:
        out['rotationMatrix'] = rotation(record['rotationMatrix'], placement)
    elif cls in {'TSStatic', 'SpawnSphere', 'SpotLight', 'SFXSpace', 'SFXEmitter'} and placement['yaw_degrees'] % 360 != 0:
        # Absent matrix defaults must also be explicitly evidenced by class.
        entry = (defaults or {}).get(cls)
        if not entry or entry.get('rotationMatrix') != np.eye(3).ravel().tolist() or not entry.get('rotation_evidence'):
            return None, {'status': 'Blocked', 'reason': 'Missing rotation lacks class-specific native identity default evidence'}
        out['rotationMatrix'] = rotation(entry['rotationMatrix'], placement)
    if cls == 'DecalRoad':
        if not isinstance(record.get('nodes'), list):
            raise ValueError('Missing DecalRoad nodes')
        out['nodes'] = []
        for n in record['nodes']:
            finite(n, 4)
            out['nodes'].append(point(n[:3], placement) + copy.deepcopy(n[3:]))
    return out, {'status': 'Proposed', 'reason': 'Offline rigid math; nonzero-yaw native class semantics not accepted'}


def transform_forest(record, placement):
    out = copy.deepcopy(record)
    if 'pos' not in record or 'rotationMatrix' not in record:
        raise ValueError('Forest record must supply its original full transform')
    out['pos'] = point(record['pos'], placement)
    out['rotationMatrix'] = rotation(record['rotationMatrix'], placement)
    return out


def rigid_fit(source_xy, target_xy):
    """Least-squares unit-scale XY rotation+translation, reflection prohibited."""
    a, b = np.asarray(source_xy, float), np.asarray(target_xy, float)
    if a.shape != b.shape or a.ndim != 2 or a.shape[1] != 2 or len(a) < 3 or not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError('At least three finite corresponding planar features required')
    ac, bc = a - a.mean(0), b - b.mean(0)
    if np.linalg.matrix_rank(ac) < 2 or np.linalg.matrix_rank(bc) < 2:
        raise ValueError('Collinear/degenerate anchors cannot establish multi-feature road shape')
    u, singular, vt = np.linalg.svd(ac.T @ bc)
    correction = np.eye(2)
    correction[-1, -1] = np.linalg.det(vt.T @ u.T)
    r = vt.T @ correction @ u.T
    t = b.mean(0) - r @ a.mean(0)
    predicted = a @ r.T + t
    residuals = np.linalg.norm(predicted - b, axis=1)
    yaw = math.degrees(math.atan2(r[1, 0], r[0, 0]))
    dh = np.arctan2(np.diff(predicted[:, 1]), np.diff(predicted[:, 0])) - np.arctan2(np.diff(b[:, 1]), np.diff(b[:, 0]))
    heading = np.degrees(np.arctan2(np.sin(dh), np.cos(dh)))
    return {'yaw_degrees': yaw, 'translation_xy_m': t.tolist(), 'scale': 1,
            'source_anchor_xy_m': [0, 0], 'schema': SCHEMA,
            'residuals_m': residuals.tolist(), 'rms_residual_m': float(np.sqrt(np.mean(residuals ** 2))),
            'max_residual_m': float(residuals.max()), 'heading_residuals_degrees': heading.tolist(),
            'independent_semantic_correspondences': 0,
            'confidence': 'Unknown until independently identified road features support correspondences',
            'method': 'Unit-scale planar rigid fit; no Z fit, no reflection, no deformation'}


def resample_xy(points, n=200):
    p = np.asarray(points, float)[:, :2]
    if len(p) < 3 or not np.isfinite(p).all():
        raise ValueError('Finite road polyline required')
    d = np.r_[0., np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    if d[-1] <= 0 or np.any(np.diff(d) <= 0):
        raise ValueError('Zero-length road segment')
    samples = np.linspace(0., d[-1], n)
    return np.column_stack([np.interp(samples, d, p[:, i]) for i in range(2)])


def road_hypotheses(source, target, n=200):
    a, b = resample_xy(source, n), resample_xy(target, n)
    result = []
    for reverse in (False, True):
        target_order = b[::-1] if reverse else b
        fit = rigid_fit(a, target_order)
        fit.update(target_reversed=reverse, correspondence='Equal normalized arc length; automated hypothesis, NOT semantic landmark match',
                   source_length_m=float(np.linalg.norm(np.diff(np.asarray(source)[:, :2], axis=0), axis=1).sum()),
                   target_length_m=float(np.linalg.norm(np.diff(np.asarray(target)[:, :2], axis=0), axis=1).sum()))
        result.append(fit)
    return sorted(result, key=lambda r: (r['rms_residual_m'], r['target_reversed']))


def connected_reference_road(raw, ref, start_lonlat, end_lonlat, frame):
    """Connected OSM route-ref path with IDs retained; no endpoint snapping gaps."""
    nodes = {r['id']: r for r in raw['elements'] if r['type'] == 'node'}
    ways = [r for r in raw['elements'] if r['type'] == 'way' and r.get('tags', {}).get('ref') == str(ref)]
    adj = collections.defaultdict(dict)
    edges = {}
    xy = {}
    for w in ways:
        for a, b in zip(w['nodes'], w['nodes'][1:]):
            if a not in nodes or b not in nodes:
                raise ValueError('Incomplete OSM reference-road topology')
            for i in (a, b):
                if i not in xy: xy[i] = np.asarray(frame.to_local(nodes[i]['lon'], nodes[i]['lat']))
            d = float(np.linalg.norm(xy[a] - xy[b]))
            if d <= 0: continue
            adj[a][b] = d; adj[b][a] = d
            edges[(a, b)] = edges[(b, a)] = w['id']
    if not adj: raise ValueError('Requested OSM reference road absent')
    def nearest(lonlat):
        q = np.asarray(frame.to_local(*lonlat))
        return min(adj, key=lambda i: (float(np.linalg.norm(xy[i] - q)), i))
    start, end = nearest(start_lonlat), nearest(end_lonlat)
    heap = [(0., start)]; dist = {start: 0.}; prev = {}
    while heap:
        d, i = heapq.heappop(heap)
        if d != dist[i]: continue
        if i == end: break
        for j, w in sorted(adj[i].items()):
            if d + w < dist.get(j, float('inf')):
                dist[j] = d + w; prev[j] = i; heapq.heappush(heap, (d+w, j))
    if end not in dist: raise ValueError('Requested reference road is disconnected')
    ids = [end]
    while ids[-1] != start: ids.append(prev[ids[-1]])
    ids.reverse()
    return {'node_ids': ids, 'way_ids': sorted(set(edges[(a, b)] for a, b in zip(ids, ids[1:]))),
            'coordinates_xy': [xy[i].tolist() for i in ids],
            'coordinates_lonlat': [[nodes[i]['lon'], nodes[i]['lat']] for i in ids],
            'length_m': dist[end], 'route_ref': str(ref),
            'geographic_seed_locations_lonlat': [start_lonlat, end_lonlat]}


def curvature_features(points, spacing=10., window=40., threshold_degrees=70.):
    """Measured planar turning maxima; geometric hypotheses, not named landmarks."""
    p = np.asarray(points, float)[:, :2]
    d = np.r_[0., np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    qd = np.arange(0., d[-1] + .001, spacing)
    q = np.column_stack([np.interp(qd, d, p[:, k]) for k in range(2)])
    h = max(1, round(window/spacing))
    candidates = []
    for i in range(h, len(q)-h):
        a, b = q[i]-q[i-h], q[i+h]-q[i]
        angle = math.degrees(math.atan2(a[0]*b[1]-a[1]*b[0], a @ b))
        if abs(angle) >= threshold_degrees: candidates.append((abs(angle), i, angle))
    selected = []
    for strength, i, angle in sorted(candidates, reverse=True):
        if all(abs(qd[i]-s['distance_along_m']) >= window*2 for s in selected):
            selected.append({'distance_along_m': float(qd[i]), 'position_xy': q[i].tolist(), 'signed_turn_degrees': angle})
    return sorted(selected, key=lambda r: r['distance_along_m'])


def source_feature_surfaces(stage_id, features, source_dir):
    """Confirm each nominated curve against actual original road triangles."""
    from p1_geometry import parse_dae
    from p30_ports import geometry_triangles
    from p1_endpoints import vertical_hits
    catalog=json.loads((ROOT/'reports/p1/pilot_geometry_catalog.json').read_text())
    stage=next(s for s in catalog['stages'] if s['stage_id']==PILOTS[stage_id][0])
    results=[];cache={}
    with zipfile.ZipFile(Path(source_dir)/(PILOTS[stage_id][0]+'.zip')) as z:
        records={(r['_member'],r['_line']):r for r in load_scene_records(z)}
        for f in features:
            xy=np.array(f['position_xy']);support=[]
            for asset in stage['assets']:
                slots={p['material_slot'] for p in asset['primitives'] if p['primary_road_material']}
                if not slots:continue
                for inst in asset['scene_instances']:
                    b=inst['world_bounds']
                    if not b or np.any(xy<np.array(b['min_xyz'])[:2]) or np.any(xy>np.array(b['max_xyz'])[:2]):continue
                    key=(inst['scene']['member'],inst['scene']['line']);r=records[key]
                    if r.get('collisionType')!='Visible Mesh Final':continue
                    ck=(asset['member'],key)
                    if ck not in cache:cache[ck]=geometry_triangles(parse_dae(z.read(asset['member'])),r,slots)
                    triangles,refs=cache[ck]
                    for hit in vertical_hits(triangles,xy):
                        support.append({'source_shape':asset['member'],'source_scene':list(key),
                                        'collisionType':r['collisionType'],'surface_position_m':hit['point'].tolist(),
                                        'surface_normal':hit['normal'].tolist()})
            results.append({'source_feature':f,'status':'Observed original road-triangle support' if support else 'Unknown: no original surface at interpolated feature XY',
                            'original_surface_hits':support})
    return results


def matching_report(raw_path, source_dir, ports_path):
    """Bounded actual road matching. Geometric correspondences remain hypotheses."""
    from p32_geo_frame import GeoFrame
    frame = GeoFrame()
    raw = json.loads(Path(raw_path).read_text(encoding='utf-8'))
    ports = json.loads(Path(ports_path).read_text())['ports']
    matches = []
    configs = {'akina': ('33', [138.8819, 36.4702], [139.01306, 36.49621]),
               'akagi': ('4', [139.17452, 36.55049], [139.072456, 36.388857])}
    for sid, (ref, first, last) in configs.items():
        path = Path(source_dir) / (PILOTS[sid][0] + '.zip')
        if sha(path.read_bytes()) != PILOTS[sid][1]: raise ValueError('Source mismatch')
        with zipfile.ZipFile(path) as z:
            roads = [r for r in load_scene_records(z) if r['class'] == 'DecalRoad']
        source = np.array(max(roads, key=lambda r: len(r['nodes']))['nodes'])[:, :3]
        actual = connected_reference_road(raw, ref, first, last, frame)
        target = np.array(actual['coordinates_xy'])
        td = np.r_[0., np.cumsum(np.linalg.norm(np.diff(target, axis=0), axis=1))]
        slength = np.linalg.norm(np.diff(source[:, :2], axis=0), axis=1).sum()
        sampled_source = resample_xy(source, 160)
        def fits(offsets, lengths):
            found = []
            for length in lengths:
                for offset in offsets:
                    if offset < 0 or offset+length > td[-1]: continue
                    ds = np.linspace(offset, offset+length, 160)
                    q = np.column_stack([np.interp(ds, td, target[:, k]) for k in range(2)])
                    for reverse in (False, True):
                        fit = rigid_fit(sampled_source, q[::-1] if reverse else q)
                        fit.update(target_reversed=reverse, road_offset_m=float(offset), road_window_length_m=float(length))
                        found.append(fit)
            return sorted(found, key=lambda f: (f['rms_residual_m'], f['road_offset_m'], f['road_window_length_m'], f['target_reversed']))
        coarse = fits(np.arange(0., td[-1]-slength*.75, 100), np.arange(slength*.75, min(td[-1], slength*1.35), 100))
        if not coarse: raise ValueError('No reference road window fits study extent')
        best = coarse[0]
        refined = fits(np.arange(max(0, best['road_offset_m']-120), best['road_offset_m']+121, 10),
                       np.arange(best['road_window_length_m']-120, best['road_window_length_m']+121, 10))
        best = refined[0]
        placement = {k: best[k] for k in ('schema', 'yaw_degrees', 'translation_xy_m', 'source_anchor_xy_m', 'scale')}
        n=600
        ds=np.linspace(best['road_offset_m'], best['road_offset_m']+best['road_window_length_m'], n)
        target_window=np.column_stack([np.interp(ds, td, target[:, k]) for k in range(2)])
        if best['target_reversed']: target_window=target_window[::-1]
        src_features=curvature_features(source)
        target_features=curvature_features(target_window)
        pairs=[]; used=set()
        for sf in src_features:
            predicted=point(sf['position_xy']+[0], placement)[:2]
            possible=[(np.linalg.norm(np.array(tf['position_xy'])-predicted), i, tf) for i, tf in enumerate(target_features)
                      if i not in used and np.sign(tf['signed_turn_degrees'])==np.sign(sf['signed_turn_degrees'])]
            if not possible: continue
            distance,i,tf=min(possible,key=lambda v:(v[0],v[1]))
            if distance>200:continue
            used.add(i)
            pairs.append({'source_feature':sf,'reference_feature':tf,'planar_residual_m':float(distance),
                          'reference_lonlat':list(frame.to_geographic(*tf['position_xy'])),
                          'evidence':'Spatially matched same-sign turning maxima; not independently named landmark'})
        port_rows=[]
        for port in ports:
            if port['stage_id']!=sid:continue
            local=port['local']['position_m'];world=point(local,placement)
            dist=np.linalg.norm(target-np.array(world[:2]),axis=1);nearest=int(np.argmin(dist))
            port_rows.append({'port_id':port['id'],'source_position_m':local,'fitted_world_position_m':world,
                              'fitted_lonlat':list(frame.to_geographic(*world[:2])),
                              'nearest_actual_route_node_id':actual['node_ids'][nearest],
                              'nearest_actual_route_lonlat':actual['coordinates_lonlat'][nearest],
                              'distance_to_nearest_route_node_m':float(dist[nearest]),
                              'stage_source_Z_not_GSI_altitude':True})
        reversed_best=min((f for f in coarse if f['target_reversed']!=best['target_reversed']),key=lambda f:f['rms_residual_m'])
        matches.append({'stage_id':sid,'source_SHA256':PILOTS[sid][1], 'source_AI_nodes':source.tolist(),
                        'source_AI_role':'Supporting source road shape only; actual road surfaces and terminal edges retained P30 evidence',
                        'actual_OSM_road':actual,'best_geometric_hypothesis':best,'placement_proposal':placement,
                        'reversed_route_competitor':reversed_best,'curvature_feature_pairs':pairs,'ports':port_rows,
                        'source_curve_surface_evidence':source_feature_surfaces(sid,[p['source_feature'] for p in pairs],source_dir),
                        'reference_window_XY':target_window.tolist(),
                        'confidence':'Proposed geometric road match; multiple curve correspondences, independent named-road landmark validation still incomplete',
                        'native_rotated_release':'BLOCKED: original TerrainBlock yaw contract and omitted orientation defaults require evidence'})
    return {'schema':'nsjt-p32-real-road-matching/1','OSM_raw_sha256':sha(Path(raw_path).read_bytes()),
            'frame':frame.metadata(),'stages':matches,'accepted_world_modified':False,
            'precision':'Fit residuals are shape differences under selected correspondences, not survey precision or road-surface accuracy'}


def road_geometry_invariants(source_dir, ports_path, placements):
    """Reparse actual four source collision consumers; verify proposed rigid math."""
    from p1_geometry import parse_dae
    from p30_ports import geometry_triangles
    ports=json.loads(Path(ports_path).read_text())['ports']
    out=[]
    for port in ports:
        sid=port['stage_id'];path=Path(source_dir)/(PILOTS[sid][0]+'.zip')
        digest=sha(path.read_bytes())
        if digest!=PILOTS[sid][1]:raise ValueError('Source hash mismatch')
        consumer=port['source_consumer']
        with zipfile.ZipFile(path) as z:
            record=next(r for r in load_scene_records(z) if r['_member']==consumer['scene_member'] and r['_line']==consumer['scene_line'])
            payload=z.read(consumer['shape_member'])
            if sha(payload)!=consumer['shape_sha256']:raise ValueError('Retained source road shape mismatch')
            triangles,refs=geometry_triangles(parse_dae(payload),record,set(consumer['material_slots']))
        flat=triangles.reshape(-1,3)
        changed=np.array([point(p.tolist(),placements[sid]) for p in flat]).reshape(triangles.shape)
        if not np.array_equal(changed[:,:,2],triangles[:,:,2]):raise ValueError('Original road vertex Z changed')
        oldedge=np.roll(triangles,-1,axis=1)-triangles;newedge=np.roll(changed,-1,axis=1)-changed
        oldlength=np.linalg.norm(oldedge,axis=2);newlength=np.linalg.norm(newedge,axis=2)
        error=float(np.max(np.abs(oldlength-newlength)))
        oldxy=np.linalg.norm(oldedge[:,:,:2],axis=2);newxy=np.linalg.norm(newedge[:,:,:2],axis=2)
        mask=(oldxy>1e-8)&(newxy>1e-8)
        grade=float(np.max(np.abs(oldedge[:,:,2][mask]/oldxy[mask]-newedge[:,:,2][mask]/newxy[mask])))
        oldn=np.cross(oldedge[:,0],oldedge[:,1]);newn=np.cross(newedge[:,0],newedge[:,1]);valid=np.linalg.norm(oldn,axis=1)>1e-10
        tilt=float(np.max(np.abs(oldn[valid,2]/np.linalg.norm(oldn[valid],axis=1)-newn[valid,2]/np.linalg.norm(newn[valid],axis=1))))
        if error>1e-8 or grade>1e-7 or tilt>1e-8:raise ValueError('Rigid source road invariant failed')
        out.append({'port_id':port['id'],'source_shape':consumer['shape_member'],'source_shape_sha256':sha(payload),
                    'source_collisionType':record.get('collisionType','<omitted>'),'triangles_checked':len(triangles),
                    'all_vertex_Z_exact':True,'maximum_edge_length_difference_m':error,
                    'maximum_edge_grade_ratio_difference':grade,'maximum_face_normal_vertical_component_difference':tilt,
                    'topology_indices_and_original_payload':'Read-only original; no rewritten geometry output',
                    'native_contact':'Not established by this mathematical invariant test'})
        if sha(path.read_bytes())!=digest:raise ValueError('Source archive changed')
    return {'schema':'nsjt-p32-source-road-invariants/1','checks':out,'native_transformed_collision':'Unknown; rotated release blocked'}


def sha(data): return hashlib.sha256(data).hexdigest()


def audit_sources(source_dir, placements=None):
    """Account for all retained source scenes/forests; do not emit game packages."""
    placements = placements or {k: {'yaw_degrees': 30, 'translation_xy_m': [1000, 2000], 'scale': 1} for k in PILOTS}
    stages = []
    defaults = {'TSStatic': {'position': [0, 0, 0], 'evidence': 'reports/p25_candidate_live_review01/precheck.local.json positions.p25_omitted_position_witness; only observed class origin'}}
    for sid, (level, expected) in PILOTS.items():
        path = Path(source_dir) / (level + '.zip')
        before = sha(path.read_bytes())
        if before != expected:
            raise ValueError('Original archive fingerprint mismatch: ' + sid)
        with zipfile.ZipFile(path) as z:
            rows = load_scene_records(z)
            disposition, forests, routes = [], [], []
            for row in rows:
                transformed, status = transform_record(row, placements[sid], defaults=defaults)
                disposition.append({'source': row['_member'] + ':' + str(row['_line']), 'class': row['class'],
                                    'source_sha256': sha(json.dumps(row, sort_keys=True).encode()),
                                    'status': status, 'generated_analysis': transformed})
                if row['class'] == 'DecalRoad':
                    routes.append({'source_member': row['_member'], 'source_line': row['_line'], 'nodes': row['nodes'],
                                   'evidence': 'Supporting AI alignment; terminal surface proven independently in P30 catalog'})
            for member in sorted(z.namelist()):
                if not member.endswith('.forest4.json'):
                    continue
                source = [json.loads(s) for s in z.read(member).splitlines() if s.strip()]
                changed = [transform_forest(r, placements[sid]) for r in source]
                if any(a['pos'][2] != b['pos'][2] or {k: v for k, v in a.items() if k not in ('pos', 'rotationMatrix')} != {k: v for k, v in b.items() if k not in ('pos', 'rotationMatrix')} for a, b in zip(source, changed)):
                    raise ValueError('Forest source preservation failed')
                forests.append({'member': member, 'count': len(source), 'source_sha256': sha(z.read(member)),
                                'transformed_sha256': sha(json.dumps(changed, sort_keys=True, allow_nan=False).encode()),
                                'all_Z_and_nonspatial_attributes_exact': True})
            daes = [{'member': n, 'sha256': sha(z.read(n))} for n in sorted(z.namelist()) if n.lower().endswith('.dae')]
        if sha(path.read_bytes()) != before:
            raise ValueError('Source archive changed')
        stages.append({'id': sid, 'source_archive': str(path), 'source_sha256': before, 'placement_proposal': placements[sid],
                       'scene_records': disposition, 'forest_partitions': forests, 'source_DAE': daes, 'supporting_AI_routes': routes,
                       'rotated_release': 'BLOCKED', 'blocking_classes': sorted(set(r['class'] for r in disposition if r['status']['status'] == 'Blocked')),
                       'original_Z_preservation': 'Exact copied values; no Z transformation; source payloads read-only'})
    return {'schema': 'nsjt-p32-stage-audit/1', 'stages': stages,
            'native_status': 'Not run; no rotated world package authorized',
            'accepted_layout': {'akina': {'yaw_degrees': 0, 'translation_xy_m': [0, 0], 'scale': 1},
                                'akagi': {'yaw_degrees': 0, 'translation_xy_m': [4760.9279, 0], 'scale': 1}}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('operation', choices=('audit', 'match', 'invariants'), nargs='?', default='audit')
    ap.add_argument('--source-dir', type=Path, default=Path(r'D:\Initial D The Arcade Map Ports'))
    ap.add_argument('--raw-osm', type=Path, default=Path(r'D:\NotSoJapanToge_Geodata\p32\raw\osm_highways.json'))
    ap.add_argument('--ports', type=Path, default=ROOT/'reports/p30_ports01/catalog.json')
    ap.add_argument('--placements', type=Path)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    placements=json.loads(args.placements.read_text()) if args.placements else None
    if args.operation=='match': value=matching_report(args.raw_osm,args.source_dir,args.ports)
    elif args.operation=='invariants':
        if placements is None: raise ValueError('Explicit placement proposal required for invariants')
        value=road_geometry_invariants(args.source_dir,args.ports,placements)
    else: value = audit_sources(args.source_dir, placements)
    payload = (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()
    if args.output.exists() and args.output.read_bytes() != payload:
        raise ValueError('Preserve prior evidence; choose a fresh output')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if not args.output.exists(): args.output.write_bytes(payload)
    print(json.dumps({'output': str(args.output), 'sha256': sha(payload), 'native_ready': False}))


if __name__ == '__main__': main()
