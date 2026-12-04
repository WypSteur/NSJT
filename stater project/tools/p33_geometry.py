"""Exact source cross sections and complete new corridor deck, not a game exporter."""
import copy,hashlib,json,zipfile
from pathlib import Path
import numpy as np
from p32_placement import point,direction
from p30_contracts import place_port
from p30_planner import frames_for,smooth
from p30_backend import prepare_sections,make_deck,dae_mesh,json_bytes
from p30_ports import geometry_triangles
from p1_geometry import parse_dae


def world_port(port,placement):
    a=np.deg2rad(placement['yaw_degrees']);c,s=np.cos(a),np.sin(a)
    anchor=np.r_[placement.get('source_anchor_xy_m',[0,0]),0]
    r=np.array([[c,-s,0],[s,c,0],[0,0,1]])
    transform={'scale':1,'yaw_degrees':placement['yaw_degrees'],'translation_m':(np.asarray(placement['translation_xyz_m'])-r@anchor).tolist()}
    out=place_port(port,transform);out.update(out['world'])
    for row in out.get('incoming_surface_samples',[]):
        if row.get('position_m') is not None:row['position_m']=point(row['position_m'],placement)
    return out


def source_lattice(frames):
    """Use only measured endpoint fractions; never add an almost coincident .5.

    All source vertices survive exactly. Interior generated-only sections are
    linearly resampled; no measured fraction is rounded or epsilon-merged.
    This also supports an incremental repair of frozen generated road frames.
    """
    out=copy.deepcopy(frames)
    common=np.unique(np.concatenate([out[0]['cross_section_fractions'],out[-1]['cross_section_fractions']]))
    for f in out:
        old=np.asarray(f.get('cross_section_fractions',[0,1.]),float)
        section=np.asarray(f.get('cross_section',[f['left'],f['right']]),float)
        new=np.column_stack([np.interp(common,old,section[:,axis]) for axis in range(3)])
        f.update(cross_section_fractions=common.tolist(),cross_section=new.tolist())
    return out


def frames(curve_xy,xy_t,xy_s,curve_z,start,end,profile):
    total=float(xy_s[-1]);station=np.r_[np.arange(0,total,profile['sample_spacing_m']),total]
    t=np.interp(station,xy_s,xy_t);xy=curve_xy(t);d=curve_xy(t,1);d/=np.linalg.norm(d,axis=1)[:,None]
    xyz=np.column_stack((xy,curve_z(station)));tangents=np.column_stack((d,curve_z(station,1)));tangents/=np.linalg.norm(tangents,axis=1)[:,None]
    # Exact source port endpoints, never approximate graph anchor coordinates.
    xyz[0]=start['position_m'];xyz[-1]=end['position_m']
    out=frames_for(start,end,xyz,tangents,station,profile)
    # Legacy seam helper parameterizes a source-normal correction with unit3D
    # travel but multiplies by horizontal station. Convert that correction to
    # dz/dhorizontal-metre in this NEW backend, leaving the frozen helper intact.
    for index,port in [(0,start),(-1,end)]:
        boundary=np.asarray(out[index]['cross_section']);et=np.asarray(out[index]['tangent']);h=np.linalg.norm(et[:2])
        observed=port.get('incoming_cross_sections',[])
        ns=observed[0].get('surface_normals_unit',[]) if observed else []
        edge=np.asarray(port['edge_polyline_m']);correction=[]
        for pt in boundary:
            k=int(np.argmin(np.linalg.norm(edge-pt,axis=1)));n=ns[k] if k<len(ns) else None
            old=0. if n is None else -(n[0]*et[0]+n[1]*et[1])/n[2]-et[2]
            correction.append(old*(1/h-1))
        transition=min(profile['cross_section_transition_m'],total/4)
        for f in out:
            distance=f['distance_m'] if index==0 else total-f['distance_m']
            if distance>transition:continue
            sec=np.asarray(f['cross_section']);sec[:,2]+=np.asarray(correction)*distance*(1-smooth(distance/transition))*(1 if index==0 else -1)
            f['cross_section']=sec.tolist()
    out=source_lattice(out)
    for f in out:
        u=np.asarray(f['cross_section_fractions'],float)
        sec=np.asarray(f['cross_section'],float)
        # Crown introduced only in generated surface; C2 fade has zero endpoint derivative.
        strength=smooth(min(1,f['distance_m']/80))*smooth(min(1,(total-f['distance_m'])/80))
        sec[:,2]+=np.minimum(u,1-u)*f['width']*profile['generated_crown_fraction']*strength
        f.update(cross_section=sec.tolist(),cross_section_fractions=u.tolist())
    return out


def source_face_normals(port):
    ref=port['source_consumer'];archive=Path(r'D:\Initial D The Arcade Map Ports')/(port['source_stage_id']+'.zip')
    with zipfile.ZipFile(archive) as z:
        b=z.read(ref['shape_member'])
        if hashlib.sha256(b).hexdigest()!=ref['shape_sha256']:raise ValueError('Original source port shape changed')
        row=json.loads(z.read(ref['scene_member']).decode('utf-8-sig').splitlines()[ref['scene_line']-1])
    tri,_=geometry_triangles(parse_dae(b),row,set(ref['material_slots']))
    from p30_contracts import rigid_transform
    tri=rigid_transform(tri,port['transform']);edge=np.asarray(port['edge_polyline_m']);normals=[]
    for a,b in zip(edge,edge[1:]):
        match=tri[(np.linalg.norm(tri-a,axis=2).min(axis=1)<1e-7)&(np.linalg.norm(tri-b,axis=2).min(axis=1)<1e-7)]
        if len(match)!=1:raise ValueError('Ambiguous source boundary incidence')
        n=np.cross(match[0,1]-match[0,0],match[0,2]-match[0,0]);n/=np.linalg.norm(n)
        normals.append(n if n[2]>0 else -n)
    return np.asarray(normals)


def verify_surface(frames,start,end,profile,vertical):
    sec,points,normals,tangents,fractions=prepare_sections(frames)
    along=np.diff(sec,axis=0);ds=np.linalg.norm(along[:,:,:2],axis=2);across=np.diff(sec,axis=1)
    grade=along[:,:,2]/ds;crossfall=across[:,:,2]/np.linalg.norm(across[:,:,:2],axis=2)
    faces=[];violations=[]
    if abs(crossfall).max()>profile['max_crossfall']:violations.append('transverse_crossfall')
    # Match context grade limits on ALL physical surface strips.
    station=np.array([f['distance_m'] for f in frames]);total=station[-1]
    banks=np.array([f['bank_radians'] for f in frames])
    bank_rate=float(np.max(abs(np.diff(banks)/np.diff(station))))
    if bank_rate>profile['max_bank_rate_radians_per_m']:violations.append('bank_rate')
    for name,limits in vertical['contexts'].items():
        lo,hi=limits['interval_m'];mask=(station[:-1]<=hi)&(station[1:]>=lo)
        observed=float(abs(grade[mask]).max())
        if observed>limits['limits']['max_abs_grade']+1e-9:violations.append('strip_grade_'+name)
    for endindex,port in [(0,start),(-1,end)]:
        edge=np.asarray(port['edge_polyline_m']);section=sec[endindex]
        gaps=np.min(np.linalg.norm(edge[:,None,:]-section[None,:,:],axis=2),axis=1)
        ns=source_face_normals(port);angles=[]
        for a,b,n in zip(edge[:-1],edge[1:],ns):
            ab=b-a
            for j in range(len(section)-1):
                pair=section[j:j+2];u=(pair-a)@ab/(ab@ab)
                if np.max(np.linalg.norm(pair-(a+u[:,None]*ab),axis=1))>1e-8 or min(u)<-1e-8 or max(u)>1+1e-8:continue
                tri=np.array([section[j],section[j+1],sec[1,j]]) if endindex==0 else np.array([sec[-2,j+1],section[j+1],section[j]])
                normal=np.cross(tri[1]-tri[0],tri[2]-tri[0]);normal/=np.linalg.norm(normal)
                if normal[2]<0:normal=-normal
                angles.append(float(np.degrees(np.arccos(np.clip(normal@n,-1,1)))))
        if gaps.max()>1e-8 or not angles or max(angles)>profile['max_seam_normal_discontinuity_degrees']:violations.append('source_seam')
        faces.append({'port_id':port['id'],'original_vertices':len(edge),'max_source_vertex_gap_m':float(gaps.max()),
                      'incident_generated_faces_checked':len(angles),'max_incident_normal_discontinuity_degrees':max(angles) if angles else None,
                      'native_tire_contact':'Unknown','original_second_derivative':'Unknown; only source face/grade continuity inspected'})
    # Every actual top triangle must face upward (no inverted offset ribbon).
    a=sec[:-1,:-1];b=sec[1:,:-1];c=sec[:-1,1:];d=sec[1:,1:]
    up1=np.cross(b-a,c-a)[:,:,2];up2=np.cross(d-c,b-c)[:,:,2]
    # make_deck uses its own consistently upward winding; a sign change is the failure.
    if np.any(up1*up1.flat[0]<=0) or np.any(up2*up2.flat[0]<=0):violations.append('folded_surface')
    return {'schema':'nsjt-p33-surface-1','passed':not violations,'violations':violations,'joints':faces,
        'max_all_strip_abs_grade':float(abs(grade).max()),'max_all_strip_crossfall':float(abs(crossfall).max()),
        'max_bank_rate_radians_per_m':bank_rate,
        'rows':len(sec),'lateral_breakpoints':fractions.tolist(),'source_geometry_modified':False,'native_contact':'Unknown'},sec


def deck_files(frames,name,profile):
    sec,p,n,t,u=prepare_sections(frames);v,tri,top=make_deck(sec,n,profile['deck_depth_m']);origin=p[0]
    material='NSJT_P33_RURAL_ASPHALT_V1';member='levels/not_so_japan_toge/art/generated/p33/'+name+'/road.dae'
    return {member:dae_mesh(v-origin,tri,material,name+'_road')},v,tri,{
        'shapeName':'/'+member,'class':'TSStatic','name':'p33_'+name+'_road','position':origin.tolist(),
        'scale':[1,1,1],'isRenderEnabled':True,'collisionType':'Visible Mesh Final','decalType':'None'},top
