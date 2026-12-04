"""P3 swept full-width clearance, against retained source triangles.

This is geometric obstruction evidence, never native tire/contact acceptance.
Triangle refinement uses the separating-axis theorem against six tetrahedra
covering each piecewise-linear road/vehicle envelope. AABB overlap is only a
broad-phase nomination. There is no endpoint-radius exception.
"""
from __future__ import annotations
import itertools
import json
from pathlib import Path
import zipfile
import numpy as np
from p1_geometry import parse_dae, apply_transform, scene_transform, load_scene_records

ROOT = Path(__file__).resolve().parents[1]
TETRAS = ((0,1,2,6),(0,2,3,6),(0,3,7,6),(0,7,4,6),(0,4,5,6),(0,5,1,6))
EDGES = tuple(itertools.combinations(range(4),2))
FACES = ((0,1,2),(0,1,3),(0,2,3),(1,2,3))


def _array(value, shape):
    a=np.asarray(value,dtype=float)
    if a.shape[-len(shape):] != shape or not np.isfinite(a).all():
        raise ValueError('Nonfinite or invalid geometry shape')
    return a


def bounds_overlap(a,b,tolerance=0.):
    a=np.asarray(a,float);b=np.asarray(b,float)
    return np.all(a[1] >= b[0]-tolerance) and np.all(b[1] >= a[0]-tolerance)


def triangle_tetra_interior(triangles,tetra,tolerance=1e-7):
    """Indices of triangles meeting the closed tetrahedron (including contact).

    Faces, triangle normal and every triangle-edge/tetra-edge cross product are
    SAT axes. Zero-length axes are ignored. Closed internal tetrahedron faces
    prevent false negatives for triangles coinciding with decomposition planes.
    """
    ts=_array(triangles,(3,3)).reshape(-1,3,3);v=_array(tetra,(4,3))
    if abs(np.linalg.det((v[1:]-v[0]).T)) < 1e-10:return np.array([],dtype=int)
    keep=np.ones(len(ts),dtype=bool)
    te=np.roll(ts,-1,axis=1)-ts
    def axis_test(axis):
        nonlocal keep
        axis=np.broadcast_to(axis,(len(ts),3));norm=np.linalg.norm(axis,axis=1)
        good=norm>1e-12
        axis=np.divide(axis,norm[:,None],out=np.zeros_like(axis),where=good[:,None])
        pa=np.einsum('nij,nj->ni',ts,axis);pb=axis@v.T
        separated=(pa.max(axis=1)<pb.min(axis=1)-tolerance)|(pb.max(axis=1)<pa.min(axis=1)-tolerance)
        keep &= ~(good & separated)
    for f in FACES:axis_test(np.cross(v[f[1]]-v[f[0]],v[f[2]]-v[f[0]]))
    axis_test(np.cross(te[:,0],te[:,1]))
    for a,b in EDGES:
        for j in range(3):axis_test(np.cross(te[:,j],v[b]-v[a]))
    return np.flatnonzero(keep)


def swept_cells(sections,depth=0.4,vehicle_height=2.5,margin=0.):
    """Nx2x3 left/right deck edges -> piecewise full-width swept solid cells.

    Height/depth are vertical design clearances, not measured vehicle geometry.
    Positive margin expands horizontally at each cross-section.
    """
    s=_array(sections,(2,3)).copy()
    if s.ndim!=3 or len(s)<2 or depth<0 or vehicle_height<=0 or margin<0:
        raise ValueError('Invalid swept-envelope parameters')
    d=s[:,0]-s[:,1];d[:,2]=0;norm=np.linalg.norm(d,axis=1)
    if np.any(norm<1e-8):raise ValueError('Zero-width cross-section')
    d=d/norm[:,None]*margin;s[:,0]+=d;s[:,1]-=d
    cells=[]
    for i in range(len(s)-1):
        # bottom 0: left A, 1:right A, 2:right B, 3:left B; top+4
        base=np.array([s[i,0],s[i,1],s[i+1,1],s[i+1,0]])
        v=np.concatenate((base-[0,0,depth],base+[0,0,vehicle_height]))
        cells.append({'index':i,'vertices':v,'bounds':np.array([v.min(axis=0),v.max(axis=0)])})
    return cells


def _shared_edge_only(triangle,edge,inward,tolerance):
    """Permit only a source triangle ending at the exact supplied deck edge."""
    d=(triangle-edge[0])@inward
    if np.max(d)>tolerance or np.min(np.abs(d))>tolerance:return False
    touches=triangle[np.abs(d)<=tolerance]
    good=np.zeros(len(touches),dtype=bool)
    for a,b in zip(edge,edge[1:]):
        direction=b-a;denom=direction@direction
        if denom<1e-12:continue
        t=(touches-a)@direction/denom;closest=a+t[:,None]*direction
        good|=(t>=-tolerance)&(t<=1+tolerance)&(np.linalg.norm(touches-closest,axis=1)<=tolerance)
    return bool(np.all(good))


def _clip_triangle_tetra(triangle,tetra,tolerance):
    polygon=list(np.asarray(triangle,float))
    for face in FACES:
        a,b,c=tetra[list(face)];n=np.cross(b-a,c-a);length=np.linalg.norm(n)
        if length<1e-12:continue
        n/=length
        if (tetra.mean(axis=0)-a)@n<0:n=-n
        if not polygon:break
        result=[]
        for p,q in zip(polygon,polygon[1:]+polygon[:1]):
            dp=(p-a)@n;dq=(q-a)@n;ip=dp>=-tolerance;iq=dq>=-tolerance
            if ip:result.append(p)
            if ip!=iq and abs(dp-dq)>1e-15:result.append(p+(q-p)*dp/(dp-dq))
        polygon=result
    return np.array(polygon).reshape(-1,3)


def _points_on_polyline(points,edge,tolerance):
    points=np.asarray(points,float);edge=np.asarray(edge,float)
    good=np.zeros(len(points),dtype=bool)
    for a,b in zip(edge,edge[1:]):
        d=b-a;denom=d@d
        if denom<1e-15:continue
        t=np.clip((points-a)@d/denom,0,1);q=a+t[:,None]*d
        good|=np.linalg.norm(points-q,axis=1)<=tolerance
    return bool(np.all(good))


def _contact_only_on_edge(triangle,vertices,edge,tolerance):
    for tetra in TETRAS:
        poly=_clip_triangle_tetra(triangle,vertices[list(tetra)],tolerance)
        if len(poly) and not _points_on_polyline(poly,edge,tolerance):return False
    return True


def check_sections(sections,obstacles,depth=0.4,vehicle_height=2.5,margin=0.,tolerance=1e-7,junctions=()):
    cells=swept_cells(sections,depth,vehicle_height,margin);hits=[];unknown=[];broad=0
    cell_boxes=np.array([c['bounds'] for c in cells])
    for obstacle in obstacles:
        box=np.asarray(obstacle['bounds'],float)
        indices=np.flatnonzero(np.all(cell_boxes[:,1]>=box[0],axis=1)&np.all(cell_boxes[:,0]<=box[1],axis=1))
        selected=[cells[i] for i in indices]
        if not selected:continue
        broad+=1
        if obstacle.get('triangles') is None:
            unknown.append({'id':obstacle['id'],'kind':obstacle.get('kind'),
                'reason':obstacle.get('unknown','No exact supported geometry available'),
                'segments':[c['index'] for c in selected]});continue
        tri=_array(obstacle['triangles'],(3,3)).reshape(-1,3,3)
        lo=tri.min(axis=1);hi=tri.max(axis=1)
        for c in selected:
            mask=np.all(hi>=c['bounds'][0],axis=1)&np.all(lo<=c['bounds'][1],axis=1)
            indices=np.flatnonzero(mask)
            if not len(indices):continue
            inside=set()
            for tetra in TETRAS:
                inside.update(int(indices[k]) for k in triangle_tetra_interior(tri[indices],c['vertices'][list(tetra)],tolerance))
            for joint in junctions:
                if joint['obstacle_id']!=obstacle['id']:continue
                end=joint['end'];at=0 if end=='start' else len(cells)-1
                if end not in ('start','end'):raise ValueError('Invalid junction end')
                if c['index']!=at:continue
                section=np.asarray(sections[0 if end=='start' else -1],float)
                edge=np.asarray(joint['edge'],float)
                if edge.ndim!=2 or edge.shape[1]!=3 or len(edge)<2 or not np.allclose(edge[[0,-1]],section,rtol=0,atol=tolerance):
                    raise ValueError('Junction exception must equal the exact generated section')
                lateral=section[0]-section[1];inward=np.cross(lateral,[0,0,1.])
                delta=np.mean(sections[1],axis=0)-np.mean(section,axis=0) if end=='start' else np.mean(sections[-2],axis=0)-np.mean(section,axis=0)
                if inward@delta<0:inward=-inward
                inward/=np.linalg.norm(inward)
                source_edge=np.asarray(joint.get('source_edge',edge),float)
                # Source edge is the entire measured cross section; a source
                # triangle can span several checked strips. The generated strip
                # still must coincide with its independently supplied section.
                inside={k for k in inside if not _contact_only_on_edge(tri[k],c['vertices'],source_edge,tolerance)}
            if inside:hits.append({'id':obstacle['id'],'kind':obstacle.get('kind'),
                'segment':c['index'],'triangle_indices':sorted(inside),'triangle_count':len(inside)})
    return {'schema':'nsjt-clearance-1','status':'Blocked' if hits else ('Unknown' if unknown else 'Verified static envelope clearance'),
        'method':'Closed triangle/tetrahedron SAT; exceptions only for nominated source triangles touching the exact shared deck edge',
        'segments':len(cells),'broadphase_candidates':broad,'refined_intersections':hits,'unresolved':unknown,
        'design_clearances':{'depth_m':depth,'vehicle_height_m':vehicle_height,'lateral_margin_m':margin,'numerical_tolerance_m':tolerance},
        'limitations':['Piecewise-linear sampled envelope; caller must bound backend interpolation between samples',
                      'Source triangles across all authored details are conservative scenery protection, not native collision selection',
                      'Static evidence does not establish tire forces, surface friction or native contacts']}


def frame_sections(frames,margin=0.):
    """Common lateral lattice retaining every supplied breakpoint."""
    original=[np.array(f.get('cross_section',[f['left'],f['right']]),float) for f in frames]
    margins=np.broadcast_to(np.asarray(margin,float),(len(frames),))
    if np.any(margins<0) or not np.isfinite(margins).all():raise ValueError('Invalid lateral margins')
    for section,m in zip(original,margins):
        direction=section[0]-section[-1];direction[2]=0;direction/=np.linalg.norm(direction)
        section[0]+=direction*m;section[-1]-=direction*m
    fractions=[]
    for frame,section in zip(frames,original):
        if 'cross_section_fractions' in frame:
            frac=np.asarray(frame['cross_section_fractions'],float)
            if len(frac)!=len(section) or frac[0]!=0 or frac[-1]!=1 or np.any(np.diff(frac)<=0):
                raise ValueError('Invalid supplied section fractions')
            fractions.append(frac);continue
        distances=np.r_[0,np.cumsum(np.linalg.norm(np.diff(section[:,:2],axis=0),axis=1))]
        if distances[-1]<1e-8:raise ValueError('Zero width cross section')
        fractions.append(distances/distances[-1])
    lattice=sorted(set(float(x) for f in fractions for x in f))
    cross=np.array([np.array([np.interp(lattice,frac,s[:,i]) for i in range(3)]).T for s,frac in zip(original,fractions)])
    return original,cross,margins


def check_frames(frames,obstacles,depth=0.4,vehicle_height=2.5,margin=0.,tolerance=1e-7,junctions=()):
    """Check every cross-section strip, including measured crowns/nonplanarity."""
    original,cross,margins=frame_sections(frames,margin)
    results=[]
    for strip in range(cross.shape[1]-1):
        js=[]
        for j in junctions:
            at=0 if j['end']=='start' else -1
            js.append(dict(j,edge=cross[at,strip:strip+2],source_edge=original[at]))
        results.append(check_sections(cross[:,strip:strip+2],obstacles,depth,vehicle_height,0.,tolerance,js))
    hits={};unknown={}
    for r in results:
        for h in r['refined_intersections']:
            key=(h['id'],h['segment']);hits.setdefault(key,dict(h,triangle_indices=[]))
            hits[key]['triangle_indices']=sorted(set(hits[key]['triangle_indices'])|set(h['triangle_indices']))
            hits[key]['triangle_count']=len(hits[key]['triangle_indices'])
        for u in r['unresolved']:unknown[u['id']]=u
    result=dict(results[0]);result.update(cross_section_strips=cross.shape[1]-1,
        refined_intersections=list(hits.values()),unresolved=list(unknown.values()),
        lateral_margin_m={'minimum':float(margins.min()),'maximum':float(margins.max())},
        status='Blocked' if hits else ('Unknown' if unknown else 'Verified static envelope clearance'))
    return result


def junction_contact_details(frames,obstacles,report,depth,vehicle_height,margin=0.,tolerance=1e-7):
    """Quantify flagged contact polygons; never erase a reported intersection."""
    original,cross,_=frame_sections(frames,margin);by_id={o['id']:o for o in obstacles};details=[]
    for hit in report['refined_intersections']:
        i=hit['segment']
        if i not in (0,len(frames)-2):continue
        end='start' if i==0 else 'end';at=0 if i==0 else -1;edge=original[at]
        tangent=np.asarray(frames[at]['tangent'],float)*(1 if at==0 else -1)
        outward=tangent.copy();outward[2]=0;outward/=np.linalg.norm(outward)
        lateral=edge[0]-edge[-1];lateral[2]=0;lateral/=np.linalg.norm(lateral)
        tris=by_id[hit['id']]['triangles'][hit['triangle_indices']];points=[]
        for strip in range(cross.shape[1]-1):
            cell=swept_cells(cross[i:i+2,strip:strip+2],depth,vehicle_height)[0]
            for triangle in tris:
                for tet in TETRAS:
                    poly=_clip_triangle_tetra(triangle,cell['vertices'][list(tet)],tolerance)
                    points.extend(poly.tolist())
        if not points:continue
        points=np.unique(np.array(points),axis=0);origin=np.asarray(frames[at]['position']);offset=points-origin
        section_lat=(edge-origin)@lateral;order=np.argsort(section_lat)
        elevations=np.interp(offset@lateral,section_lat[order],edge[order,2])
        distances=[]
        for p in points:
            distances.append(min(np.linalg.norm(p-(a+np.clip((p-a)@(b-a)/((b-a)@(b-a)),0,1)*(b-a))) for a,b in zip(edge,edge[1:])))
        details.append({'id':hit['id'],'kind':hit['kind'],'end':end,'segment':i,'triangle_indices':hit['triangle_indices'],
            'intersection_points_m':points.tolist(),'outward_station_m':[float(np.min(offset@outward)),float(np.max(offset@outward))],
            'lateral_m':[float(np.min(offset@lateral)),float(np.max(offset@lateral))],
            'height_above_section_m':[float(np.min(points[:,2]-elevations)),float(np.max(points[:,2]-elevations))],
            'max_distance_from_section_polyline_m':float(max(distances))})
    return details


def triangle_triangle_contacts(triangle,triangles,tolerance=1e-7):
    """Closed triangle/triangle SAT including in-plane axes for coplanar faces."""
    a=np.asarray(triangle,float);b=np.asarray(triangles,float).reshape(-1,3,3)
    ae=np.roll(a,-1,axis=0)-a;be=np.roll(b,-1,axis=1)-b
    an=np.cross(ae[0],ae[1]);bn=np.cross(be[:,0],be[:,1]);keep=np.ones(len(b),bool)
    def test(axis):
        nonlocal keep
        axis=np.broadcast_to(axis,(len(b),3));norm=np.linalg.norm(axis,axis=1);valid=norm>1e-12
        axis=np.divide(axis,norm[:,None],out=np.zeros_like(axis),where=valid[:,None])
        pa=axis@a.T;pb=np.einsum('nij,nj->ni',b,axis)
        keep &= ~(valid & ((pa.max(axis=1)<pb.min(axis=1)-tolerance)|(pb.max(axis=1)<pa.min(axis=1)-tolerance)))
    test(an);test(bn)
    for edge in ae:
        test(np.cross(edge,an))
        for j in range(3):test(np.cross(edge,be[:,j]))
    for j in range(3):test(np.cross(be[:,j],bn))
    return np.flatnonzero(keep)


def check_generated_triangles(vertices,faces,obstacles,tolerance=1e-7):
    """Actual generated support surface versus protected triangle contacts.

    Conservative contact report: coplanar terrain footing contact is reported,
    never silently exempted. This checks boundary surfaces; caller must also
    exclude solid containment via volume checks for closed support structures.
    """
    vertices=_array(vertices,(3,));faces=np.asarray(faces,int)
    if faces.ndim!=2 or faces.shape[1]!=3 or np.any(faces<0) or np.any(faces>=len(vertices)):
        raise ValueError('Invalid generated face indices')
    generated=vertices[faces];glo=generated.min(axis=1);ghi=generated.max(axis=1)
    hits=[];unknown=[]
    for o in obstacles:
        box=np.asarray(o['bounds'],float)
        gs=np.flatnonzero(np.all(ghi>=box[0]-tolerance,axis=1)&np.all(glo<=box[1]+tolerance,axis=1))
        if not len(gs):continue
        if o.get('triangles') is None:
            unknown.append({'id':o['id'],'reason':o.get('unknown','Exact geometry absent')});continue
        tri=np.asarray(o['triangles']);lo=tri.min(axis=1);hi=tri.max(axis=1);pairs=[]
        for index in gs:
            idx=np.flatnonzero(np.all(hi>=glo[index]-tolerance,axis=1)&np.all(lo<=ghi[index]+tolerance,axis=1))
            if len(idx):
                exact=triangle_triangle_contacts(generated[index],tri[idx],tolerance)
                pairs.extend([[int(index),int(idx[k])] for k in exact])
        if pairs:hits.append({'id':o['id'],'kind':o.get('kind'),'triangle_pairs':pairs})
    return {'schema':'nsjt-generated-surface-clearance-1','status':'Blocked' if hits else ('Unknown' if unknown else 'No boundary intersections'),
        'generated_triangles':len(generated),'intersections':hits,'unresolved':unknown,
        'limitation':'Boundary surface intersections only. Closed-volume containment requires separate swept-solid or point-in-solid verification.'}


def clip_triangle_footprint(triangle, footprint, tolerance=1e-9):
    """Clip a 3D triangle against a convex ordered XY polygon, retaining Z.

    Interpolated vertices on every footprint edge are tested. A center sample
    cannot establish a foundation on a sloping triangle or over a small peak.
    """
    poly=list(_array(triangle,(3,3)));foot=np.asarray(footprint,float)
    if foot.shape!=(4,2) or not np.isfinite(foot).all():raise ValueError('Finite rectangular footprint required')
    area=np.sum(foot[:,0]*np.roll(foot[:,1],-1)-foot[:,1]*np.roll(foot[:,0],-1))
    if abs(area)<1e-10:raise ValueError('Degenerate footprint')
    sign=1 if area>0 else -1
    for a,b in zip(foot,np.roll(foot,-1,axis=0)):
        d=b-a
        def signed(p):return sign*(d[0]*(p[1]-a[1])-d[1]*(p[0]-a[0]))
        result=[]
        for p,q in zip(poly,poly[1:]+poly[:1]):
            dp,dq=signed(p),signed(q);ip,iq=dp>=-tolerance,dq>=-tolerance
            if ip:result.append(p)
            if ip!=iq and abs(dp-dq)>1e-15:result.append(p+(q-p)*dp/(dp-dq))
        poly=result
        if not poly:break
    return np.asarray(poly).reshape(-1,3)


def pier_volumes(frames,profile,piers):
    """Closed rectangular pier volumes matching backend make_viaduct exactly."""
    width=float(profile.get('pier_width_m',4.0));result=[]
    for row in piers:
        f=frames[row['frame_index']];t=np.asarray(f['tangent'],float).copy();t[2]=0;t/=np.linalg.norm(t)
        right=np.cross(t,[0,0,1]);p=np.asarray(row['center_m'],float)
        transverse=max(width,np.linalg.norm(np.asarray(f['right'])-f['left'])*.7)
        top=np.array([p-t*width/2-right*transverse/2,p-t*width/2+right*transverse/2,
                      p+t*width/2+right*transverse/2,p+t*width/2-right*transverse/2])
        bottom=top.copy();bottom[:,2]=row['base_z_m'];v=np.concatenate((bottom,top))
        result.append({'frame_index':row['frame_index'],'vertices':v,'bounds':[v.min(axis=0),v.max(axis=0)]})
    return result


def foundation_overrides(frames,profile,piers,obstacles,clearance=.02):
    """Highest exact source triangle over each entire pier footprint + clearance.

    Generated datum remains the floor where no source surface is present.
    This is conservative source protection, not geotechnical support evidence.
    """
    if not np.isfinite(clearance) or clearance<=0:raise ValueError('Positive finite foundation clearance required')
    volumes=pier_volumes(frames,profile,piers);rows=[]
    for pier,volume in zip(piers,volumes):
        foot=volume['vertices'][:4,:2];lo=foot.min(axis=0);hi=foot.max(axis=0)
        maxima=[]
        for o in obstacles:
            box=np.asarray(o['bounds'])
            if np.any(box[1,:2]<lo) or np.any(box[0,:2]>hi):continue
            if o.get('triangles') is None:raise ValueError('Foundation source geometry unknown: '+o['id'])
            triangles=np.asarray(o['triangles']);tl=triangles[:,:,:2].min(axis=1);th=triangles[:,:,:2].max(axis=1)
            for index in np.flatnonzero(np.all(th>=lo,axis=1)&np.all(tl<=hi,axis=1)):
                clipped=clip_triangle_footprint(triangles[index],foot)
                # A wholly overhead surface cannot be a pier foundation. It
                # remains in subsequent boundary/volume clearance, unfiltered.
                if len(clipped) and clipped[:,2].min()<=pier['center_m'][2]:
                    maxima.append((float(clipped[:,2].max()),o['id'],int(index)))
        datum=float(profile.get('corridor_base_z_m',0.))
        if not maxima or max(m[0] for m in maxima)+clearance<=datum:continue
        z=max(m[0] for m in maxima)
        if z+clearance>=pier['center_m'][2]:raise ValueError('Source obstruction reaches pier crosshead')
        rows.append({'frame_index':pier['frame_index'],'base_z_m':z+clearance,'provenance':{
            'status':'Generated foundation elevation above highest retained source triangle clipped to entire rectangular footprint',
            'footprint_xy_m':foot.tolist(),'source_max_z_m':z,'clearance_m':clearance,
            'limiting_triangles':[{'id':identity,'triangle_index':i} for height,identity,i in maxima if abs(height-z)<1e-9],
            'geotechnical_support':'Unknown; 0.02 m gap deliberately protects source geometry'}})
    return rows


def check_closed_volumes(volumes,obstacles,tolerance=1e-7):
    """Closed solids detect wholly contained source triangles as well as edges."""
    hits=[];unknown=[]
    for volume in volumes:
        v=np.asarray(volume['vertices']);box=np.asarray(volume['bounds'])
        for o in obstacles:
            if not bounds_overlap(box,o['bounds'],tolerance):continue
            if o.get('triangles') is None:unknown.append({'id':o['id'],'frame_index':volume['frame_index']});continue
            tri=np.asarray(o['triangles']);lo=tri.min(axis=1);hi=tri.max(axis=1)
            idx=np.flatnonzero(np.all(hi>=box[0]-tolerance,axis=1)&np.all(lo<=box[1]+tolerance,axis=1));inside=set()
            for tet in TETRAS:
                inside.update(int(idx[k]) for k in triangle_tetra_interior(tri[idx],v[list(tet)],tolerance))
            if inside:hits.append({'id':o['id'],'frame_index':volume['frame_index'],'triangle_indices':sorted(inside)})
    return {'status':'Blocked' if hits else ('Unknown' if unknown else 'Verified closed-volume clearance'),
            'closed_volumes':len(volumes),'intersections':hits,'unresolved':unknown}


def girder_volumes(vertices,frames,profile):
    """Cells from actual backend vertices; additionally catch girder containment."""
    points=np.array([f['position'] for f in frames]);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]
    setback=float(profile.get('support_end_setback_m',10.));count=int(np.count_nonzero((s>=setback)&(s<=s[-1]-setback)))
    v=np.asarray(vertices);volumes=[]
    if len(v)<8*count:raise ValueError('Support vertex layout inconsistent with two closed girders')
    for side in range(2):
        offset=side*count*4;top=v[offset:offset+count*2].reshape(count,2,3)
        bottom=v[offset+count*2:offset+count*4].reshape(count,2,3)
        for i in range(count-1):
            cell=np.array([bottom[i,0],bottom[i,1],bottom[i+1,1],bottom[i+1,0],
                           top[i,0],top[i,1],top[i+1,1],top[i+1,0]])
            volumes.append({'frame_index':side*count+i,'vertices':cell,'bounds':[cell.min(axis=0),cell.max(axis=0)]})
    return volumes


BOUNDED_JUNCTION_SOURCES={
    'akina:levels/gameproject_akina_day_dry/main/missiongroup/exported/items.level.json:792':('start',.02),
    'akagi:levels/gameproject_akagi/main/missiongroup/exported/items.level.json:856':('end',.0002),
    'akagi:levels/gameproject_akagi/main/missiongroup/exported/items.level.json:1144':('end',.02),
}
EXACT_SHARED_EDGE_SOURCES={
    # Hidden original roadside collision terminates at the two actual road
    # edge endpoints. It may touch the deck boundary, never enter its interior.
    'akina:levels/gameproject_akina_day_dry/main/missiongroup/exported/items.level.json:871':'start',
}


def qualify_retained_junctions(report,details,frames):
    """Separate bounded known source contacts from raw SAT findings.

    No source record is ignored globally. Any extra source, segment, height,
    station or missing measured detail fails. This is a declared first-native
    test policy, never proof of smooth wheel contact.
    """
    failures=[];accepted=[]
    lookup={(d['id'],d['segment']):d for d in details}
    for h in report['refined_intersections']:
        d=lookup.get((h['id'],h['segment']));policy=BOUNDED_JUNCTION_SOURCES.get(h['id'])
        valid=bool(d and policy and d['end']==policy[0] and h['segment']==(0 if policy[0]=='start' else len(frames)-2))
        if valid:
            valid=(max(abs(x) for x in d['outward_station_m'])<=.005 and
                   max(abs(x) for x in d['height_above_section_m'])<=policy[1] and
                   d['max_distance_from_section_polyline_m']<=policy[1]+.005)
        (accepted if valid else failures).append({'id':h['id'],'segment':h['segment'],'measurement':d})
    if report['unresolved']:failures.extend(report['unresolved'])
    return {'status':'Blocked' if failures else 'Verified static envelope with bounded retained-source junction contacts',
            'raw_status':report['status'],'accepted_bounded_contacts':accepted,'failures':failures,
            'anticipated_junction_contacts':accepted,'unqualified_intersections':failures,
            'policy':{'outward_station_absolute_m':.005,'marking_or_scenery_height_absolute_m':.02,
                      'ground_edge_height_absolute_m':.0002,'named_sources':BOUNDED_JUNCTION_SOURCES},
            'native_tire_contact':'Unknown; targeted low-speed seam inspection required'}


def triangle_contact_points(a,b,tolerance=1e-7):
    """Exact geometric contact polygon/line after clipping to a triangle prism."""
    a=np.asarray(a,float);b=np.asarray(b,float);normal=np.cross(b[1]-b[0],b[2]-b[0])
    norm=np.linalg.norm(normal)
    if norm<1e-12:return np.empty((0,3))
    normal/=norm;poly=list(a)
    for p,q,r in ((b[0],b[1],b[2]),(b[1],b[2],b[0]),(b[2],b[0],b[1])):
        inward=np.cross(normal,q-p)
        if (r-p)@inward<0:inward=-inward
        inward/=np.linalg.norm(inward);result=[]
        for x,y in zip(poly,poly[1:]+poly[:1]):
            dx,dy=(x-p)@inward,(y-p)@inward;ix,iy=dx>=-tolerance,dy>=-tolerance
            if ix:result.append(x)
            if ix!=iy and abs(dx-dy)>1e-15:result.append(x+(y-x)*dx/(dx-dy))
        poly=result
        if not poly:return np.empty((0,3))
    points=[]
    for x,y in zip(poly,poly[1:]+poly[:1]):
        dx,dy=(x-b[0])@normal,(y-b[0])@normal
        if abs(dx)<=tolerance:points.append(x)
        if dx*dy<0:points.append(x+(y-x)*dx/(dx-dy))
    return np.unique(np.asarray(points).reshape(-1,3),axis=0)


def qualify_deck_surface(vertices,faces,obstacles,raw,frames,source_ends):
    by_id={o['id']:o for o in obstacles};generated=np.asarray(vertices)[faces];accepted=[];failed=[]
    for hit in raw['intersections']:
        points=[]
        for gi,si in hit['triangle_pairs']:
            points.extend(triangle_contact_points(generated[gi],by_id[hit['id']]['triangles'][si]).tolist())
        if not points:failed.append(dict(hit,reason='SAT contact could not be independently localized'));continue
        points=np.unique(np.asarray(points),axis=0);possible=[]
        for end,at in [('start',0),('end',-1)]:
            f=frames[at];edge=np.asarray(f.get('cross_section',[f['left'],f['right']]),float)
            distances=[min(np.linalg.norm(p-(a+np.clip((p-a)@(b-a)/((b-a)@(b-a)),0,1)*(b-a))) for a,b in zip(edge,edge[1:])) for p in points]
            if (hit['id']==source_ends[end] or EXACT_SHARED_EDGE_SOURCES.get(hit['id'])==end) and max(distances)<=1e-6:
                possible.append({'end':end,'qualification':'Exact named source road/roadside boundary contact','maximum_distance_m':float(max(distances))});continue
            policy=BOUNDED_JUNCTION_SOURCES.get(hit['id'])
            if not policy or policy[0]!=end:continue
            origin=np.asarray(f['position']);direction=np.asarray(f['tangent'])*(1 if end=='start' else -1);direction[2]=0;direction/=np.linalg.norm(direction)
            lateral=edge[0]-edge[-1];lateral[2]=0;lateral/=np.linalg.norm(lateral);offset=points-origin
            lat=(edge-origin)@lateral;order=np.argsort(lat);height=points[:,2]-np.interp(offset@lateral,lat[order],edge[order,2])
            station=offset@direction
            if max(abs(station))<=.005 and max(abs(height))<=policy[1] and max(distances)<=policy[1]+.005:
                possible.append({'end':end,'qualification':'Named bounded retained-source junction contact',
                                 'outward_station_m':[float(min(station)),float(max(station))],
                                 'height_above_section_m':[float(min(height)),float(max(height))],
                                 'maximum_distance_m':float(max(distances))})
        row={'id':hit['id'],'triangle_pair_count':len(hit['triangle_pairs']),'contact_points_m':points.tolist(),'qualifications':possible}
        (accepted if possible else failed).append(row)
    failed.extend(raw['unresolved'])
    return {'status':'Blocked' if failed else 'Verified generated deck surface with bounded retained-source junction contacts',
            'raw_status':raw['status'],'anticipated_junction_contacts':accepted,'unqualified_intersections':failed,
            'native_tire_contact':'Unknown'}


def aggregate_support_evidence(directory,deck_name='deck_surface_qualified_v2.json'):
    """Gate from pinned measured reports, without editing their raw findings."""
    import hashlib
    directory=Path(directory);output=directory/'build_support_clearance.json'
    if output.exists():raise ValueError('Aggregate evidence already frozen')
    names=['support_boundary.json','pier_solid.json','girder_solid.json',deck_name]
    reports={name:json.loads((directory/name).read_text()) for name in names}
    binding=json.loads((directory/'binding.json').read_text())
    same=all(all(r.get(k)==binding[k] for k in ('candidate_fingerprint','profile_fingerprint','geometry_fingerprint')) for r in reports.values())
    boundary,pier,girder,deck=(reports[n] for n in names)
    checks={'support_boundary_clear':boundary['status']=='No boundary intersections' and not boundary['intersections'] and not boundary['unresolved'],
            'closed_pier_volumes_clear':pier['status']=='Verified closed-volume clearance' and not pier['intersections'] and not pier['unresolved'],
            'closed_girder_volumes_clear':girder['status']=='Verified closed-volume clearance' and not girder['intersections'] and not girder['unresolved'],
            'actual_deck_surface_qualified':deck['status']=='Verified generated deck surface with bounded retained-source junction contacts' and not deck['unqualified_intersections'],
            'fingerprints_match':same}
    report=dict(binding,status='Verified static generated geometry clearance' if all(checks.values()) else 'Blocked',checks=checks,
                anticipated_junction_contacts=deck['anticipated_junction_contacts'],
                source_reports={name:{'sha256':hashlib.sha256((directory/name).read_bytes()).hexdigest()} for name in names},
                native_contact='Unknown; no BeamNG launch or tire-contact test performed',
                limits=['Source triangle geometry is conservative across authored LODs',
                        'Bounded original junction contacts are retained and require low-speed native assessment',
                        'Prototype viaduct dimensions and datum are generated design data, not structural certification'])
    output.write_text(json.dumps(report,indent=2)+'\n');return report


def run_complete(path,directory):
    """Freeze route-bound full envelope, real deck and closed-support evidence."""
    from p30_backend import generate_connection
    from p30_contracts import fingerprint
    directory=Path(directory)
    if directory.exists():raise ValueError('Fresh complete clearance directory required')
    directory.mkdir(parents=True)
    route=json.loads(Path(path).read_text());profile=json.loads((ROOT/'configs/p30_technical_profile.json').read_text())
    frames=route['frames'];depth=profile['deck_depth_m'];height=profile['vehicle_clearance_m'];margin=profile['lateral_clearance_m']
    initial=generate_connection(frames,profile,route['id']);g=initial['geometry']
    support=g['earth_vertices_world'][g['earth_triangles']]
    cells=swept_cells([[f['left'],f['right']] for f in frames],depth,height,margin)
    boxes=[c['bounds'] for c in cells]
    boxes.extend([np.array([q.min(axis=(0,1)),q.max(axis=(0,1))]) for q in np.array_split(support,max(1,len(support)//128))])
    obstacles,coverage=source_obstacles(boxes)
    profile['pier_foundations']=foundation_overrides(frames,profile,initial['report']['piers'],obstacles)
    built=generate_connection(frames,profile,route['id']);g=built['geometry']
    station=np.asarray([f['distance_m'] for f in frames]);taper=profile['transition_length_m']
    margins=margin*np.minimum(1,np.minimum(station,station[-1]-station)/taper)
    joints=[]
    for end,stage in [('start',route['from_port'].split('.')[2]),('end',route['to_port'].split('.')[2])]:
        for o in obstacles:
            if o['id'].startswith(stage+':') and o['kind']=='source_collision' and 'road' in o.get('metadata',{}).get('source_shape',''):
                joints.append({'end':end,'obstacle_id':o['id']})
    envelope=check_frames(frames,obstacles,depth,height,margins,junctions=joints)
    details=junction_contact_details(frames,obstacles,envelope,depth,height,margins)
    qualified=qualify_retained_junctions(envelope,details,frames)
    support_boundary=check_generated_triangles(g['earth_vertices_world'],g['earth_triangles'],obstacles)
    pier_solid=check_closed_volumes(pier_volumes(frames,profile,built['report']['piers']),obstacles)
    girder_solid=check_closed_volumes(girder_volumes(g['earth_vertices_world'],frames,profile),obstacles)
    deck=check_generated_triangles(g['deck_vertices_world'],g['deck_triangles'],obstacles)
    ports=json.loads((ROOT/'reports/p30_ports01/catalog.json').read_text())['ports'];source_ends={}
    for end,pid in [('start',route['from_port']),('end',route['to_port'])]:
        p=next(p for p in ports if p['id']==pid);s=p['source_consumer']
        source_ends[end]=pid.split('.')[2]+':'+s['scene_member']+':'+str(s['scene_line'])
    deck_qualified=qualify_deck_surface(g['deck_vertices_world'],g['deck_triangles'],obstacles,deck,frames,source_ends)
    binding={'candidate_id':route['id'],'candidate_fingerprint':fingerprint(route),'input_profile_fingerprint':fingerprint(json.loads((ROOT/'configs/p30_technical_profile.json').read_text())),
             'qualified_profile_fingerprint':fingerprint(profile),'profile_fingerprint':fingerprint(profile),
             'geometry_fingerprint':fingerprint(built['report']['files'])}
    payloads={'qualified_profile':profile,'envelope_raw':envelope,'junction_details':details,'envelope_qualified':qualified,
              'support_boundary':support_boundary,'pier_solid':pier_solid,'girder_solid':girder_solid,'deck_surface_raw':deck,'deck_surface_qualified':deck_qualified,
              'coverage':dict(coverage,source_obstacle_count=len(obstacles)),
              'binding':binding,'support_geometry_report':built['report']}
    for name,value in payloads.items():
        if isinstance(value,dict) and name not in ('qualified_profile','binding'):value.update(binding)
        (directory/(name+'.json')).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
    aggregate_support_evidence(directory,'deck_surface_qualified.json')
    print(json.dumps({'binding':binding,'envelope':qualified['status'],'support':support_boundary['status'],'piers':pier_solid['status'],
                      'deck_raw':deck['status'],'foundation_overrides':len(profile['pier_foundations']),'coverage':coverage}))
    return payloads


def _local_triangles(data):
    parsed=parse_dae(data)
    if parsed['errors'] or parsed['unsupported']:
        raise ValueError(json.dumps({'errors':parsed['errors'],'unsupported':parsed['unsupported']}))
    triangles=[]
    for ins in parsed['instances']:
        for p in parsed['geometries'][ins['geometry_id']]['primitives']:
            if len(p['triangles']):triangles.append(apply_transform(p['triangles'],ins['matrix']))
    return np.concatenate(triangles) if triangles else np.empty((0,3,3))


def source_obstacles(query_boxes,transforms=None,include_forest=True,include_scenery=True):
    """Load only source resources nominated by swept query boxes.

    Reuses frozen P1 resource inventory. Transforms currently accept translations
    only; other stage transforms are explicitly rejected rather than approximated.
    Returns (obstacles, coverage). No source extraction, rewriting or native calls.
    """
    boxes=np.asarray(query_boxes,float).reshape(-1,2,3)
    if not len(boxes) or not np.isfinite(boxes).all():raise ValueError('Invalid query bounds')
    envelope=np.array([boxes[:,0].min(axis=0),boxes[:,1].max(axis=0)])
    transforms=transforms or {'akina':[0,0,0],'akagi':[4760.9279,0,0]}
    catalog=json.loads((ROOT/'reports/p1/pilot_geometry_catalog.json').read_text())
    candidates=json.loads((ROOT/'reports/p25r_circles/final01/evidence.local.json').read_text())['candidates']
    excluded={(c['stage'],c['source_reference']) for c in candidates if c['family']=='distant_view'}
    # Accept the eight pins only; source metadata with other family spellings is
    # intentionally not used to silently omit protected scenery.
    if len(excluded)!=8:
        excluded={(c['stage'],c['source_reference']) for c in candidates if c['generated_name'] in __import__('p25r_background_policy').PINS}
    result=[];coverage={'source_records':0,'forest_placements':0,'relevant_records':0,'relevant_forest':0,
        'approved_background_exclusions':len(excluded),'unknown_geometry':[],'terrain_policy':'Declared source flat terrain grid; native contact remains unverified'}
    def relevant(b):
        b=np.asarray(b,float)
        return bounds_overlap(envelope,b) and bool(np.any(np.all(boxes[:,1]>=b[0],axis=1)&np.all(boxes[:,0]<=b[1],axis=1)))
    for pilot,source_id in [('akina','gameproject_akina_day_dry'),('akagi','gameproject_akagi')]:
        shift=np.asarray(transforms[pilot],float)
        if shift.shape!=(3,) or not np.isfinite(shift).all():raise ValueError('Translation-only stage transform expected')
        stage=next(s for s in catalog['stages'] if s['stage_id']==source_id)
        assets={a['member'].lower():a for a in stage['assets']};cache={}
        with zipfile.ZipFile(ROOT.parent/'Initial D The Arcade Map Ports'/(source_id+'.zip')) as z:
            members={m.lower():m for m in z.namelist()};records=load_scene_records(z)
            def shape_obstacle(identity,kind,shape,matrix,bounds,metadata=None):
                key=shape.lstrip('/').lower()
                if key not in cache:
                    try:cache[key]=_local_triangles(z.read(members[key]))
                    except (ValueError,KeyError) as e:cache[key]=str(e)
                item={'id':identity,'kind':kind,'bounds':np.asarray(bounds).tolist(),'metadata':metadata or {}}
                if isinstance(cache[key],str):item['unknown']=cache[key];coverage['unknown_geometry'].append(identity)
                else:item['triangles']=apply_transform(cache[key],matrix)
                result.append(item)
            for row in records:
                coverage['source_records']+=1
                ref=row['_member']+':'+str(row['_line']);identity=pilot+':'+ref
                if row['class']=='TSStatic':
                    if (pilot,ref) in excluded or row.get('hidden') is True:continue
                    collision=row.get('collisionType','<omitted>')
                    if collision=='None' and not include_scenery:continue
                    key=row['shapeName'].lstrip('/').lower();asset=assets.get(key)
                    if asset is None:
                        coverage['unknown_geometry'].append(identity+': missing P1 asset');continue
                    local=asset['local_instantiated_bounds'];corners=np.array(list(itertools.product(*zip(local['min_xyz'],local['max_xyz']))))
                    mat=scene_transform(row);mat[:3,3]+=shift;points=apply_transform(corners,mat);bounds=[points.min(axis=0),points.max(axis=0)]
                    if relevant(bounds):
                        coverage['relevant_records']+=1
                        shape_obstacle(identity,'source_collision' if collision!='None' else 'source_scenery',key,mat,bounds,
                            {'collisionType':collision,'source_shape':key,'position_was_omitted':'position' not in row})
                elif row['class']=='TerrainBlock':
                    # Source retained analysis proves constant stored heights and
                    # maxHeight zero. Preserve unknown native vertical semantics.
                    ta=next(t for t in stage['terrain_array_assessment'] if t['scene_member']==row['_member'] and t['scene_line']==row['_line'])
                    size=ta['size'];extent=(size-1)*row['squareSize'];mat=scene_transform(row);mat[:3,3]+=shift
                    corners=apply_transform(np.array([[0,0,0],[extent,0,0],[extent,extent,0],[0,extent,0]]),mat)
                    bounds=[corners.min(axis=0),corners.max(axis=0)]
                    if relevant(bounds):result.append({'id':identity,'kind':'source_terrain','bounds':np.asarray(bounds).tolist(),
                        'triangles':corners[[[0,1,2],[0,2,3]]], 'metadata':{'height_interpretation':'Declared maxHeight=0; native vertical/contact semantics remain outside static test'}})
            if include_forest:
                definitions=json.loads(z.read(members[('levels/'+source_id+'/art/forest/manageditemdata.json').lower()]))
                for member in sorted(m for m in z.namelist() if m.endswith('.forest4.json')):
                    for line,raw in enumerate(z.read(member).splitlines(),1):
                        r=json.loads(raw);coverage['forest_placements']+=1
                        shape=definitions[r['type']]['shapeFile'];asset=assets[shape.lstrip('/').lower()];b=asset['local_instantiated_bounds']
                        mat=np.eye(4);mat[:3,:3]=np.array(r['rotationMatrix']).reshape(3,3)*r['scale'];mat[:3,3]=np.array(r['pos'])+shift
                        corners=apply_transform(np.array(list(itertools.product(*zip(b['min_xyz'],b['max_xyz'])))),mat)
                        bounds=[corners.min(axis=0),corners.max(axis=0)]
                        if relevant(bounds):
                            coverage['relevant_forest']+=1
                            shape_obstacle(pilot+':'+member+':'+str(line),'source_forest',shape,mat,bounds,
                                {'type':r['type'],'ctxid':r.get('ctxid'),'scope':'Conservative geometry across authored details, not native forest collision-selection assertion'})
    return result,coverage


def run_candidate(path,output):
    """Reproducible read-only candidate check; evidence only, no runtime build."""
    output=Path(output)
    if output.exists():raise ValueError('Fresh clearance evidence file required')
    route=json.loads(Path(path).read_text());frames=route['frames']
    profile=json.loads((ROOT/'configs/p30_technical_profile.json').read_text())
    depth=profile['deck_depth_m'];height=profile['vehicle_clearance_m'];margin=profile['lateral_clearance_m']
    cells=swept_cells([[f['left'],f['right']] for f in frames],depth,height,margin)
    obstacles,coverage=source_obstacles([c['bounds'] for c in cells])
    ports=json.loads((ROOT/'reports/p30_ports01/catalog.json').read_text())['ports']
    # All original road and marking source objects touching the exact boundary
    # can be nominated after checking source qualifications; no blanket extent.
    joints=[]
    for end,pid in [('start',route['from_port']),('end',route['to_port'])]:
        port=next(p for p in ports if p['id']==pid)
        stage=pid.split('.')[2]
        for o in obstacles:
            if o['id'].startswith(stage+':') and o['kind']=='source_collision' and 'road' in o.get('metadata',{}).get('source_shape',''):
                joints.append({'end':end,'obstacle_id':o['id']})
    station=np.array([f['distance_m'] for f in frames]);taper=float(profile['transition_length_m'])
    margins=margin*np.minimum(1,np.minimum(station,station[-1]-station)/taper)
    report=check_frames(frames,obstacles,depth=depth,vehicle_height=height,margin=margins,junctions=joints)
    report['lateral_margin_policy']={'design':'Linear ramp from zero at exact source edge to declared margin at transition_length_m; symmetric at destination',
        'transition_length_m':taper,'interior_margin_m':margin,'source_geometry_exempted':False}
    report['junction_contact_details']=junction_contact_details(frames,obstacles,report,depth,height,margins)
    report.update(candidate_id=route['id'],coverage=coverage,source_obstacle_count=len(obstacles),
        obstacle_metadata=[{k:v for k,v in o.items() if k!='triangles'} for o in obstacles])
    output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'candidate':route['id'],'status':report['status'],'hits':len(report['refined_intersections']),
        'unknown':len(report['unresolved']),'coverage':coverage}))
    return report


def run_supports(path,output):
    from p30_backend import generate_connection
    output=Path(output)
    if output.exists():raise ValueError('Fresh support evidence file required')
    route=json.loads(Path(path).read_text());profile=json.loads((ROOT/'configs/p30_technical_profile.json').read_text())
    built=generate_connection(route['frames'],profile,route['id']);g=built['geometry']
    v=g['earth_vertices_world'];faces=g['earth_triangles'];t=v[faces]
    # Adjacent face batches preserve every triangle inside the broad-phase box.
    boxes=[]
    for start in range(0,len(t),128):
        chunk=t[start:start+128];boxes.append([chunk.min(axis=(0,1)),chunk.max(axis=(0,1))])
    obstacles,coverage=source_obstacles(boxes)
    report=check_generated_triangles(v,faces,obstacles)
    report.update(candidate_id=route['id'],coverage=coverage,
        obstacle_metadata=[{k:value for k,value in o.items() if k!='triangles'} for o in obstacles])
    output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'candidate':route['id'],'support_status':report['status'],
        'hits':[(h['id'],len(h['triangle_pairs'])) for h in report['intersections']],'coverage':coverage}))
    return report


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate',required=True);parser.add_argument('--output',required=True)
    modes=parser.add_mutually_exclusive_group();modes.add_argument('--supports',action='store_true');modes.add_argument('--complete',action='store_true')
    args=parser.parse_args();(run_complete if args.complete else run_supports if args.supports else run_candidate)(args.candidate,args.output)
