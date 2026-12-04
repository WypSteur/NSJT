"""All retained vertices against actual changed rim edges, finite XYZ test."""
import json,hashlib
from pathlib import Path
import numpy as np,shapely
D=Path(r'D:\NotSoJapanToge_Geodata');O=D/'p40r7/independent01';J=D/'p40r7/joint04';a=np.load(J/'geometry.npz');v,t=a['vertices'],a['triangles'];rim=json.loads((J/'rim.json').read_text());ids=np.array(rim['final_new_face_indices']);r=t[ids];edges=np.unique(np.sort(np.r_[r[:,:2],r[:,1:],r[:,[2,0]]],axis=1),axis=0);tree=shapely.STRtree(shapely.points(v[:,:2]));rows=[]
used=set(np.unique(t));newused=set(np.unique(r))
for edge in edges:
 aa,bb=v[edge];delta=bb-aa;length=np.linalg.norm(delta)
 if length<=2e-7:continue
 for ident in tree.query(shapely.LineString(np.array([aa,bb])[:,:2]),predicate='dwithin',distance=1e-7):
  if ident in edge or ident not in used:continue
  u=float((v[ident]-aa)@delta/(length*length));distance=float(np.linalg.norm(v[ident]-aa-u*delta))
  if u*length>1e-7 and (1-u)*length>1e-7 and distance<=1e-7:rows.append({'vertex':int(ident),'edge':edge.tolist(),'parameter':u,'distance_m':distance,'vertex_used_in_new_rim':ident in newused})
result={'schema':'nsjt-p40r7-independent-reverse-T-joint-review/1','review_script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'geometry_sha256':hashlib.sha256((J/'geometry.npz').read_bytes()).hexdigest(),'actual_new_rim_edges':len(edges),'all_mesh_used_vertices':len(used),'finite_T_joint_candidates':rows,'scope':'Every used retained/generated vertex tested against actual new rim edges, strict finite interior >1e-7 from endpoints and XYZ distance<=1e-7; close distinct sheets still require review rather than automatic welding.'}
(O/'joint04_reverse_T01.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
