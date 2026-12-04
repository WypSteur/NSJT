import json,sys,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path.cwd()/'tools'))
from p40r2_scenery import SourceCache
from p40r3_composition import finite_distance
D=Path('D:/NotSoJapanToge_Geodata');report=json.loads((D/'p40r5/infrastructure06/review.json').read_text());g=np.load(Path(report['input_geometry']));v,t=g['vertices'],g['triangles'];cache=SourceCache();caps=[];provenance=[]
try:
 for comp in report['selected_support_components']:
  consumer=comp['id'].split(':component:')[0];source=cache.get(consumer)
  for face in comp['source_facets']:caps.append(source['triangles'][face]);provenance.append({'consumer':consumer,'source_face':face,'collisionType':source['record'].get('collisionType'),'isRenderEnabled':source['record'].get('isRenderEnabled')})
finally:cache.close()
caps=np.array(caps);checks=[];seen=set()
for row in report['fit']['finite_cap_conflicts']:
 key=tuple(row['fixed_global_vertices'])
 if key in seen:continue
 seen.add(key);xy=np.array(row['xy']);source=caps[row['source_local_face']];sn=np.cross(source[1]-source[0],source[2]-source[0]);sz=float(source[0,2]-(xy-source[0,:2])@sn[:2]/sn[2]);candidate=[]
 for face in np.flatnonzero(np.all(np.isin(np.array(key)[:,None],t),axis=0)) if False else np.flatnonzero(np.sum(np.isin(t,key),axis=1)==len(key)):
  q=v[t[face]]
  try:b=np.linalg.solve((q[1:,:2]-q[0,:2]).T,xy-q[0,:2])
  except np.linalg.LinAlgError:continue
  w=np.r_[1-b.sum(),b]
  if w.min()<-1e-7:continue
  lo=q[:,2]-1.;hi=q[:,2].copy()
  for k,idx in enumerate(t[face]):
   if idx in key:lo[k]=hi[k]=q[k,2]
  least=float(np.where(w>=0,w*lo,w*hi).sum());distance=float(finite_distance(np.array([[*xy,sz]]),source[None])[0]);candidate.append({'global_generated_face':int(face),'triangle_vertices':t[face].tolist(),'fixed_xyz':v[list(key)].tolist(),'barycentric':w.tolist(),'least_soil_z_m':least,'actual_source_z_m':sz,'finite_source_distance_m':distance,'necessary_bound_or_cap_relaxation_m':least-sz,'replayed_minus_reported_minimum_m':least-row['minimum_permitted_soil_z_m']})
 exact=[x for x in candidate if abs(x['replayed_minus_reported_minimum_m'])<1e-8]
 checks.append({'reported':row,'source_provenance':provenance[row['source_local_face']],'actual_finite_replays':exact,'all_candidates':candidate})
 if len(checks)>=5:break
r={'schema':'independent-finite-cap-bound-contradiction/1','input_geometry_sha256':hashlib.sha256(Path(report['input_geometry']).read_bytes()).hexdigest(),'source_caps_reconstructed':len(caps),'selected_unique_fixed_pairs':len(checks),'checks':checks,'interpretation':'Actual finite cap and fixed generated soil under current vertex-box preservation model conflict. This is independent of gradient polygon/LP convergence; not proof against alternative generated topology or physical ownership.','all_replayed':all(x['actual_finite_replays']for x in checks),'all_positive_gap':all(x['actual_finite_replays']and min(y['necessary_bound_or_cap_relaxation_m']for y in x['actual_finite_replays'])>1e-7 for x in checks)};(D/'p40r5/independent01/infrastructure06_fixed_cap_replay.json').write_text(json.dumps(r,indent=2));print(json.dumps({k:v for k,v in r.items()if k!='checks'},indent=2));print(json.dumps([{'pair':x['reported']['fixed_global_vertices'],'replays':x['actual_finite_replays']}for x in checks],indent=2))
