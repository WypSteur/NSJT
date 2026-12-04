"""Static triangle-supported endpoint measurements; no BeamNG integration.

AI nodes nominate terminal zones only. Every populated surface measurement
requires actual triangle intersection. Results are inspection candidates,
not certified drivable/external connection points.
"""
import math
import numpy as np


def unit(vector):
    vector = np.asarray(vector, dtype=float)
    length = np.linalg.norm(vector)
    if not np.isfinite(length) or length < 1e-12:
        raise ValueError('cannot normalize zero or nonfinite vector')
    return vector / length


def vertical_hits(triangles, xy, tolerance=1e-8):
    """Return barycentric intersections of a vertical line with triangles."""
    triangles = np.asarray(triangles, dtype=float).reshape(-1, 3, 3)
    if not np.isfinite(triangles).all():
        raise ValueError('nonfinite triangles')
    a = triangles[:, 0]
    u = triangles[:, 1] - a
    v = triangles[:, 2] - a
    p = np.asarray(xy) - a[:, :2]
    det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    good = np.abs(det) > 1e-12
    beta = np.divide(p[:, 0] * v[:, 1] - p[:, 1] * v[:, 0], det,
                     out=np.full(len(det), np.nan), where=good)
    gamma = np.divide(u[:, 0] * p[:, 1] - u[:, 1] * p[:, 0], det,
                      out=np.full(len(det), np.nan), where=good)
    good &= (beta >= -tolerance) & (gamma >= -tolerance) & (beta + gamma <= 1 + tolerance)
    result = []
    for index in np.flatnonzero(good):
        normal = unit(np.cross(u[index], v[index]))
        if normal[2] < 0:
            normal = -normal
        point = a[index] + beta[index] * u[index] + gamma[index] * v[index]
        result.append({'triangle_index': int(index), 'point': point,
                       'normal': normal, 'barycentric': [1-beta[index]-gamma[index], beta[index], gamma[index]]})
    return sorted(result, key=lambda h: (float(h['point'][2]), h['triangle_index']))


def cross_section(triangles, center, outward_xy, merge_tolerance_m=0.03, height_tolerance_m=0.05):
    """Intersect a vertical plane normal to outward_xy; merge connected spans.

    Width is of selected semantic mesh surface, not an in-game drivable width.
    Positive lateral coordinate is left looking outward. Tolerances are
    numerical analysis settings, not physical acceptance thresholds.
    """
    triangles = np.asarray(triangles, float).reshape(-1, 3, 3)
    center = np.asarray(center, float)
    tangent = unit(np.r_[np.asarray(outward_xy)[:2], 0.0])
    lateral = np.array([-tangent[1], tangent[0], 0.0])
    distance = (triangles - center) @ tangent
    mask = (distance.min(axis=1) <= 1e-9) & (distance.max(axis=1) >= -1e-9)
    intervals = []
    for index in np.flatnonzero(mask):
        tri = triangles[index]
        points = []
        for j in range(3):
            k = (j + 1) % 3
            dj, dk = distance[index, j], distance[index, k]
            if abs(dj) <= 1e-9:
                points.append(tri[j])
            if dj * dk < -1e-18:
                points.append(tri[j] + (tri[k] - tri[j]) * dj / (dj - dk))
        if len(points) < 2:
            continue
        points = sorted(points, key=lambda p: float((p-center) @ lateral))
        lo, hi = points[0], points[-1]
        slo, shi = float((lo-center) @ lateral), float((hi-center) @ lateral)
        if shi-slo < 1e-8:
            continue
        # Reject another deck well above/below the nominated support height.
        if min(abs(lo[2]-center[2]), abs(hi[2]-center[2])) > 5.0:
            continue
        intervals.append({'lo': slo, 'hi': shi, 'right': lo, 'left': hi, 'triangles': [int(index)]})
    intervals.sort(key=lambda s: (s['lo'], s['hi']))
    # Connected components prevent intervals from other decks interleaving
    # and splitting a continuous span on this deck.
    parents=list(range(len(intervals)))
    def find(i):
        while parents[i]!=i:
            parents[i]=parents[parents[i]]
            i=parents[i]
        return i
    def height(span,pos):
        f=(pos-span['lo'])/(span['hi']-span['lo'])
        return span['right'][2]+f*(span['left'][2]-span['right'][2])
    for i,span in enumerate(intervals):
        for j in range(i+1,len(intervals)):
            other=intervals[j]
            if other['lo']>span['hi']+merge_tolerance_m:
                break
            s=max(span['lo'],other['lo'])
            if abs(height(span,s)-height(other,s))<=height_tolerance_m:
                parents[find(j)]=find(i)
    groups={}
    for i,span in enumerate(intervals):
        groups.setdefault(find(i),[]).append(span)
    merged=[]
    for spans in groups.values():
        right=min(spans,key=lambda s:s['lo'])
        left=max(spans,key=lambda s:s['hi'])
        central=[s for s in spans if s['lo']<=1e-6 and s['hi']>=-1e-6]
        merged.append({'lo':right['lo'],'hi':left['hi'],'right':right['right'],
            'left':left['left'],'triangles':[i for s in spans for i in s['triangles']],
            'central_height_error':min((abs(height(s,0)-center[2]) for s in central),default=float('inf'))})
    containing=[s for s in merged if s['lo']<=1e-6 and s['hi']>=-1e-6 and np.isfinite(s['central_height_error'])]
    if not containing:
        return None
    best=min(containing,key=lambda s:s['central_height_error'])
    return {'right_edge': best['right'], 'left_edge': best['left'],
            'horizontal_width_m': best['hi']-best['lo'],
            'surface_chord_width_m': float(np.linalg.norm(best['left']-best['right'])),
            'crossfall_radians': math.atan2(best['left'][2]-best['right'][2],best['hi']-best['lo']),
            'triangle_indices': sorted(set(best['triangles'])),
            'disconnected_span_count': len(merged), 'lateral_unit': lateral}


def boundary_edges(triangles, weld_decimals=4):
    """Geometric boundary of selected triangle soup at an explicit weld precision."""
    tri = np.asarray(triangles,float).reshape(-1,3,3)
    edges = tri[:,[[0,1],[1,2],[2,0]],:].reshape(-1,2,3)
    rounded = np.round(edges,weld_decimals)
    swap = np.array([tuple(a)>tuple(b) for a,b in rounded])
    rounded[swap] = rounded[swap,::-1,:]
    keys = np.ascontiguousarray(rounded).reshape(-1,6)
    _, first, counts = np.unique(keys,axis=0,return_index=True,return_counts=True)
    return edges[first[counts==1]]


def geometry_tangent(edges, point, hint, radius_m=30):
    """Estimate local longitudinal axis from boundary directions; AI fixes sign.

    Boundary directions must align within 45 degrees of the route hint.
    This is an explicit local estimator; ambiguity/curvature remains recorded.
    """
    if len(edges)==0:
        return None
    edges=np.asarray(edges,float)
    d=edges[:,1,:2]-edges[:,0,:2]
    length=np.linalg.norm(d,axis=1)
    mid=edges.mean(axis=1)
    distance=np.linalg.norm(mid-np.asarray(point),axis=1)
    hint=unit(np.asarray(hint)[:2])
    valid=(length>1e-6)&(distance<radius_m)
    directions=np.divide(d,length[:,None],out=np.zeros_like(d),where=length[:,None]>0)
    valid &= np.abs(directions@hint)>=math.sqrt(.5)
    if np.count_nonzero(valid)<2:
        return None
    weights=length[valid]/(1+distance[valid]**2)
    tensor=np.einsum('i,ij,ik->jk',weights,directions[valid],directions[valid])
    values,vectors=np.linalg.eigh(tensor)
    axis=vectors[:,-1]
    if axis@hint<0:axis=-axis
    return {'direction_xy':axis,'boundary_segment_count':int(np.count_nonzero(valid)),
            'axis_eigenvalue_ratio':float(values[-1]/max(values[0],1e-12)),
            'angle_from_ai_hint_degrees':math.degrees(math.acos(float(np.clip(axis@hint,-1,1)))),
            'radius_m':radius_m,'weld_precision_m':.0001}


def probe_boundary(edges, center, tangent, maximum_distance_m=100):
    """First nearby boundary along tangent; may be a roadside on a curve."""
    center=np.asarray(center,float);tangent=np.asarray(tangent,float)
    horizontal=unit(tangent[:2]);slope=tangent[2]/np.linalg.norm(tangent[:2])
    hits=[]
    def cross(a,b):return a[0]*b[1]-a[1]*b[0]
    for index,edge in enumerate(edges):
        a,b=edge;delta=b-a;denom=cross(horizontal,delta[:2])
        if abs(denom)<1e-12:continue
        offset=a[:2]-center[:2]
        distance=cross(offset,delta[:2])/denom
        fraction=cross(offset,horizontal)/denom
        if distance<=1e-5 or distance>maximum_distance_m or not -1e-8<=fraction<=1+1e-8:continue
        point=a+fraction*delta
        plane_delta=point[2]-(center[2]+distance*slope)
        if abs(plane_delta)>.5:continue
        alignment=abs(unit(delta[:2])@horizontal)
        hits.append({'boundary_edge_index':index,'position_m':point.tolist(),
            'distance_along_outward_xy_m':float(distance),
            'edge_direction_alignment_with_outward':float(alignment),
            'classification':'transverse geometric boundary candidate' if alignment<.5 else 'possible roadside boundary; tangent may leave curved road',
            'plane_height_delta_m':float(plane_delta),
            'external_clearance_verified':False,
            'note':'First selected-surface boundary intersection; topology/seam/barrier/other-surface checks still required'})
    return min(hits,key=lambda h:h['distance_along_outward_xy_m']) if hits else None


def measure_candidate(triangles, ai_nodes, end, max_seed_nodes=12):
    if end not in ('start', 'end'):
        raise ValueError('end must be start or end')
    nodes = np.asarray(ai_nodes, float)
    if len(nodes) < 2 or nodes.ndim != 2 or nodes.shape[1] < 3:
        raise ValueError('at least two XYZ AI nodes required')
    order = range(min(max_seed_nodes,len(nodes)-1)) if end == 'start' else range(len(nodes)-1,max(-1,len(nodes)-1-max_seed_nodes),-1)
    edges=boundary_edges(triangles)
    for index in order:
        seed = nodes[index,:3]
        hits = vertical_hits(triangles,seed[:2])
        if not hits:
            continue
        hit = min(hits,key=lambda h: abs(h['point'][2]-seed[2]))
        if abs(hit['point'][2]-seed[2]) > 20:
            continue
        inner = min(index+2,len(nodes)-1) if end == 'start' else max(index-2,0)
        ai_direction = unit(np.r_[seed[:2]-nodes[inner,:2],0])
        geometry_direction=geometry_tangent(edges,hit['point'],ai_direction)
        if geometry_direction is None:
            continue
        direction=np.r_[geometry_direction['direction_xy'],0]
        section = cross_section(triangles,hit['point'],direction)
        if section is None:
            continue
        midpoint = (section['left_edge']+section['right_edge'])/2
        central_hits = vertical_hits(triangles,midpoint[:2])
        central_hit = min(central_hits,key=lambda h: abs(h['point'][2]-midpoint[2])) if central_hits else hit
        normal = central_hit['normal']
        if abs(normal[2]) < 1e-6:
            continue
        dz = -(normal[:2] @ direction[:2])/normal[2]
        tangent = unit(np.r_[direction[:2],dz])
        sensitivity=[]
        for radius in (15,45):
            estimate=geometry_tangent(edges,central_hit['point'],ai_direction,radius)
            if estimate is None:
                sensitivity.append({'radius_m':radius,'supported':False});continue
            sec=cross_section(triangles,central_hit['point'],estimate['direction_xy'])
            sensitivity.append({'radius_m':radius,'supported':sec is not None,
                'angle_from_ai_hint_degrees':estimate['angle_from_ai_hint_degrees'],
                'horizontal_width_m':sec['horizontal_width_m'] if sec else None})
        return {
            'status':'Observed', 'candidate_zone':end,
            'external_connection_status':'Unknown: terminal-zone surface sample; not an approved connection boundary',
            'ai_seed_index':int(index), 'ai_seed_xyz':seed.tolist(),
            'ai_vertical_offset_m':float(hit['point'][2]-seed[2]),
            'position_m':central_hit['point'].tolist(),
            'outward_tangent_unit':tangent.tolist(), 'surface_normal_unit':normal.tolist(),
            'outward_bearing_degrees_from_source_x':math.degrees(math.atan2(tangent[1],tangent[0])),
            'grade_radians':math.atan2(tangent[2],np.linalg.norm(tangent[:2])),
            'grade_percent':float(tangent[2]/np.linalg.norm(tangent[:2])*100),
            'crossfall_radians':section['crossfall_radians'],
            'crossfall_percent':math.tan(section['crossfall_radians'])*100,
            'semantic_surface_horizontal_width_m':section['horizontal_width_m'],
            'semantic_surface_chord_width_m':section['surface_chord_width_m'],
            'drivable_width_m':None,
            'left_edge_m':section['left_edge'].tolist(), 'right_edge_m':section['right_edge'].tolist(),
            'support_triangle_index':central_hit['triangle_index'],
            'support_barycentric':list(map(float,central_hit['barycentric'])),
            'support_plane_residual_m':float(abs((np.asarray(triangles)[central_hit['triangle_index'],0]-central_hit['point'])@normal)),
            'geometry_tangent_evidence':{k:v for k,v in geometry_direction.items() if k!='direction_xy'},
            'estimator_sensitivity_not_survey_error':sensitivity,
            'geometric_boundary_probe':probe_boundary(edges,central_hit['point'],tangent),
            'cross_section_triangle_indices':section['triangle_indices'],
            'vertical_hit_count':len(hits), 'disconnected_span_count':section['disconnected_span_count'],
            'validation':{'in_game_verified':False,'artistic_acceptance':None,
                          'position_uncertainty_m':None,'angular_uncertainty_radians':None},
            'method':'AI terminal seed -> vertical triangle intersection -> local boundary-edge direction tensor (AI selects longitudinal family/sign) -> lateral connected triangle slice -> midpoint surface support; grade from central triangle plane; normal flipped upward',
            'unknowns':['Physical contact and effective drivable width','External corridor, barriers and safe clearance','Runtime import/LOD/default-transform equivalence','Survey error is not calibrated; numerical settings are not accuracy claims'],
        }
    return {'status':'Unknown','candidate_zone':end,'position_m':None,
            'reason':'No supported triangle intersection/cross-section near nominated AI terminal zone',
            'validation':{'in_game_verified':False}}


def validate_candidate(candidate, triangles, tolerance=1e-5):
    if candidate.get('position_m') is None:
        return False
    p = np.asarray(candidate['position_m'])
    t = np.asarray(candidate['outward_tangent_unit'])
    n = np.asarray(candidate['surface_normal_unit'])
    width = candidate['semantic_surface_horizontal_width_m']
    return bool(np.isfinite(p).all() and width > 0 and
                abs(np.linalg.norm(t)-1) < tolerance and abs(np.linalg.norm(n)-1) < tolerance and
                abs(t@n) < tolerance and n[2] > 0 and
                any(np.linalg.norm(h['point']-p) < tolerance for h in vertical_hits(triangles,p[:2])))
