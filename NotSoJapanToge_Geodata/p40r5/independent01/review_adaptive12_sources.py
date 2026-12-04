import sys,json,time,collections,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path.cwd()/'tools'))
from p40r2_scenery import SourceCache
from p40r_clearance import TerrainIndex,classify_contact
from p40r5_interfaces import active_surface_policy
D=Path('D:/NotSoJapanToge_Geodata');a=np.load(D/'p40r5/adaptive12/geometry.npz');ids=np.flatnonzero(a['input_triangle']<0);q=a['vertices'][a['triangles'][ids]];idx=TerrainIndex(q.reshape(-1,3),np.arange(len(q)*3).reshape(-1,3));cache=SourceCache();scope=[];contacts=[];start=time.time()
try:
 for key,row in cache.scene.items():
  b=row['bounds_m']
  if b is not None and not len(idx.bounds_candidates(b)):continue
  policy=active_surface_policy(row['record'],map_activation_reviewed=True)
  if policy['collision_enabled'] is False:continue
  src=cache.get(key);s=src['triangles'];valid=np.linalg.norm(np.cross(s[:,1]-s[:,0],s[:,2]-s[:,0]),axis=1)>1e-12;ss=s[valid];si=np.flatnonzero(valid);f=idx.compare_triangles(ss,include_all_pairs=True,burial_screen=False);counts=collections.Counter();details=[]
  for i,j in f['all_contact_pairs']:
   info=classify_contact(ss[i],q[j]);counts[info['classification']]+=1;details.append({'source_face':int(si[i]),'generated_face':int(ids[j]),**info})
  scope.append({'consumer':key,'shape':src['shape'],'source_facets':len(s),'policy':policy,'contact_pairs':len(details),'classifications':dict(counts)})
  if details:contacts.append({'consumer':key,'shape':src['shape'],'policy':policy,'pairs':details})
finally:cache.close()
r={'schema':'independent-finite-source-active-policy-requery/1','geometry_sha256':hashlib.sha256((D/'p40r5/adaptive12/geometry.npz').read_bytes()).hexdigest(),'scope':'All retained scene consumers selected by actual bound intersection with new facets; excludes collisionNone. Unknown serialized collision remains in scope. All source detail triangles, no active LOD waiver.','new_facets':len(q),'consumers':scope,'contacts':contacts,'elapsed_seconds':time.time()-start,'whole_physical_qualified':False};(D/'p40r5/independent01/adaptive12_active_source_requery.json').write_text(json.dumps(r,indent=2));print(json.dumps({'consumers':len(scope),'contact_consumers':len(contacts),'classifications':dict(sum((collections.Counter(row['classifications'])for row in scope),collections.Counter())),'elapsed_seconds':r['elapsed_seconds']},indent=2))
