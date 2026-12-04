import sys,numpy as np,shapely,json
from shapely.geometry import shape
sys.path.insert(0,'tools');import p40r2_scenery as s
D=s.DATA/'p40r2';out=D/'independent_composition02_01';out.mkdir();a=np.load(D/'composition02/geometry.npz');old=np.load(D/'ownership04/unified_geometry.npz');new=np.load(D/'coverage01/geometry.npz');v,t,role,idx=a['vertices'],a['triangles'],a['roles'],a['input_triangle'];reference=np.empty((len(t),3,3));mask=role!=3;reference[mask]=old['vertices'][old['triangles'][idx[mask]]];reference[~mask]=new['vertices'][new['triangles'][idx[~mask]]];assert np.array_equal(a['roles'][mask],old['roles'][idx[mask]])and np.array_equal(a['parent_triangle'][mask],old['parent_triangle'][idx[mask]])
edge=np.sort(np.stack([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]],1).reshape(-1,2),1);parent=np.repeat(np.arange(len(t)),3);order=np.lexsort((edge[:,1],edge[:,0]));u,first,count=np.unique(edge[order],axis=0,return_index=True,return_counts=True);free=u[count==1];mid=v[free,:2].mean(1);domain=shape(s.load(D/'composition02/domain.geojson'));d=shapely.distance(shapely.points(mid),domain.boundary);internal=int(np.sum(d>1e-6));nonmanifold=int(np.sum(count>2));seam=0
for q in np.flatnonzero(count==2):
 roles=role[parent[order[first[q]:first[q]+2]]];seam+=int((roles==3).any()and(roles!=3).any())
normal=np.cross(reference[:,1]-reference[:,0],reference[:,2]-reference[:,0]);normal/=np.linalg.norm(normal,axis=1)[:,None];maxdist=0.;per={}
# Check every actual output vertex against its finite parent in3D, rather than onlycentroids.
for corner in range(3):
 p=v[t[:,corner]];signed=np.sum((p-reference[:,0])*normal,axis=1);foot=p-normal*signed[:,None];inside=np.ones(len(t),bool);edge_distance=np.full(len(t),np.inf)
 for k in range(3):
  begin=reference[:,k];delta=reference[:,(k+1)%3]-begin;length=np.linalg.norm(delta,axis=1);inside&=np.sum(np.cross(delta,foot-begin)*normal,axis=1)>=-1e-8*length;alpha=np.clip(np.sum((p-begin)*delta,axis=1)/np.sum(delta*delta,axis=1),0,1);edge_distance=np.minimum(edge_distance,np.linalg.norm(p-begin-delta*alpha[:,None],axis=1))
 distance=np.where(inside,abs(signed),edge_distance);maxdist=max(maxdist,float(distance.max()))
 for value in np.unique(role):per[str(int(value))]=max(per.get(str(int(value)),0.),float(distance[role==value].max()))
assert maxdist<1e-6 and internal==0 and nonmanifold==0 and seam==270
r={'schema':'nsjt-p40r2-independent-composition-qa/1','composition_sha256':s.sha(D/'composition02/geometry.npz'),'input_geometry_hashes':{str(p):s.sha(p)for p in [D/'ownership04/unified_geometry.npz',D/'coverage01/geometry.npz']},'vertices':len(v),'triangles':len(t),'role_counts':{str(int(x)):int(np.sum(role==x))for x in np.unique(role)},'all_three_output_vertices_to_finite_parent_maximum_m':maxdist,'per_role_vertex_distance_maximum_m':per,'unintended_interior_free_edges':internal,'nonmanifold_edges':nonmanifold,'exact_shared_role3_existing_edges':seam,'inherited_roles_and_source_parents_preserved':True,'status':'Passed bounded composition topology and actual3Dparent geometry','limits':'3297role2construction controls remain unqualified; this doesnotapproveintendedterrainaccuracy/sourceclearance/nativecontact'};s.save(out/'review.json',r);print(json.dumps(r))
