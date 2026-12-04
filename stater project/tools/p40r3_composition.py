"""Finite-parent/area regression of actual composed multi-sheet geometry.

Multiple incident sheets are reported, never accepted by a heightfield manifold
test. This review proves serialization/coverage preservation only; physical
ownership, construction and source clearance remain independent mandatory gates.
"""
import numpy as np
import shapely


def append_coverage(prior, coverage_vertices, coverage_triangles, tolerance=1e-8):
    """Append external coverage, subdividing ONLY actual old boundary facets.

    The previous generic union re-welded unrelated tiny interior sheets. Here
    all existing vertices survive exactly, and no existing face is discarded.
    Only a new coverage vertex can be projected onto an old finite 3D edge.
    """
    from scipy.spatial import cKDTree
    from p40r2_composition import partition_patch
    if not np.isfinite(tolerance) or tolerance<=0:
        raise ValueError('Finite positive seam tolerance required')
    v=np.asarray(prior['vertices'],float);t=np.asarray(prior['triangles'],int)
    cv,ct,cp,cells=partition_patch(coverage_vertices,coverage_triangles)
    if not np.isfinite(v).all() or not np.isfinite(cv).all():
        raise ValueError('Finite composed vertices required')
    old_polys=shapely.polygons(v[t,:2]);new_polys=shapely.polygons(cv[ct,:2])
    overlap_pairs=shapely.STRtree(old_polys).query(new_polys,predicate='intersects')
    overlap_area=float(shapely.area(shapely.intersection(new_polys[overlap_pairs[0]],old_polys[overlap_pairs[1]])).sum())
    if overlap_area>1e-8:
        raise ValueError('External coverage overlaps an existing generated surface')
    edge=np.sort(np.r_[t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]],axis=1)
    unique,count=np.unique(edge,axis=0,return_counts=True);free=unique[count==1]
    tree=shapely.STRtree(shapely.linestrings(v[free,:2]))
    nearest=cKDTree(v);points=list(v.copy());mapping=[];cuts={};maximum_snap=0.
    for p in cv:
        distance,index=nearest.query(p)
        if distance<=tolerance:
            mapping.append(int(index));maximum_snap=max(maximum_snap,float(distance));continue
        choices=[]
        for i in tree.query(shapely.Point(p[:2]),predicate='dwithin',distance=tolerance):
            a,b=v[free[i]];d=b-a;u=float(np.clip((p-a)@d/(d@d),0,1));foot=a+u*d
            gap=float(np.linalg.norm(p-foot))
            if gap<=tolerance:choices.append((gap,int(i),u,foot))
        if choices:
            gap,i,u,foot=min(choices,key=lambda x:(x[0],x[1]));maximum_snap=max(maximum_snap,gap)
            j=len(points);points.append(foot);cuts.setdefault(tuple(free[i]),[]).append((u,j));mapping.append(j)
        else:
            mapping.append(len(points));points.append(p.copy())
    faces=[];parents=[]
    for parent,f in enumerate(t):
        ring=[];changed=False
        for a,b in zip(f,np.roll(f,-1)):
            ring.append(int(a));key=tuple(sorted((int(a),int(b))))
            entries=cuts.get(key,[])
            if entries:
                changed=True
                ring.extend(j for u,j in sorted(entries,reverse=int(a)>int(b)))
        if not changed:faces.append(f.tolist());parents.append(parent);continue
        # A centroid fan is finite-parent geometry; no global triangulation or
        # sliver rejection can drop an unrelated old source-sheet junction.
        center=len(points);points.append(v[f].mean(0))
        for a,b in zip(ring,ring[1:]+ring[:1]):
            if a==b:continue
            faces.append([a,b,center]);parents.append(parent)
    parents=np.asarray(parents,int);mapping=np.asarray(mapping,int)
    owners=np.asarray(prior['owners'])[parents];roles=np.asarray(prior['roles'])[parents]
    source_parent=np.asarray(prior['parent_triangle'])[parents]
    cell_list=sorted(set(map(tuple,cells.tolist())))
    owner_map={cell:int(owners.max())+1+i for i,cell in enumerate(cell_list)}
    result={'vertices':np.asarray(points),'triangles':np.r_[np.asarray(faces,int),mapping[ct]],
            'owners':np.r_[owners,[owner_map[tuple(c)] for c in cells]],
            'roles':np.r_[roles,np.full(len(ct),3,dtype=roles.dtype)],
            'parent_triangle':np.r_[source_parent,cp], 'input_triangle':np.r_[parents,cp]}
    order=np.argsort(result['owners'],kind='stable')
    for key in ('triangles','owners','roles','parent_triangle','input_triangle'):result[key]=result[key][order]
    return result,{'maximum_new_coverage_vertex_projection_m':maximum_snap,
                   'projected_existing_to_coverage_overlap_m2':overlap_area,
                   'old_vertices_changed':0,'old_parent_faces_discarded':0,
                   'subdivided_boundary_edges':len(cuts),'cell_owners':owner_map}


def finite_distance(points, parents):
    p = np.asarray(points, float); q = np.asarray(parents, float)
    normal = np.cross(q[:,1]-q[:,0], q[:,2]-q[:,0])
    length = np.linalg.norm(normal,axis=1)
    if np.any(length<=1e-12):
        raise ValueError('Degenerate finite parent')
    normal /= length[:,None]
    signed = np.einsum('ij,ij->i',p-q[:,0],normal)
    foot = p-signed[:,None]*normal; inside=np.ones(len(p),bool)
    edge_distance=np.full(len(p),np.inf)
    for k in range(3):
        a=q[:,k];d=q[:,(k+1)%3]-a;norm=np.linalg.norm(d,axis=1)
        side=np.einsum('ij,ij->i',np.cross(d,foot-a),normal)
        inside &= side >= -1e-10*norm
        u=np.clip(np.einsum('ij,ij->i',p-a,d)/(norm*norm),0,1)
        edge_distance=np.minimum(edge_distance,np.linalg.norm(p-a-u[:,None]*d,axis=1))
    return np.where(inside,abs(signed),edge_distance)


def review(result, prior_vertices, prior_triangles, coverage_vertices,
           coverage_triangles, tolerance=1e-6):
    if not np.isfinite(tolerance) or tolerance<=0:
        raise ValueError('Finite positive serialization tolerance required')
    v=np.asarray(result['vertices'],float); t=np.asarray(result['triangles'],int)
    roles=np.asarray(result['roles']); ids=np.asarray(result['input_triangle'],int)
    if len(roles)!=len(t) or len(ids)!=len(t) or not np.isfinite(v).all():
        raise ValueError('Valid per-face lineage and finite vertices required')
    inherited=roles!=3
    if np.any(t<0) or np.any(t>=len(v)) or np.any(ids<0):
        raise ValueError('Missing actual vertex or parent reference')
    if np.any(ids[inherited]>=len(prior_triangles)) or np.any(ids[~inherited]>=len(coverage_triangles)):
        raise ValueError('Missing finite parent facet')
    references=np.empty((len(t),3,3))
    references[inherited]=np.asarray(prior_vertices)[np.asarray(prior_triangles)[ids[inherited]]]
    references[~inherited]=np.asarray(coverage_vertices)[np.asarray(coverage_triangles)[ids[~inherited]]]
    actual=v[t];d=np.stack([finite_distance(actual[:,k],references)for k in range(3)],axis=1)
    norm=np.cross(actual[:,1]-actual[:,0],actual[:,2]-actual[:,0])
    parent_norm=np.cross(references[:,1]-references[:,0],references[:,2]-references[:,0])
    reversed_faces=np.einsum('ij,ij->i',norm,parent_norm)<=0
    area=np.linalg.norm(norm,axis=1)*.5
    original=np.asarray(prior_vertices)[np.asarray(prior_triangles)]
    original_area=np.linalg.norm(np.cross(original[:,1]-original[:,0],original[:,2]-original[:,0]),axis=1)*.5
    summed=np.bincount(ids[inherited],weights=area[inherited],minlength=len(original))
    missing_parent=np.flatnonzero(summed==0)
    area_error=abs(summed-original_area)
    # Area arithmetic is assessed against parent perimeter × serialization
    # tolerance, with actual errors preserved; this cannot waive a missing face.
    perimeter=sum(np.linalg.norm(original[:,(k+1)%3]-original[:,k],axis=1)for k in range(3))
    failed_area=area_error>perimeter*tolerance
    edge=np.sort(np.r_[t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]],axis=1)
    _,incidence=np.unique(edge,axis=0,return_counts=True)
    passed=d.max(initial=0)<=tolerance and not reversed_faces.any() and not missing_parent.size and not failed_area.any()
    return {'schema':'nsjt-p40r3-multisheet-composition-regression/1',
            'facets':len(t),'inherited_facets':int(inherited.sum()),'coverage_facets':int((~inherited).sum()),
            'maximum_all_vertex_distance_to_finite_parent_m':float(d.max(initial=0)),
            'maximum_parent_area_difference_m2':float(area_error.max(initial=0)),
            'missing_inherited_parents':missing_parent.tolist(),'parent_area_failures':int(failed_area.sum()),
            'reversed_faces':int(reversed_faces.sum()),'multi_incident_edges':int((incidence>2).sum()),
            'component_regression_gate':'Passed'if passed else'Blocked',
            'physical_and_semantic_ownership':'Not established by parent preservation or indexed incidence',
            'native_ready':False}


def run(geometry, ownership, coverage, output):
    from pathlib import Path
    import time
    from p40_context import load,save,sha
    start=time.perf_counter();geometry=Path(geometry);ownership=Path(ownership)
    coverage=Path(coverage);output=Path(output)
    if output.exists():raise ValueError('Fresh composition output required')
    old=np.load(geometry);patch=np.load(coverage/'geometry.npz');prior=load(ownership)
    cm=load(coverage/'manifest.json')
    # The retained coverage manifest predates output-hash fields. Its actual
    # payload is pinned by the independent P4.0R2 freeze, never assumed intact.
    if cm.get('sampled_error_gate')!='Passed' or sha(coverage/'geometry.npz')!='c64348ce120eb7bc64b242ff1b1698f65dd4a5714acf5dda433571376b502e40':
        raise ValueError('Coverage geometry differs from frozen manifest')
    result,info=append_coverage(old,patch['vertices'],patch['triangles'])
    result_review=review(result,old['vertices'],old['triangles'],patch['vertices'],patch['triangles'])
    chunks=[]
    for c in prior['chunks']:
        ids=np.flatnonzero(result['owners']==c['owner'])
        chunks.append(dict(c,triangle_range=[int(ids[0]),int(ids[-1]+1)]if len(ids)else[0,0]))
    for cell,owner in info.pop('cell_owners').items():
        ids=np.flatnonzero(result['owners']==owner)
        chunks.append({'id':f'p40r3_coverage_{cell[0]}_{cell[1]}','owner':owner,
            'triangle_range':[int(ids[0]),int(ids[-1]+1)],'collisionType':'None',
            'provenance':'Retained bounded distant coverage; not a road support surface'})
    output.mkdir(parents=True);np.savez_compressed(output/'geometry.npz',**result)
    result_review.update(info);save(output/'review.json',result_review)
    domain=shapely.geometry.shape(load(ownership.with_name('domain.geojson'))).union(shapely.geometry.shape(load(coverage/'domain.geojson')))
    save(output/'domain.geojson',shapely.geometry.mapping(domain))
    m={'schema':'nsjt-p40r3-composition/1','chunks':chunks,
       'input_hashes':{str(x):sha(x)for x in(geometry,ownership,coverage/'geometry.npz',coverage/'manifest.json',Path(__file__))},
       'output_hashes':{'geometry.npz':sha(output/'geometry.npz'),'domain.geojson':sha(output/'domain.geojson')},
       'review_sha256':sha(output/'review.json'),'native_ready':False,'elapsed_seconds':time.perf_counter()-start}
    save(output/'manifest.json',m);return result_review


if __name__=='__main__':
    import argparse,json
    p=argparse.ArgumentParser();p.add_argument('--geometry',required=True);p.add_argument('--ownership',required=True)
    p.add_argument('--coverage',required=True);p.add_argument('--output',required=True);a=p.parse_args()
    print(json.dumps(run(a.geometry,a.ownership,a.coverage,a.output)))
