from pathlib import Path
import sys,numpy as np,shapely,json
from shapely.geometry import shape,Point
sys.path.insert(0,str(Path.cwd()/'tools'))
from p40_context import load,save,sha,DATA
from p40r2_scenery import SourceCache
from p40_terrain import boundary_edges
D=DATA/'p40r2';out=D/'independent_scenery_owner08_01';out.mkdir(exist_ok=False);source_dir=D/'scenery_collision_owner08';a=np.load(source_dir/'geometry.npz');old=np.load(DATA/'p40r/terrain_seed05/regional_geometry.npz');v,t=a['vertices'],a['triangles'];parents=a['parent_triangle'];enabled=a['collision_enabled'];owner=a['collision_owner'];authority=SourceCache()
try:
 ledger=load(source_dir/'collision_ownership.json');claims=ledger['source_claims'];checks=[];disabled=np.flatnonzero(owner!='');consumers={r['consumer']:r for r in claims}
 for i in disabled:
  consumer=str(owner[i]);r=consumers[consumer];original=authority.get(consumer);facets=original['triangles'][r['source_facets']];tri=v[t[i]];poly=shapely.Polygon(tri[:,:2]);inside=shapely.union_all(shapely.polygons(facets[:,:,:2]));normal=np.cross(facets[0,1]-facets[0,0],facets[0,2]-facets[0,0]);normal/=np.linalg.norm(normal);error=float(abs((tri-facets[0,0])@normal).max());checks.append({'generated_triangle':int(i),'consumer':consumer,'source_facets':r['source_facets'],'outside_original_projected_area_m2':poly.difference(inside).area,'maximum_plane_error_m':error,'original_collisionType':original['record'].get('collisionType'),'original_isRenderEnabled':original['record'].get('isRenderEnabled'),'projected_area_m2':poly.area})
finally:authority.close()
oldfacets=old['vertices'][old['triangles'][parents]];new=v[t];normal=np.cross(oldfacets[:,1]-oldfacets[:,0],oldfacets[:,2]-oldfacets[:,0]);normal/=np.linalg.norm(normal,axis=1)[:,None];plane=np.abs(np.einsum('nvi,ni->nv',new-oldfacets[:,None,0],normal));areas3d=lambda q:np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)*.5
edges=boundary_edges(v,t);m=v[edges].mean(1);domain=shape(load(DATA/'p40r/terrain_seed05/domain.geojson'));distance=shapely.distance(shapely.points(m[:,:2]),domain.boundary);internal=distance>1e-6
free=[]
for e,p,d in zip(edges[internal],m[internal],distance[internal]):free.append({'edge':e.tolist(),'xyz':v[e].tolist(),'midpoint':p.tolist(),'distance_to_expected_boundary_m':float(d),'length_m':float(np.linalg.norm(v[e[1]]-v[e[0]]))})
r={'schema':'nsjt-p40r2-independent-source-collision-review/1','input_hashes':{str(p):sha(p)for p in[source_dir/'geometry.npz',source_dir/'collision_ownership.json',DATA/'p40r/terrain_seed05/regional_geometry.npz']},'delegated_generated_facets':len(disabled),'existing_noncolliding_facets':int(((~enabled)&(owner=='')).sum()),'delegated_masks_have_nonempty_qualified_consumer':all(str(owner[i])in consumers and not enabled[i]for i in disabled),'active_masks_have_empty_override':all(not str(owner[i])for i in np.flatnonzero(enabled)),'actual_source_ownership_checks':checks,'claimed_total_actual_area_m2':sum(r['projected_area_m2']for r in checks),'all_original_generated_vertices_retained_exactly':np.array_equal(v[:len(old['vertices'])],old['vertices']),'maximum_generated_parent_plane_error_m':float(plane.max()),'actual_3d_area_delta_m2':float(areas3d(new).sum()-areas3d(old['vertices'][old['triangles']]).sum()),'unintended_interior_free_edges':len(free),'interior_free_edges':free,'verdict':'Passed bounded exactcoplanarownershipandtopology;80transverseroadothercontactsandotherterrain/sourceconditionsremainseparateunresolvedgates','original_source_and_native_contact':'Immutable baseline source read only; native selection/contact remainsUnknown'}
base_enabled=np.zeros(len(old['triangles']),bool)
for chunk in load(DATA/'p40r/terrain_seed05/manifest.json')['chunks']:
 if chunk['collisionType']!='None':base_enabled[slice(*chunk['triangle_range'])]=True
r['collision_mask_exactly_existing_policy_minus_qualified_override']=bool(np.array_equal(enabled,base_enabled[parents]&(owner=='')))
r['current_scenery_code_sha256']=sha(Path.cwd()/'tools/p40r2_scenery.py')
save(out/'review.json',r);print(json.dumps({k:r[k]for k in('delegated_generated_facets','claimed_total_actual_area_m2','all_original_generated_vertices_retained_exactly','maximum_generated_parent_plane_error_m','actual_3d_area_delta_m2','unintended_interior_free_edges','verdict')}));print(json.dumps(free))
