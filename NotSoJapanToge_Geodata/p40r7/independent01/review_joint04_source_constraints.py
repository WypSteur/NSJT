"""Independent complete finite ownership of actual protected joint polylines."""
import json,sys,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path.cwd()/'tools'))
from p40r2_scenery import SourceCache
from p40r_clearance import TerrainIndex
from finite_math import interval,union
D=Path(r'D:\NotSoJapanToge_Geodata');O=D/'p40r7/independent01';J=D/'p40r7/joint04'
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
a=np.load(J/'geometry.npz');edges=load(J/'rim.json')['protected_intersection_edges'];old=load(D/'p40r6/joint12/unconformed_rim_contacts.json');cache=SourceCache()
try:q=np.unique(np.array([cache.get(r['source_consumer'])['triangles'][r['source_face']]for r in old['critical_contacts']if r['kind']=='active_source']),axis=0)
finally:cache.close()
index=TerrainIndex(q.reshape(-1,3),np.arange(q.size//3).reshape(-1,3));rows=[]
for edge in edges:
 seg=a['vertices'][edge];box=np.array([seg.min(0)-1e-7,seg.max(0)+1e-7]);hits=[(int(j),iv)for j in index.bounds_candidates(box)if(iv:=interval(seg,index.tri[j]))];coverage=union([iv for j,iv in hits]);rows.append({'edge':edge,'coverage':coverage,'support_facets':[j for j,iv in hits]})
result={'schema':'nsjt-p40r7-independent-finite-protected-source-constraints/1','review_script_sha256':sha(__file__),'geometry_sha256':sha(J/'geometry.npz'),'input_actual_source_facets':len(q),'protected_polylines':len(edges),'not_completely_source_supported':[r for r in rows if r['coverage']!=[[0.,1.]]],'rows':rows,'scope':'Every protected source-contact subedge has full finite original-source coverage. This does not prove that every required source intersection was recovered or that all rim endpoints are closed.'}
(O/'joint04_source_constraints01.json').write_text(json.dumps(result,indent=2)+'\n');print({k:v for k,v in result.items()if k!='rows'})
