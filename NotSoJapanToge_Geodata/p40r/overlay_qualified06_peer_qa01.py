import sys,json,hashlib,zipfile,collections,numpy as np,xml.etree.ElementTree as ET
from pathlib import Path
from scipy.spatial import cKDTree
sys.path.insert(0,'tools');import p40r_clearance as c
D=c.DATA;root=D/'p40r/canonical_overlay_qualified06';out=D/'p40r/independent_overlay_qualified06_01';out.mkdir();checks=[]
def check(name,condition,detail=None):
 checks.append({'check':name,'passed':bool(condition),'detail':detail})
 if not condition:raise AssertionError(name)
def readjson(path):return json.loads(Path(path).read_text())
m=readjson(root/'manifest.json');registry=readjson(root/'registry.json');prior=readjson(c.BASE.parent/'registry.json');files={p.relative_to(root/'overlay').as_posix():p for p in (root/'overlay').rglob('*')if p.is_file()};P=c.PREFIX
check('exact overlay bytes',set(files)==set(m['files']) and all(c.sha(p)==m['files'][n]for n,p in files.items()))
check('all consumed upstream hashes',all(c.sha(p)==h for p,h in m['inputs'].items()))
rid={r['canonical_id']:r for r in registry['resources']};oldid={r['canonical_id']:r for r in prior['resources']};alias={r['source_id']:r for r in registry['sources']}
check('append-only accepted registry resources',all(rid.get(k)==v for k,v in oldid.items()),len(oldid))
check('append-only accepted source mappings',all(alias.get(r['source_id'])==r for r in prior['sources']),len(prior['sources']))
check('unique canonical resource IDs',len(rid)==len(registry['resources']))
check('unique source alias IDs',len(alias)==len(registry['sources']))
def leaves(v):
 if isinstance(v,dict):return sum([leaves(a)for a in v.values()],[])
 if isinstance(v,list):return sum([leaves(a)for a in v],[])
 return[v]
with zipfile.ZipFile(c.BASE)as z:
 old=set(z.namelist());effective=old|set(files)
 def read(n):return files[n].read_bytes()if n in files else z.read(n)
 oldrows=[r for n in old if n.endswith('/items.level.json')for r in c.lines(z.read(n))];newrows=[r for n in effective if n.endswith('/items.level.json')for r in c.lines(read(n))];byname={r['name']:r for r in newrows if r.get('name')}
 removed=[r for r in oldrows if r.get('shapeName','').endswith('f5102c91cb921c36c77e908e80d1d2e737a8df7dfc433303d7a1269de308ab27.dae')]
 check('one exact predecessor generated foundation omitted from scene',len(removed)==1 and removed[0]['name']not in byname)
 protected=[r for r in oldrows if r not in removed];check('every inherited protected scene row unchanged',all(byname.get(r.get('name'))==r for r in protected if r.get('name')),len(protected))
 check('accepted canonical shape, material, media and forest byte payloads inherited',all(n not in files for n in old if n.endswith(('.dae','.dds','.png','.ter','.lua','.forest4.json','.materials.json'))))
 check('all original payload members retained',all(n in effective for n in old))
 check('one authored level',set(n.split('/')[1]for n in effective if n.startswith('levels/'))=={'not_so_japan_toge'})
 classes=collections.Counter(r.get('class')for r in newrows);check('one LevelInfo and Forest manager',classes['LevelInfo']==classes['Forest']==1)
 check('no duplicate scene identities',len(byname)==sum(bool(r.get('name'))for r in newrows))
 ids=[r['persistentId']for r in newrows if r.get('persistentId')];check('no duplicate persistent IDs',len(ids)==len(set(ids)))
 for n in effective:
  if n.endswith('/items.level.json'):
   for r in c.lines(read(n)):
    if r.get('class')=='SimGroup':check('scene folder child '+r['name'],n.rsplit('/',1)[0]+'/'+r['name']+'/items.level.json'in effective)
    if r.get('shapeName'):check('scene shape exists '+r['name'],r['shapeName'].lstrip('/')in effective)
 missing_inherited=[]
 for r in registry['resources']:
  if r['canonical_id']not in oldid:check('new registry typed output '+r['canonical_id'],P+r['output_path']in effective)
  elif P+r['output_path']not in effective:missing_inherited.append(r['canonical_id'])
  for dep in leaves(r['dependencies']):
   if isinstance(dep,str)and dep.startswith('res_'):check('registry dependency '+dep,dep in rid)
 forestn=[n for n in old if n.endswith('.forest4.json')];check('69337 original Forest placements identical',sum(len(c.lines(z.read(n)))for n in forestn)==69337 and all(n not in files for n in forestn))
 defs=json.loads(read(P+'art/forest/managedItemData.json'));olddefs=json.loads(z.read(P+'art/forest/managedItemData.json'));check('35 original Forest type definitions unchanged',len(olddefs)==35 and all(defs.get(k)==v for k,v in olddefs.items()))
 check('six new Forest aliases only',len(defs)==41)
 generated=0
 for n in effective-old:
  if n.endswith('.forest4.json'):
   rows=c.lines(read(n));generated+=len(rows);check('new Forest type references '+n,all(r['type']in defs and n.endswith('/'+r['type']+'.forest4.json')for r in rows))
 check('generated Forest count',generated==4351,generated)
 mats={};targets=[]
 for n in effective:
  if n.endswith('.materials.json'):
   for name,d in json.loads(read(n)).items():
    check('material name unique '+name,name not in mats);mats[name]=d
    if d.get('class')=='Material'and d.get('mapTo'):targets.append(d['mapTo'])
    if n in files:
     for stage in d.get('Stages',[]):
      for key,val in stage.items():
       if key.endswith('Map')and isinstance(val,str)and val.startswith('/levels/'):
        q=val.lstrip('/');check('new texture dependency '+q,q in effective or q.replace('.png','.dds')in effective)
 check('mapTo targets unique',len(targets)==len(set(targets)))
 expected=np.load(D/'p40r/terrain_seed05/regional_geometry.npz');ev=expected['vertices'][expected['triangles']];tree=cKDTree(ev.mean(1));maxerr=0.;covered=[];terrain_count=0;visual_count=0
 ns='{http://www.collada.org/2005/11/COLLADASchema}'
 for r in newrows:
  if r.get('__parent')not in ['P40RTerrain','P40RRoadVisuals']:continue
  raw=read(r['shapeName'].lstrip('/'));xml=ET.fromstring(raw);check('new DAE default namespace '+r['name'],b'<COLLADA xmlns='in raw and b'ns0:'not in raw)
  local,meta=c.payload_triangles(raw);world=c.actual_points(local.reshape(-1,3),r).reshape(-1,3,3)
  for part in meta['geometry_parts']:
   ident=part['material_binding'];check('new DAE material consumer '+r['name'],ident is not None and ident.removesuffix('-material')in mats)
  if r['__parent']=='P40RTerrain':
   terrain_count+=len(world);distance,idx=tree.query(world.mean(1));covered.extend(idx.tolist());aligned=ev[idx];error=np.linalg.norm(world[:,:,None,:]-aligned[:,None,:,:],axis=3).min(2).max(1);maxerr=max(maxerr,float(error.max()))
   check('serialized terrain actual triangle numeric equivalence '+r['name'],float(error.max())<2e-5,float(error.max()))
  else:
   visual_count+=len(world);check('visual layer noncolliding '+r['name'],r.get('collisionType')=='None')
 check('complete generated terrain triangle coverage',terrain_count==len(ev) and len(set(covered))==len(ev),{'emitted':terrain_count,'unique_source':len(set(covered)),'expected':len(ev)})
 check('frozen road visual triangle count retained',visual_count==53972,visual_count)
 check('no original ZIP runtime dependency embedded',not any(n.endswith('.zip')for n in effective))
result={'schema':'nsjt-p40r-independent-overlay-qa/1','overlay_manifest_sha256':c.sha(root/'manifest.json'),'terrain_sha256':c.sha(D/'p40r/terrain_seed05/regional_geometry.npz'),'checks':checks,'check_count':len(checks),'status':'Passed','maximum_generated_terrain_serialization_error_m':maxerr,'terrain_triangles':terrain_count,'generated_forest_placements':generated,'source_scene_rows_compared':len(protected),'inherited_registry_paths_absent_from_accepted_and_successor':missing_inherited,'native_readiness':'Blocked; independent source clearance and regional terrain gates are not waived','game_launched':False};c.save(out/'review.json',result);print(json.dumps({k:v for k,v in result.items()if k!='checks'}))
