"""Versioned source-independent connection contracts; no game operations."""
from __future__ import annotations
import hashlib
import json
import math
import copy
import numpy as np

SCHEMA='nsjt-connections-1'

def canonical(value):
    return (json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()

def fingerprint(value):return hashlib.sha256(canonical(value)).hexdigest()

def vector(value):
    a=np.asarray(value,dtype=float)
    if a.shape!=(3,) or not np.isfinite(a).all():raise ValueError('Finite XYZ vector required')
    return a

def unit(value):
    a=vector(value);length=np.linalg.norm(a)
    if length<1e-10:raise ValueError('Nonzero direction required')
    return a/length

def rigid_transform(points,transform,direction=False):
    """Planning supports rigid yaw; actual stage assembly yaw needs its own gate."""
    if transform.get('scale',1)!=1:raise ValueError('Original stage scaling prohibited')
    shift=vector(transform['translation_m']);yaw=float(transform.get('yaw_degrees',0))
    if not math.isfinite(yaw):raise ValueError('Finite yaw required')
    a=math.radians(yaw);c,s=math.cos(a),math.sin(a)
    r=np.array([[c,-s,0],[s,c,0],[0,0,1]])
    p=np.asarray(points,float)
    if p.shape[-1:]!=(3,) or not np.isfinite(p).all():raise ValueError('Finite XYZ data required')
    return p@r.T+(0 if direction else shift)

def validate_profile(p):
    required=('width_m','max_grade','min_horizontal_radius_m','min_vertical_radius_m',
              'max_crossfall','sample_spacing_m','deck_depth_m','vehicle_clearance_m','seam_tolerance_m',
              'transition_length_m','max_bank_rate_radians_per_m','lateral_clearance_m')
    for k in required:
        if type(p.get(k)) not in (float,int) or not math.isfinite(p[k]) or p[k]<=0:
            raise ValueError('Positive finite profile field required: '+k)
    if p['max_grade']>=1 or p['max_crossfall']>=1:raise ValueError('Unsupported technical grade/bank')
    if 'cross_section_transition_m' in p and (not math.isfinite(p['cross_section_transition_m']) or p['cross_section_transition_m']<=0):raise ValueError('Positive crown transition required')
    if p.get('schema')!=SCHEMA or not p.get('design_rationale'):raise ValueError('Versioned declared profile required')
    return p

def validate_port(p):
    for k in ('id','stage_id','source_consumer'):
        if not p.get(k):raise ValueError('Source-qualified port field required: '+k)
    for k in ('position_m','left_edge_m','right_edge_m'):vector(p[k])
    for k in ('outward_tangent_unit','surface_normal_unit'):
        if abs(np.linalg.norm(vector(p[k]))-1)>1e-5:raise ValueError('Port direction must be normalized')
    if p['surface_normal_unit'][2]<=0:raise ValueError('Upward road surface normal required')
    if abs(float(vector(p['surface_normal_unit'])@vector(p['outward_tangent_unit'])))>.02:raise ValueError('Port tangent/normal inconsistent')
    if np.linalg.norm(vector(p['left_edge_m'])-vector(p['right_edge_m']))<1:raise ValueError('Degenerate port width')
    return p

def place_port(port,transform):
    """Recompute world evidence from immutable local measurements, never world
    on world. Planning yaw is supported; full-stage yaw assembly is a later gate.
    """
    result=copy.deepcopy(port);local=port['local'];world=copy.deepcopy(local)
    for field in ('position_m','left_edge_m','right_edge_m','edge_polyline_m','surface_center_m'):
        if local.get(field) is not None:world[field]=rigid_transform(local[field],transform).tolist()
    for field in ('outward_tangent_unit','surface_normal_unit'):
        world[field]=rigid_transform(local[field],transform,direction=True).tolist()
    for section in world.get('incoming_cross_sections',[]):
        section['same_lateral_breakpoint_positions_m']=[None if v is None else rigid_transform(v,transform).tolist() for v in section['same_lateral_breakpoint_positions_m']]
        section['surface_normals_unit']=[None if v is None else rigid_transform(v,transform,direction=True).tolist() for v in section['surface_normals_unit']]
    result.update(world=world,transform=copy.deepcopy(transform))
    return result

def connection_key(start,end,profile,waypoints,stage_transforms,environment_digest):
    """Only this edge's ports/transforms/environment enter its incremental key."""
    transforms={k:stage_transforms[k] for k in sorted({start['stage_id'],end['stage_id']})}
    return fingerprint({'schema':SCHEMA,'start':start,'end':end,'profile':profile,
        'waypoints':waypoints,'stage_transforms':transforms,'environment_digest':environment_digest})

def affected_edges(graph,changed_stage_ids):
    changed=set(changed_stage_ids)
    return sorted(e['id'] for e in graph['connections'] if changed.intersection((e['from_stage'],e['to_stage'])))

def make_world_graph(stages,ports,candidates,selected=None):
    ids={p['id'] for p in ports}
    if len(ids)!=len(ports):raise ValueError('Duplicate port IDs')
    by_id={p['id']:p for p in ports};edges=[]
    for c in candidates:
        if c['from_port'] not in ids or c['to_port'] not in ids:raise ValueError('Unresolved graph port')
        edges.append({'id':c['id'],'from_stage':by_id[c['from_port']]['stage_id'],
            'to_stage':by_id[c['to_port']]['stage_id'],'from_port':c['from_port'],'to_port':c['to_port'],
            'status':c['feasibility'],'selected':c['id']==selected,'geometry_reference':c.get('geometry_reference'),
            'validation':{'static':c['feasibility'],'native':'Unknown'}})
    return {'schema':SCHEMA,'level':'not_so_japan_toge','stages':stages,'ports':sorted(ids),
        'connections':edges,'production_transition_system':'Continuous physical roads inside one level'}
