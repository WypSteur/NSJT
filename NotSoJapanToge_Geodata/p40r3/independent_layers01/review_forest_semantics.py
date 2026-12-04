import json,sys,numpy as np
from pathlib import Path
sys.path.insert(0,'tools')
from p40r2_scenery import SourceCache
from p40r3_contacts import collision_facet_ids
from p40r_clearance import TerrainIndex,classify_contact,contact_points
D=Path(r'D:/NotSoJapanToge_Geodata');O=D/'p40r3/independent_layers01';cache=SourceCache();contacts=json.loads((D/'p40r3/contacts04/contacts.json').read_text());ground=np.load(D/'p40/context01/boundaries.npz')['source_triangles'];ledger=json.loads((D/'p40/context01/source_boundary_ledger.json').read_text());ends=np.cumsum([x['triangles']for x in ledger]);index=TerrainIndex(ground.reshape(-1,3),np.arange(len(ground)*3).reshape(-1,3));frames=json.loads((D/'p33/engineering03/haruna_akagi_3_7500_3301/candidate.json').read_text())['frames'];print('framekeys',frames[0].keys());out=[]
for ordinal in(':141',':34'):
 consumer=next(x['consumer']for x in contacts['consumers']if x['source_kind']=='original_forest'and x['consumer'].endswith(ordinal));s=cache.get(consumer);r=s['record'];ids=collision_facet_ids(s);local=(s['triangles']-r['pos'])@np.linalg.inv(np.array(r['rotationMatrix']).reshape(3,3));points=[]
 for pair in contacts['pairs']:
  if pair['consumer']!=consumer:continue
  for p in pair['contact'].get('witnesses',[]):
   p=np.array(p);hits=index.sample(p[None])[0];controls=[]
   for j,z in hits:
    owner=ledger[int(np.searchsorted(ends,j,side='right'))];obj=cache.scene[owner['id']]['record'];controls.append({'facet':j,'z':z,'source_z_minus_new_m':float(z-p[2]),'consumer':owner['id'],'collisionType':obj.get('collisionType','omitted'),'shape':obj.get('shapeName')})
   points.append({'newcontact_xyz':p.tolist(),'sourceground_at_same_xy':controls})
 out.append({'consumer':consumer,'record':r,'colmesh_worldlocal_bounds_m':[local[ids].reshape(-1,3).min(0).tolist(),local[ids].reshape(-1,3).max(0).tolist()],'colmesh_count':len(ids),'native_up_world':np.array(r['rotationMatrix']).reshape(3,3)[2].tolist(),'contacts':points,'collision_parts':[p for p in s['metadata']['geometry_parts']if any(str(n).startswith('colmesh')for n in p['node_path'])]})
cache.close();(O/'forest_semantics01.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
