import json,numpy as np
from pathlib import Path
D=Path(r'D:/NotSoJapanToge_Geodata');O=D/'p40r3/independent_layers01';T=np.load(D/'p40/context01/boundaries.npz')['source_triangles'];ledger=json.loads((D/'p40/context01/source_boundary_ledger.json').read_text());end=np.cumsum([x['triangles']for x in ledger]);out=[]
for i in[44439,44440,45851,45852,45853,45854]:
 tr=T[i]
 for u,v in zip(tr,np.roll(tr,-1,axis=0)):
  # Match actual endpoints by Euclidean3D distance; no projected-edge alias.
  hitu=np.any(np.linalg.norm(T-u,axis=2)<1e-8,axis=1);hitv=np.any(np.linalg.norm(T-v,axis=2)<1e-8,axis=1);nbr=np.flatnonzero(hitu&hitv);out.append({'wall_facet':i,'edge':[u.tolist(),v.tolist()],'neighbors':[{'facet':int(j),'source_consumer':ledger[int(np.searchsorted(end,j,side='right'))]['id'],'source_name':ledger[int(np.searchsorted(end,j,side='right'))]['source_names'],'normal_abs_z':float(abs(np.cross(T[j,1]-T[j,0],T[j,2]-T[j,0])[2])/np.linalg.norm(np.cross(T[j,1]-T[j,0],T[j,2]-T[j,0])))}for j in nbr if j!=i]})
(O/'source_wall_edges.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps([{'wall_facet':x['wall_facet'],'neighbor_facets':[n['facet']for n in x['neighbors']],'source_names':[n['source_name']for n in x['neighbors']]}for x in out],indent=2))
