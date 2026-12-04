"""Independent API adversaries, each tied to the exact reviewed implementation."""
import sys,json,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path.cwd()/'tools'))
import p40r7_joint as j
O=Path(r'D:\NotSoJapanToge_Geodata\p40r7\independent01')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
rows={}
p=j.RoundoffPool(np.array([[1000.,0,0],[0,0,0]]));r=p.radius
ids=[p.point(np.array([1000.+delta*r,0,0]))for delta in(.75,-.75)]
rows['fixed_anchor_complete_link']={'radius':r,'ids':ids,'input_cluster_diameter_m':1.5*r,'recorded_bound_m':p.maximum_identified_distance,'within_complete_link':ids[0]!=ids[1]}
v=np.array([[0.,0,0],[2.,0,0],[0,2.,0]]);src=np.array([[[.5,.2,-1],[.5,.2,1],[.5,.4,0]]])
try:
 points,f,parents,locked,ev=j.shared_arrangement({'vertices':v,'triangles':np.array([[0,1,2]])},[0],src)
 expected=np.array([[.5,.2,0],[.5,.4,0]])
 rows['finite_dangling_interior_contact']={'vertices':points.tolist(),'faces':f.tolist(),'protected_edges':sorted(map(list,locked)),'finite_contact_endpoints':expected.tolist(),'closest_endpoint_distances_to_exported_vertices_m':[float(np.linalg.norm(points[np.unique(f)]-x,axis=1).min())for x in expected],'evidence':ev}
except Exception as e:rows['finite_dangling_interior_contact']={'rejected':str(e)}
# Near-collinear old diagonal has one small face; a legal common-strip flip
# preserves the exact outer ring while replacing both generated parents.
v=np.array([[0.,0,0],[1.,0,0],[1.,1,0],[0.,1e-11,0]])
f=np.array([[0,1,3],[1,2,3]])
for name,locks in [('unlocked',[]),('protected',[(1,3)])]:
 out,ev=j.remesh_small_cells(v,f,locks);rows['flip_'+name]={'faces':out.tolist(),'evidence':ev}
result={'schema':'nsjt-p40r7-independent-shared-adversaries/1','reviewed_tool_sha256':sha(j.__file__),'review_script_sha256':sha(__file__),'rows':rows}
(O/'shared_adversaries01.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
