"""Conform bounded coverage additions into one existing generated terrain mesh.

New coverage owns role3; inherited regional/collar/transition roles and their
source-qualified parent facets remain unchanged. No source assets are written.
"""
from pathlib import Path
import argparse,json,time
import numpy as np
import shapely
from shapely.geometry import box,Point,shape,mapping
from p40_context import load,save,sha,DATA
from p40_terrain import boundary_edges
from p40r2_ownership import compile_mesh,_barycentric

def partition_patch(vertices,triangles,cell_size=512.):
    """Split actual piecewise-linear facets at deterministic logical cells."""
    v=np.asarray(vertices);t=np.asarray(triangles);points=[];faces=[];parents=[];cells=[];lookup={}
    for parent,face in enumerate(t):
        tri=v[face];poly=shapely.Polygon(tri[:,:2]);low=np.floor(tri[:,:2].min(0)/cell_size).astype(int);high=np.floor(tri[:,:2].max(0)/cell_size).astype(int)
        for ix in range(low[0],high[0]+1):
            for iy in range(low[1],high[1]+1):
                g=poly.intersection(box(ix*cell_size,iy*cell_size,(ix+1)*cell_size,(iy+1)*cell_size))
                parts=list(g.geoms)if hasattr(g,'geoms')else[g]
                for part in parts:
                    if part.geom_type!='Polygon'or part.area<=1e-12:continue
                    for piece in shapely.constrained_delaunay_triangles(part).geoms:
                        xy=np.asarray(piece.exterior.coords)[:3,:2];z=_barycentric(xy,tri);ids=[]
                        xyz=np.c_[xy,z]
                        if np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0])[2]<0:xyz=xyz[::-1]
                        for p in xyz:
                            key=tuple(p)
                            if key not in lookup:lookup[key]=len(points);points.append(p)
                            ids.append(lookup[key])
                        faces.append(ids);parents.append(parent);cells.append((ix,iy))
    return np.asarray(points),np.asarray(faces,int),np.asarray(parents,int),np.asarray(cells,int)

def compose(vertices,triangles,owners,roles,parents,patch_vertices,patch_triangles,config=None):
    v=np.asarray(vertices);t=np.asarray(triangles,int);owners=np.asarray(owners,int);roles=np.asarray(roles);parents=np.asarray(parents,int)
    if not(len(t)==len(owners)==len(roles)==len(parents)):raise ValueError('Inherited per-facet arrays inconsistent')
    pv,pt,pp,pc=partition_patch(patch_vertices,patch_triangles)
    answer=compile_mesh(v,t,pv,pt,owners,config)
    inherited=answer['roles']!=1;input_triangle=answer['parent_triangle'].copy()
    previous=answer['parent_triangle'][inherited]
    if answer['report']['maximum_regional_edge_height_change_m']>1e-6:raise ValueError('Coverage seam would alter existing generated height; actual serialized boundary authority required')
    answer['roles'][inherited]=roles[previous];answer['parent_triangle'][inherited]=parents[previous]
    answer['roles'][~inherited]=3;answer['parent_triangle'][~inherited]=pp[answer['parent_triangle'][~inherited]]
    new_cells=pc[input_triangle[~inherited]];cell_list=sorted(set(map(tuple,new_cells.tolist())));cell_owner={cell:int(owners.max())+1+i for i,cell in enumerate(cell_list)}
    answer['owners'][~inherited]=[cell_owner[tuple(c)]for c in new_cells]
    # Input facet refers to prior unified geometry for inherited roles, or
    # original coverage facet for role3. It remains meaningful after sorting.
    input_triangle[~inherited]=answer['parent_triangle'][~inherited]
    order=np.argsort(answer['owners'],kind='stable')
    for key in('triangles','owners','roles','parent_triangle'):answer[key]=answer[key][order]
    answer['input_triangle']=input_triangle[order];answer['cell_owners']=cell_owner;answer['partitioned_patch_triangles']=len(pt)
    return answer

def actual_composition_review(result,prior_vertices,prior_triangles,patch_vertices,patch_triangles,expected_domain,tolerance=1e-6):
    v=result['vertices'];t=result['triangles'];roles=result['roles'];input_id=result['input_triangle'];tri=v[t]
    inherited=roles!=3;reference=np.empty_like(tri);reference[inherited]=np.asarray(prior_vertices)[np.asarray(prior_triangles)[input_id[inherited]]];reference[~inherited]=np.asarray(patch_vertices)[np.asarray(patch_triangles)[input_id[~inherited]]]
    q=tri.mean(1);m=np.stack((reference[:,1,:2]-reference[:,0,:2],reference[:,2,:2]-reference[:,0,:2]),axis=2);uv=np.linalg.solve(m,(q[:,:2]-reference[:,0,:2])[...,None])[...,0];height=reference[:,0,2]+np.einsum('ij,ij->i',uv,reference[:,1:,2]-reference[:,0,None,2]);residual=abs(height-q[:,2])
    # Near-vertical/sliver projections amplify harmless subnanometre XY
    # rounding into a vertical residual. Retain that observation, but assess
    # serialization preservation by actual 3D distance to its finite parent.
    normal=np.cross(reference[:,1]-reference[:,0],reference[:,2]-reference[:,0]);normal/=np.linalg.norm(normal,axis=1)[:,None];signed=np.einsum('ij,ij->i',q-reference[:,0],normal);foot=q-signed[:,None]*normal;inside=np.ones(len(t),bool);edge_distance=np.full(len(t),np.inf)
    for k in range(3):
        a=reference[:,k];d=reference[:,(k+1)%3]-a;length=np.linalg.norm(d,axis=1);side=np.einsum('ij,ij->i',np.cross(d,foot-a),normal)
        inside&=side>=-1e-10*length;u=np.clip(np.einsum('ij,ij->i',q-a,d)/np.einsum('ij,ij->i',d,d),0,1);edge_distance=np.minimum(edge_distance,np.linalg.norm(q-(a+u[:,None]*d),axis=1))
    actual_distance=np.where(inside,abs(signed),edge_distance)
    unique,count=np.unique(np.sort(np.r_[t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]],axis=1),axis=0,return_counts=True);free=unique[count==1];mid=v[free].mean(1);distance=shapely.distance(shapely.points(mid[:,:2]),expected_domain.boundary);internal=distance>tolerance
    per_role={str(int(r)):{'facets':int((roles==r).sum()),'maximum_actual_PL_parent_centroid_residual_m':float(residual[roles==r].max(initial=0)),'maximum_actual_distance_to_parent_triangle_m':float(actual_distance[roles==r].max(initial=0))}for r in np.unique(roles)}
    # An interface edge must be a single shared edge, not two geometrically
    # nearby open edges or a disconnected mesh merely sharing projected area.
    edge=np.sort(np.stack((t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]),axis=1).reshape(-1,2),axis=1);face_roles=np.repeat(roles,3);sort=np.lexsort((edge[:,1],edge[:,0]));ordered=edge[sort];_,first,n=np.unique(ordered,axis=0,return_index=True,return_counts=True);seam=0
    for j in np.flatnonzero(n==2):
        rr=face_roles[sort[first[j]:first[j]+2]]
        seam+=int((rr==3).any()and(rr!=3).any())
    return {'schema':'nsjt-p40r2-actual-composition-screen/1','actual_facets':len(t),'role_parent_regression':per_role,'maximum_actual_PL_parent_centroid_residual_m':float(residual.max(initial=0)),
        'nonmanifold_edges':int((count>2).sum()),'actual_free_edges':len(free),'unintended_interior_free_edges':int(internal.sum()),'interior_free_edge_witnesses':[{'edge_indices':e.tolist(),'midpoint_world_xyz':p.tolist(),'distance_to_expected_outer_boundary_m':float(d)}for e,p,d in zip(free[internal][:20],mid[internal][:20],distance[internal][:20])],
        'maximum_actual_distance_to_parent_triangle_m':float(actual_distance.max(initial=0)),'serialization_tolerance_m':tolerance,'serialization_policy':'Actual finite-parent 3D distance; same-XY vertical residual separately retained because ill-conditioned near-vertical projections amplify coordinate arithmetic. This does not waive design interpolation limits.',
        'exact_shared_existing_to_coverage_edges':seam,'role_3_facets':int((roles==3).sum()),'serialized_composition_gate':'Passed bounded composition'if actual_distance.max(initial=0)<=tolerance and not internal.any()and not(count>2).any()and seam else'Blocked',
        'scope_limit':'Actual facet centroid/reference-plane and indexed-topology preservation only; existing transition design/interpolation/source clearance/native appearance remain separate mandatory gates'}

def run(geometry,ownership_manifest,coverage,output,config=None):
    started=time.perf_counter();geometry=Path(geometry);ownership_manifest=Path(ownership_manifest);coverage=Path(coverage);output=Path(output)
    if output.exists():raise ValueError('Fresh composition output required')
    old=np.load(geometry);patch=np.load(coverage/'geometry.npz');prior=load(ownership_manifest);cm=load(coverage/'manifest.json')
    if cm['sampled_error_gate']!='Passed':raise ValueError('Coverage patch interpolation gate not passed')
    result=compose(*(old[k]for k in('vertices','triangles','owners','roles','parent_triangle')),patch['vertices'],patch['triangles'],config)
    old_domain=shape(load(ownership_manifest.with_name('domain.geojson')));new_domain=shape(load(coverage/'domain.geojson'));domain=old_domain.union(new_domain)
    review=actual_composition_review(result,old['vertices'],old['triangles'],patch['vertices'],patch['triangles'],domain)
    chunks=[]
    for chunk in prior['chunks']:
        ids=np.flatnonzero(result['owners']==chunk['owner']);chunks.append(dict(chunk,triangle_range=[int(ids[0]),int(ids[-1]+1)]if len(ids)else[0,0]))
    for cell,owner in result['cell_owners'].items():
        ids=np.flatnonzero(result['owners']==owner);ix,iy=cell;chunks.append({'id':f'p40r2_coverage_{ix}_{iy}','owner':owner,'bounds_xy':[ix*512.,iy*512.,(ix+1)*512.,(iy+1)*512.],'triangle_range':[int(ids[0]),int(ids[-1]+1)],'collisionType':'None','provenance':'Bounded distant landscape coverage, original physical road not altered'})
    output.mkdir(parents=True);np.savez_compressed(output/'geometry.npz',**{k:result[k]for k in('vertices','triangles','owners','roles','parent_triangle','input_triangle')});save(output/'domain.geojson',mapping(domain));save(output/'review.json',review)
    manifest={'schema':'nsjt-p40r2-composed-terrain/1','vertices':len(result['vertices']),'triangles':len(result['triangles']),'chunks':chunks,'role_counts':{str(int(k)):int(sum(result['roles']==k))for k in np.unique(result['roles'])},'prior_geometry':str(geometry),'coverage_geometry':str(coverage/'geometry.npz'),'input_triangle_policy':'Prior unified input facet for roles0/1/2, original coverage input facet for role3','parent_triangle_policy':'Existing role-specific source parent retained for0/1/2, original coverage parent for3','partitioned_patch_triangles':result['partitioned_patch_triangles'],'compile_mesh_summary':result['report'],'composition_gate':review['serialized_composition_gate'],'native_ready':False,'remaining_gate':'Mandatory original source clearance and qualified transition/domain refinement before runtime readiness','input_hashes':{str(p):sha(p)for p in(geometry,ownership_manifest,coverage/'geometry.npz',coverage/'manifest.json',Path(__file__),Path(__file__).with_name('p40r2_ownership.py'))},'output_hashes':{p.name:sha(p)for p in output.iterdir()if p.is_file()}}
    save(output/'manifest.json',manifest);save(output/'metrics.json',{'elapsed_seconds':time.perf_counter()-started});return manifest

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--geometry',required=True,type=Path);p.add_argument('--ownership-manifest',required=True,type=Path);p.add_argument('--coverage',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();r=run(a.geometry,a.ownership_manifest,a.coverage,a.output);print(json.dumps({k:r[k]for k in('vertices','triangles','role_counts','composition_gate')}))
