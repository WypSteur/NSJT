"""Requery actual joint05 standing functions under strict endpoint/crease policy."""
import sys,collections
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path.cwd()/'tools'))
from p40_context import DATA,load,save,sha
from p40r2_scenery import SourceCache
from p40r4_infrastructure import retained_road_index
from p40r6_joint import qualify_curtain
p=DATA/'p40r6/joint05';a=np.load(p/'geometry.npz');q=a['vertices'][a['triangles']];pairs=load(p/'contacts.json')['pairs'];components=load(DATA/'p40r4/infrastructure03/components.json');consumer='p24_akina_63fe8432fdcb646ef991';cache=SourceCache();proof=[]
try:
 src=cache.get(consumer)['triangles'];road,_=retained_road_index(cache)
 for c in components:
  if c['consumer']!=consumer:continue
  rows=[r for r in pairs if r['consumer']==consumer and r['source_facet']in c['source_facets']and r['generated_collision_enabled']and r['attribution']=='Unresolved new contact extent']
  if not rows:continue
  soil=q[sorted(set(r['generated_face']for r in rows))];r=qualify_curtain(src[c['source_facets']],rows,soil,road);proof.append({'component':c['id'],'actual_pairs':len(rows),**r})
finally:cache.close()
r={'schema':'nsjt-p40r6-independent-actual-curtain-policy-replay/1','geometry_sha256':sha(p/'geometry.npz'),'policy_code_sha256':sha(Path.cwd()/'tools/p40r6_joint.py'),'components':proof,'actual_pair_count':sum(r['actual_pairs']for r in proof),'all_finite_functions_qualified':all(r['qualified']for r in proof),'endpoint_exception_rows':[row for r in proof for row in r['section_checks']if row.get('finite_section_extremum_endpoint')],'standing_crease_rows':[row for r in proof for row in r['section_checks']if row.get('finite_standing_crease')],'scope':'Production-policy replay corroborated by separate actual source crease-edge/aggregate contact graph geometry; no global solid or native acceptance'};save(DATA/'p40r6/independent01/joint05_curtain_strict_replay01.json',r)
print({k:v for k,v in r.items()if k not in('components','endpoint_exception_rows','standing_crease_rows')});print('endpoint rows',len(r['endpoint_exception_rows']),'crease rows',len(r['standing_crease_rows']))
