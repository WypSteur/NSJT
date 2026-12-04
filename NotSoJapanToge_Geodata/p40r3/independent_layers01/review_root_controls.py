import json,sys,numpy as np
from pathlib import Path
sys.path.insert(0,'tools')
from p40r2_scenery import SourceCache
from p40r_clearance import TerrainIndex,classify_contact,contact_points
D=Path(r'D:/NotSoJapanToge_Geodata');O=D/'p40r3/independent_layers01';cache=SourceCache();contacts=json.loads((D/'p40r3/contacts04/contacts.json').read_text());ground=np.load(D/'p40/context01/boundaries.npz')['source_triangles'];ledger=json.loads((D/'p40/context01/source_boundary_ledger.json').read_text());ends=np.cumsum([x['triangles']for x in ledger]);index=TerrainIndex(ground.reshape(-1,3),np.arange(len(ground)*3).reshape(-1,3));out=[]
for ordinal in(':141',':34'):
 consumer=next(x['consumer']for x in contacts['consumers']if x['source_kind']=='original_forest'and x['consumer'].endswith(ordinal));s=cache.get(consumer);rec=s['record'];pairs=[x for x in contacts['pairs']if x['consumer']==consumer];ids=sorted(set(x['source_facet']for x in pairs));controls=index.compare_triangles(s['triangles'][ids],include_all_pairs=True,burial_screen=False);byfacet={f:[]for f in ids}
 for ii,gi in controls['all_contact_pairs']:
  f=ids[ii];detail=classify_contact(s['triangles'][f],ground[gi]);pts=contact_points(s['triangles'][f],ground[gi]);
  if len(pts):byfacet[f].append((gi,pts))
 rows=[]
 for pair in pairs:
  f=pair['source_facet'];pts=np.array(pair['contact'].get('witnesses',[]));row={'source_facet':f,'generated_face':pair['generated_face'],'new_witnesses':pts.tolist(),'same_facet_source_controls':[]}
  for gi,old in byfacet[f]:
   tr=ground[gi];n=np.cross(tr[1]-tr[0],tr[2]-tr[0]);n/=np.linalg.norm(n);owner=ledger[int(np.searchsorted(ends,gi,side='right'))];obj=cache.scene[owner['id']]['record'];dist=[]
   for p in pts:
    ds=[]
    for a,b in zip(old,np.roll(old,-1,axis=0)):
     d=b-a;u=np.clip((p-a)@d/max(d@d,1e-30),0,1);ds.append(float(np.linalg.norm(p-a-u*d)))
    dist.append(min(ds))
   row['same_facet_source_controls'].append({'original_ground_facet':gi,'original_ground_consumer':owner['id'],'original_ground_collisionType':obj.get('collisionType','omitted'),'source_plane_normal':n.tolist(),'source_z_extrapolated_at_new_witnesses':[float(tr[0,2]-((p[:2]-tr[0,:2])@n[:2])/n[2])if abs(n[2])>1e-8 else None for p in pts],'current_z_minus_source_extended_plane_m':[float(p[2]-(tr[0,2]-((p[:2]-tr[0,:2])@n[:2])/n[2]))if abs(n[2])>1e-8 else None for p in pts],'new_segment_endpoint_distance_to_original_curve_m':dist,'original_contact_points':old.tolist()})
  rows.append(row)
 out.append({'consumer':consumer,'contacts':rows,'qualification':'Proposed bounded source-planted trunk/soil domain, not exact original contact-curve equivalence. No automatic root-height waiver; actual same-facet contact controls, physical source policy and road separation separately recorded.'})
cache.close();(O/'forest_semantics03.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps([{ 'consumer':x['consumer'].split(':')[-1],'contacts':[{ 'facet':y['source_facet'],'controls':[{k:z[k]for k in('original_ground_facet','original_ground_collisionType','source_plane_normal','current_z_minus_source_extended_plane_m','new_segment_endpoint_distance_to_original_curve_m')}for z in y['same_facet_source_controls']]}for y in x['contacts']]}for x in out],indent=2))
