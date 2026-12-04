"""Full generated surface and exact source seam checks, without game claims."""
import numpy as np
import hashlib
import json
from functools import lru_cache
from pathlib import Path
import zipfile
from p30_backend import prepare_sections
from p30_contracts import rigid_transform

@lru_cache(maxsize=16)
def original_segment_normals(serialized):
    """Unique incident source face for each true transverse boundary segment."""
    port=json.loads(serialized);ref=port.get('source_consumer')
    if not isinstance(ref,dict):return None
    from p30_ports import geometry_triangles
    from p1_geometry import parse_dae
    root=Path(__file__).resolve().parents[1]
    archive=root.parent/'Initial D The Arcade Map Ports'/(port['source_stage_id']+'.zip')
    with zipfile.ZipFile(archive) as z:
        data=z.read(ref['shape_member'])
        if hashlib.sha256(data).hexdigest()!=ref['shape_sha256']:raise ValueError('Source port shape changed')
        row=json.loads(z.read(ref['scene_member']).decode('utf-8-sig').splitlines()[ref['scene_line']-1])
    if row.get('collisionType')!='Visible Mesh Final':raise ValueError('Source port collision consumer changed')
    triangles,_=geometry_triangles(parse_dae(data),row,set(ref['material_slots']))
    triangles=rigid_transform(triangles,port['transform'])
    chain=np.array(port['edge_polyline_m']);result=[]
    for a,b in zip(chain[:-1],chain[1:]):
        selected=triangles[(np.linalg.norm(triangles-a,axis=2).min(axis=1)<1e-7)&(np.linalg.norm(triangles-b,axis=2).min(axis=1)<1e-7)]
        if len(selected)!=1:raise ValueError('Ambiguous or non-boundary source edge')
        t=selected[0];n=np.cross(t[1]-t[0],t[2]-t[0]);n/=np.linalg.norm(n)
        if n[2]<0:n=-n
        result.append(n)
    return np.array(result)

def surface_gate(frames,start,end,profile):
    sections,points,normals,tangents,fractions=prepare_sections(frames)
    along=np.diff(sections,axis=0);across=np.diff(sections,axis=1)
    ah=np.linalg.norm(along[:,:,:2],axis=2);ch=np.linalg.norm(across[:,:,:2],axis=2)
    if min(ah.min(),ch.min())<=1e-9:raise ValueError('Degenerate surface strip')
    grades=along[:,:,2]/ah;crossfall=across[:,:,2]/ch
    violations=[]
    metrics={'max_strip_abs_grade':float(np.max(np.abs(grades))),
             'max_transverse_abs_crossfall':float(np.max(np.abs(crossfall))),
             'cross_section_count':len(sections),'lateral_breakpoints':len(fractions)}
    if len(grades)>1:
        spacing=(ah[1:]+ah[:-1])/2;midgrade=(grades[1:]+grades[:-1])/2
        vertical=np.abs(np.diff(grades,axis=0))/spacing/(1+midgrade**2)**1.5
        metrics['max_sampled_strip_vertical_curvature_per_m']=float(vertical.max())
        if vertical.max()>1/profile['min_vertical_radius_m']+1e-9:
            violations.append({'constraint':'sampled_strip_vertical_curvature','observed':float(vertical.max()),'limit':1/profile['min_vertical_radius_m']})
    for name,limit in [('max_strip_abs_grade',profile['max_grade']),('max_transverse_abs_crossfall',profile['max_crossfall'])]:
        if metrics[name]>limit+1e-9:violations.append({'constraint':name,'observed':metrics[name],'limit':limit})
    joints=[]
    for index,port in [(0,start),(-1,end)]:
        edge=np.array(port['edge_polyline_m']);sec=sections[index]
        errors=np.min(np.linalg.norm(edge[:,None,:]-sec[None,:,:],axis=2),axis=1)
        maximum=float(errors.max())
        # Float32 sensitivity estimate only, not measured native collision error.
        local=sec-points[0];reconstructed=local.astype(np.float32).astype(float)+points[0].astype(np.float32).astype(float)
        observed=port.get('incoming_cross_sections',[])
        source_normals=observed[0].get('surface_normals_unit',[]) if observed else []
        angles=[];unknown=0
        for k,pt in enumerate(edge):
            j=int(np.argmin(np.linalg.norm(sec-pt,axis=1)))
            n=source_normals[k] if k<len(source_normals) else None
            if n is None:unknown+=1;continue
            travel=sections[1,j]-sec[j] if index==0 else sec[j]-sections[-2,j]
            # Face normals on either side of a source crown can differ; compare
            # the local generated transverse segment incident at this vertex.
            js=[q for q in (j-1,j) if 0<=q<len(sec)-1]
            local=[]
            for q in js:
                transverse=sec[q+1]-sec[q];normal=np.cross(transverse,travel)
                normal/=np.linalg.norm(normal)
                if normal[2]<0:normal=-normal
                local.append(float(np.degrees(np.arccos(np.clip(np.dot(normal,n),-1,1)))))
            angles.append(min(local))
        max_angle=max(angles) if angles else None
        # Gate every incident top triangle against the unique original face
        # owning its boundary segment. A minimum/nearest normal can hide a kink.
        source_faces=original_segment_normals(json.dumps(port,sort_keys=True))
        full_angles=[]
        if source_faces is not None:
            for a,b,source_normal in zip(edge[:-1],edge[1:],source_faces):
                ab=b-a
                for q in range(len(sec)-1):
                    pair=sec[q:q+2];u=((pair-a)@ab)/(ab@ab)
                    residual=np.linalg.norm(pair-(a+u[:,None]*ab),axis=1)
                    if np.max(residual)>1e-8 or np.min(u)<-1e-9 or np.max(u)>1+1e-9:continue
                    triangle=np.array([sec[q],sec[q+1],sections[1,q]]) if index==0 else np.array([sections[-2,q+1],sec[q+1],sec[q]])
                    n=np.cross(triangle[1]-triangle[0],triangle[2]-triangle[0]);n/=np.linalg.norm(n)
                    if n[2]<0:n=-n
                    full_angles.append(float(np.degrees(np.arccos(np.clip(n@source_normal,-1,1)))))
        max_full=max(full_angles) if full_angles else None
        joints.append({'port_id':port['id'],'source_vertices':len(edge),
            'max_source_vertex_gap_m':maximum,'source_breakpoints_preserved':bool(maximum<1e-9),
            'max_incident_source_normal_discontinuity_degrees':max_angle,
            'max_all_incident_top_face_normal_discontinuity_degrees':max_full,
            'incident_top_faces_checked':len(full_angles),
            'normal_samples_unknown':unknown,'normal_comparison':'Nearest incident generated transverse face versus retained source-triangle normal; no native claim',
            'float32_local_plus_origin_roundoff_bound_observed_m':float(np.linalg.norm(reconstructed-sec,axis=1).max()),
            'native_contact':'Unknown','source_geometry_modified':False})
        if maximum>profile['seam_tolerance_m']:violations.append({'constraint':'source_seam_gap','port':port['id'],'observed':maximum})
        limit=profile.get('max_seam_normal_discontinuity_degrees',3.0)
        if max_full is None or max_full>limit:violations.append({'constraint':'seam_normal_discontinuity','port':port['id'],'observed':max_full,'limit':limit})
    return {'schema':'nsjt-connector-surface-verification-1','metrics':metrics,'joints':joints,
            'violations':violations,'status':'Rejected' if violations else 'Verified static sampled surface',
            'native_contact':'Unknown'},sections
