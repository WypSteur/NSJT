"""Finite generated-only X-junction trim; original walls remain immutable.

No incidence-count exemption: remove only a geometrically below-collar finite
protrusion whose other two edges already belong to the exterior boundary.
"""
from pathlib import Path
import argparse
import numpy as np


def repair(data, edge=(80105, 80110), maximum_area_m2=2e-9,
           maximum_depth_m=6e-5, tolerance_m=1e-8):
    for value in (maximum_area_m2, maximum_depth_m, tolerance_m):
        if not np.isfinite(value) or value <= 0:
            raise ValueError('Finite positive geometric limits required')
    v=np.asarray(data['vertices']); t=np.asarray(data['triangles']); roles=np.asarray(data['roles'])
    if not np.isfinite(v).all() or t.ndim!=2 or t.shape[1]!=3 or np.any(t<0) or np.any(t>=len(v)):
        raise ValueError('Finite indexed triangles required')
    edge=np.asarray(sorted(edge),int)
    if len(edge)!=2 or edge[0]==edge[1]: raise ValueError('Distinct finite edge required')
    incident=np.flatnonzero(np.any(t==edge[0],axis=1)&np.any(t==edge[1],axis=1))
    collar=incident[roles[incident]==1]; regional=incident[roles[incident]==0]
    if len(incident)!=4 or len(collar)!=2 or len(regional)!=2:
        raise ValueError('Expected actual two continuous sheets at X edge')
    p,q=v[edge]; length=np.linalg.norm(q-p)
    if length<=tolerance_m:raise ValueError('Finite noncollapsed edge required')
    axis=(q-p)/length
    third={int(i):int(next(x for x in t[i] if x not in edge)) for i in incident}
    normal=np.cross(v[t[collar[0],1]]-v[t[collar[0],0]],v[t[collar[0],2]]-v[t[collar[0],0]])
    if np.linalg.norm(normal)<=0:raise ValueError('Nondegenerate collar required')
    normal=normal/np.linalg.norm(normal)
    if abs(normal[2])<.1:raise ValueError('Upward-oriented surface ownership required')
    if normal[2]<0:normal=-normal
    perpendicular=[]
    for i in collar:
        d=v[third[int(i)]]-p
        if abs(d@normal)>tolerance_m:raise ValueError('Collar halves must be actually coplanar')
        d=d-axis*(d@axis);perpendicular.append(d/np.linalg.norm(d))
    cosine=float(perpendicular[0]@perpendicular[1])
    if cosine>-1+1e-8:raise ValueError('Collar halves must continue on opposite finite sides')
    signed=np.array([(v[third[int(i)]]-p)@normal for i in regional])
    if not (np.sum(signed < -tolerance_m)==1 and np.sum(signed>tolerance_m)==1):
        raise ValueError('Regional sheet must cross collar; same-side is not this repair')
    remove=int(regional[np.argmin(signed)]); tr=v[t[remove]]
    area=float(np.linalg.norm(np.cross(tr[1]-tr[0],tr[2]-tr[0]))*.5)
    if area>maximum_area_m2 or -signed.min()>maximum_depth_m:
        raise ValueError('Finite correction exceeds declared local budget')
    counts={}
    for a,b in zip(t[remove],np.roll(t[remove],-1)):
        key=tuple(sorted((int(a),int(b))))
        counts[key]=int(np.sum(np.any(t==a,axis=1)&np.any(t==b,axis=1)))
    exterior=[k for k in counts if k!=tuple(edge)]
    if len(exterior)!=2 or any(counts[k]!=1 for k in exterior):
        raise ValueError('Trim may not create an interior hole or remove adjacent support')
    keep=np.arange(len(t))!=remove
    result={k:(np.asarray(value)[keep].copy() if k!='vertices' and len(value)==len(t) else np.asarray(value).copy()) for k,value in data.items()}
    retained=np.flatnonzero(keep)
    unchanged=all(np.array_equal(result[k],np.asarray(data[k])[keep]) for k in data if k!='vertices' and len(data[k])==len(t))
    if not unchanged or not np.array_equal(v,result['vertices']):raise AssertionError('Unexpected retained payload change')
    return result,{'schema':'nsjt-p40r4-finite-junction-trim/1','removed_input_face':remove,
        'removed_triangle_vertex_ids':t[remove].tolist(),'removed_finite_area_m2':area,
        'maximum_below_collar_plane_m':float(-signed.min()),'edge_length_m':float(length),
        'retained_collar_faces':collar.tolist(),'retained_regional_face':int(regional[np.argmax(signed)]),
        'new_T_edge':edge.tolist(),'collar_opposite_side_cosine':cosine,
        'old_exterior_two_edge_chain':[list(k) for k in exterior],
        'new_exterior_edges':[],
        'boundary_disposition':'The exterior protrusion is clipped to the already complete collar. No enclosed hole or new free edge is created.',
        'unchanged_retained_face_payloads':unchanged,'vertices_changed':0,
        'output_to_input_triangle':retained.tolist(),
        'gate':'Passed finite local construction only','full_source_clearance':'Requires complete composition requery','native_ready':False}


def segment_triangle_interval(segment, triangle, tolerance_m=1e-7):
    """Finite coplanar segment coverage, retaining a genuine metric plane test.

    Noncoplanar point intersections have zero interval and cannot close a rim.
    """
    p=np.asarray(segment,float); tr=np.asarray(triangle,float)
    if p.shape!=(2,3) or tr.shape!=(3,3) or not np.isfinite(p).all() or not np.isfinite(tr).all():
        raise ValueError('Finite segment and triangle required')
    if not np.isfinite(tolerance_m) or tolerance_m<=0:raise ValueError('Finite positive tolerance required')
    n=np.cross(tr[1]-tr[0],tr[2]-tr[0]); norm=np.linalg.norm(n)
    if norm<=1e-15 or np.linalg.norm(p[1]-p[0])<=1e-15:return None
    n/=norm
    if np.max(abs((p-tr[0])@n))>tolerance_m:return None
    lo,hi=0.,1.
    for a,b in zip(tr,np.roll(tr,-1,axis=0)):
        e=b-a; L=np.linalg.norm(e)
        s=np.cross(e,p-a)@n/L
        delta=s[1]-s[0]
        if abs(delta)<1e-15:
            if s[0]<-tolerance_m:return None
        elif delta>0:lo=max(lo,(-tolerance_m-s[0])/delta)
        else:hi=min(hi,(-tolerance_m-s[0])/delta)
    if hi<=lo:return None
    return [float(max(lo,0)),float(min(hi,1))]


def interval_union(intervals):
    result=[]
    for a,b in sorted(intervals):
        if b<=a:continue
        if result and a<=result[-1][1]+1e-12:result[-1][1]=max(b,result[-1][1])
        else:result.append([a,b])
    return result


def repair_wall_fold(data, source_triangles, tolerance_m=1e-7):
    """Follow actual upper/wall/lower source folds at sample1822.

    Keep every existing vertex fixed. Insert the source-authored vertical edge
    endpoints and fan only the two incident generated boundary faces. This is
    a finite end-interface, not a new cliff replacing the original wall.
    """
    if not np.isfinite(tolerance_m) or tolerance_m<=0:raise ValueError('Finite positive seam tolerance required')
    v=np.asarray(data['vertices']);t=np.asarray(data['triangles']);s=np.asarray(source_triangles)
    if (v.ndim!=2 or v.shape[1]!=3 or t.ndim!=2 or t.shape[1]!=3 or s.ndim!=3 or s.shape[1:]!=(3,3)
            or not np.isfinite(v).all() or not np.isfinite(s).all() or np.any(t<0) or np.any(t>=len(v))):
        raise ValueError('Finite actual indexed generated and source geometry required')
    if len(v)<=68727 or len(s)<=44742:raise ValueError('Actual source-qualified fold fixture required')
    C,D=s[44439,1].copy(),s[44439,0].copy()
    if np.linalg.norm(C[:2]-D[:2])>tolerance_m or C[2]<=D[2]:raise ValueError('Actual vertical source crease required')
    # Upper source face and lower floor must meet the SAME finite wall edge.
    authority=[s[43757],s[44439],s[44440],s[44741],s[44742]]
    mid=v[68570]
    if np.linalg.norm(mid[:2]-C[:2])>tolerance_m or not D[2]<mid[2]<C[2]:
        raise ValueError('Retained generated middle point does not lie on actual finite source crease')
    points=np.r_[v,C[None],D[None]]; ci,di=len(v),len(v)+1
    sequences=[([68569,ci,68570],43757),([68570,di,68727],44742)]
    replacement={}; seams=[]
    for seq,source_support in sequences:
        a,b=seq[0],seq[-1]
        found=np.flatnonzero(np.any(t==a,axis=1)&np.any(t==b,axis=1))
        if len(found)!=1:raise ValueError('Source fold must repair one existing free boundary face')
        i=int(found[0]);f=t[i]; third=int(next(x for x in f if x not in(a,b)))
        # Preserve the old directed boundary/winding through the entire fan.
        directed=any(int(x)==a and int(y)==b for x,y in zip(f,np.roll(f,-1)))
        ordered=seq if directed else seq[::-1]
        replacement[i]=[[third,x,y]for x,y in zip(ordered,ordered[1:])]
        for x,y in zip(seq,seq[1:]):
            segment=points[[x,y]];hits=[]
            for j,tr in zip([43757,44439,44440,44741,44742],authority):
                interval=segment_triangle_interval(segment,tr,tolerance_m)
                if interval:hits.append({'source_facet':j,'interval':interval})
            covered=interval_union([r['interval']for r in hits])
            if not covered or covered[0][0]>1e-8 or covered[-1][1]<1-1e-8 or len(covered)!=1:
                raise ValueError('New finite interface is not completely covered by original source facets')
            seams.append({'generated_edge':[x,y],'source_intervals':hits,'coverage':covered})
    parent=[];faces=[];interface=[]
    for i,f in enumerate(t):
        for face in replacement.get(i,[f.tolist()]):
            faces.append(face);parent.append(i);interface.append(i in replacement)
    parent=np.asarray(parent,int);faces=np.asarray(faces,int)
    triangles=points[faces[np.asarray(interface)]]
    if np.any(np.linalg.norm(np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0]),axis=1)<=1e-12):
        raise ValueError('Fold repair has a degenerate interface face')
    result={k:(np.asarray(value)[parent].copy() if k!='vertices'and len(value)==len(t) else np.asarray(value).copy())for k,value in data.items()}
    result['vertices']=points;result['triangles']=faces
    return result,{'schema':'nsjt-p40r4-source-fold-interface/1','old_incident_faces':sorted(replacement),
        'new_face_indices':np.flatnonzero(interface).tolist(),'source_crease_vertices':[C.tolist(),D.tolist()],
        'original_vertices_changed':0,'added_vertices':2,'seams':seams,
        'output_to_input_triangle':parent.tolist(),
        'geometry_role':'Finite source-owned endcap/interface; vertical facets require actual source-wall role and clearance, not ordinary terrain slope exemption.',
        'independent_source_and_generated_contact_requery':'Required before complete acceptance','native_ready':False}


def run(geometry, output):
    from p40_context import save,sha
    geometry=Path(geometry);output=Path(output)
    if output.exists():raise ValueError('Fresh junction output required')
    data=dict(np.load(geometry));result,report=repair(data)
    lineage=np.asarray(report.pop('output_to_input_triangle'))
    output.mkdir(parents=True)
    np.savez_compressed(output/'geometry.npz',**result)
    np.save(output/'input_triangle_lineage.npy',lineage)
    report.update(input_geometry=str(geometry),input_sha256=sha(geometry),output_sha256=sha(output/'geometry.npz'),lineage_sha256=sha(output/'input_triangle_lineage.npy'))
    save(output/'review.json',report)
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--geometry',required=True);p.add_argument('--output',required=True)
    a=p.parse_args();print(run(a.geometry,a.output))
