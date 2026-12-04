import sys,json,zipfile,hashlib,math
from pathlib import Path
import numpy as np
sys.path.insert(0,r'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools')
from p1_geometry import load_scene_records,parse_dae,apply_transform
OUT=Path(r'D:\NotSoJapanToge_Geodata\p35i\failure_qa_forest01')
REL=Path(r'D:\NotSoJapanToge_Geodata\p35i\release01')
REPO=Path(r'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter')
placements=json.loads(Path(r'D:\NotSoJapanToge_Geodata\p33\engineering03\haruna_akagi_3_7500_3301\placements.json').read_text())
forest=json.loads((REL/'forest_manifest.json').read_text())
def readlines(b):return [json.loads(x) for x in b.splitlines() if x.strip()]
def matrix(stage):
 a=math.radians(placements[stage]['yaw_degrees']);c,s=math.cos(a),math.sin(a)
 return np.array([[c,-s,0],[s,c,0],[0,0,1.]])
logs=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p35i_runtime01\session_integrated01\runtime\beamng.log').read_text(encoding='utf8')
obs=[json.loads(l.split('P35I_OBSERVATION|',1)[1]) for l in logs.splitlines() if 'P35I_OBSERVATION|' in l]
objects={o['id']:o for o in obs if o.get('kind')=='object'}
pkg=zipfile.ZipFile(REL/'not_so_japan_toge.zip')
scene=[]
for n in pkg.namelist():
 if n.startswith('levels/not_so_japan_toge/main/') and n.endswith('items.level.json'):scene.extend(readlines(pkg.read(n)))
scene_by_name={o['name']:o for o in scene}
report={'scope':'Independent offline forest/source/native-road alignment analysis; no game or package mutation','counts':{},'stage_checks':{},'nearby_akina_forest':[]}
allforest=[]
for stage in ['akina','akagi']:
 zipname='gameproject_akina_day_dry' if stage=='akina' else 'gameproject_akagi'
 z=zipfile.ZipFile(Path(r'D:\Initial D The Arcade Map Ports')/(zipname+'.zip'))
 r=matrix(stage);t=np.array(placements[stage]['translation_xyz_m'])
 maxpos=maxrot=0;count=0
 for f in forest:
  if f['stage']!=stage:continue
  src=readlines(z.read(f['source']));gen=readlines(pkg.read(f['canonical_member']))
  assert len(src)==len(gen)==f['count']
  for i,(a,b) in enumerate(zip(src,gen)):
   exp=r@a['pos']+t
   maxpos=max(maxpos,float(np.max(np.abs(exp-b['pos']))))
   expmat=r@np.array(a['rotationMatrix']).reshape(3,3)
   maxrot=max(maxrot,float(np.max(np.abs(expmat.ravel()-b['rotationMatrix']))))
   assert a['scale']==b['scale'] and a.get('ctxid')==b.get('ctxid')
   count+=1
   if stage=='akina':allforest.append({'member':f['canonical_member'],'source_member':f['source'],'index':i,'source':a,'generated':b})
 report['counts'][stage]=count
 report['stage_checks'][stage]={'position_max_absolute_error_m':maxpos,'serialized_matrix_matches_builder_row_major_formula_max_error':maxrot,'rotation_native_semantics':'Unknown: no per-item native matrix/position observations were captured','scale_and_ctxid_preserved':True}
 if stage=='akina':akina=z
# Nearby source roads: native observations mapped through generated names and shape paths.
source=load_scene_records(akina)
roadsource=[a for a in source if a.get('class')=='TSStatic' and a.get('collisionType')=='Visible Mesh Final' and '/road/' in a.get('shapeName','').lower()]
# Actual road family has a materials/mesh folder; match names rather than path assumption.
if not roadsource:
 roadsource=[a for a in source if a.get('class')=='TSStatic' and a.get('collisionType')=='Visible Mesh Final' and 'road_' in a.get('shapeName','').lower()]
print('roads',len(roadsource),'forest',report['counts'])
maprows=json.loads((REPO/'build/p24r_akina/release03/manifests/scene.json').read_text())['objects']
source_to_gen={a['source']:a['generated_name'] for a in maprows}
spawn=np.array([-7634.167536534955,2028.547123957046,665.180603])
r=matrix('akina');t=np.array(placements['akina']['translation_xyz_m']);spawnlocal=r.T@(spawn-t)
report['spawn_world_m']=spawn.tolist();report['spawn_source_m']=spawnlocal.tolist()
roadtris=[];correcttris=[];meta=[]
for a in roadsource:
 key=a['_member']+':'+str(a['_line']);name=source_to_gen[key]
 native=objects.get(name)
 if not native:continue
 # collision and visible road family DAE. Source shape references prefixed slash.
 path=a['shapeName'].lstrip('/')
 path=next(n for n in akina.namelist() if n.lower()==path.lower())
 dae=parse_dae(akina.read(path))
 arr=[]
 for inst in dae['instances']:
  for p in dae['geometries'][inst['geometry_id']]['primitives']:
   if not len(p['triangles']):continue
   arr.append(apply_transform(p['triangles'].reshape(-1,3),inst['matrix']).reshape(-1,3,3))
 if not arr:continue
 local=np.concatenate(arr)
 # Current selected road family source scene is identity, but preserve explicit forms.
 srcmat=np.array(a.get('rotationMatrix',np.eye(3).ravel())).reshape(3,3).T
 srcscale=np.array(a.get('scale',[1,1,1]));srcpos=np.array(a.get('position',[0,0,0]))
 srcworld=local*srcscale @srcmat.T+srcpos
 intended=srcworld@r.T+t
 nativebasis=np.array(native['transform']['columns'][:3]).T
 rendered=local*np.array(native['transform']['scale'])@nativebasis.T+native['transform']['position']
 # Ignore distant original road chunks for nearest-test acceleration.
 near=np.linalg.norm(rendered.mean(axis=1)[:,:2]-spawn[:2],axis=1)<100
 if np.any(near):
  roadtris.append(rendered[near]);correcttris.append(intended[near]);meta.append({'source':key,'generated':name,'source_shape':path,'native_basis':nativebasis.tolist(),'submitted_matrix':scene_by_name[name]['rotationMatrix'],'native_minus_intended_vertex_max_m':float(np.max(np.linalg.norm(rendered-intended,axis=2)))})
report['nearby_road_objects']=meta
if roadtris:
 native=np.concatenate(roadtris);expected=np.concatenate(correcttris)
 def ontri(point,tris):
  # Vertical projection onto XY triangles, excludes nearly vertical surfaces.
  a,b,c=tris[:,0],tris[:,1],tris[:,2];v0=b[:,:2]-a[:,:2];v1=c[:,:2]-a[:,:2];v2=point[:2]-a[:,:2]
  det=v0[:,0]*v1[:,1]-v1[:,0]*v0[:,1];valid=np.abs(det)>1e-7
  uu=np.divide(v2[:,0]*v1[:,1]-v1[:,0]*v2[:,1],det,out=np.full(len(det),-99.),where=valid)
  vv=np.divide(v0[:,0]*v2[:,1]-v2[:,0]*v0[:,1],det,out=np.full(len(det),-99.),where=valid)
  hit=valid&(uu>=-1e-7)&(vv>=-1e-7)&(uu+vv<=1+1e-7)
  z=a[:,2]+uu*(b[:,2]-a[:,2])+vv*(c[:,2]-a[:,2])
  return [float(x) for x in z[hit]]
 for f in allforest:
  p=np.array(f['generated']['pos']);dist=float(np.linalg.norm(p[:2]-spawn[:2]))
  if dist>60:continue
  zs=ontri(p,native);ze=ontri(p,expected)
  report['nearby_akina_forest'].append({'source_member':f['source_member'],'instance_zero_based':f['index'],'pos_world_m':p.tolist(),'distance_xy_to_spawn_m':dist,'generated_type':f['generated']['type'],'scale':f['generated']['scale'],'road_native_projection_z_m':zs,'road_intended_projection_z_m':ze,'note':'Forest instance origin projection only; not identified screenshot trunk/branch and not collision acceptance'})
report['nearby_akina_forest'].sort(key=lambda x:x['distance_xy_to_spawn_m'])
report['notes']=['Forest positions correctly implement intended yaw and translation offline. This does not prove native forest item orientation encoding.','Source-road native bases are observed directly in the failed session. Compare their resulting surface against intended world forest points.','Original visual intrusion cannot be established without equivalent original screenshots or precise branch/mesh tests. No trees should be deleted to mask an alignment issue.']
(OUT/'analysis.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'out':str(OUT/'analysis.json'),'stage_checks':report['stage_checks'],'road_objects':len(meta),'nearby_forest':len(report['nearby_akina_forest'])},indent=2))

