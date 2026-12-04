import hashlib,json,sys,zipfile,math,copy
from pathlib import Path
import numpy as np
sys.path.insert(0,'tools')
import p34_fixture
from p1_geometry import load_scene_records
ROOT=Path.cwd();OUT=ROOT/'reports/p34_qa01';BUILD=Path('D:/NotSoJapanToge_Geodata/p34/fixture02')
def h(b):return hashlib.sha256(b).hexdigest()
checks=[]
def check(label,value):
 assert value,label
 checks.append(label)
m=json.loads((BUILD/'manifest.json').read_text());c=json.loads((BUILD/'contract.json').read_text());payload=(BUILD/'nsjt_p34_terrain.zip').read_bytes()
check('Package hash/length match actual bytes',h(payload)==m['package_sha256'] and len(payload)==m['package_bytes'])
with zipfile.ZipFile(BUILD/'nsjt_p34_terrain.zip') as z,zipfile.ZipFile(ROOT/'build/p31_lod_fix/release01/not_so_japan_toge.zip') as a:
 files={n:z.read(n) for n in z.namelist()}; names=set(files)
 check('No duplicate/escaping ZIP members',len(names)==len(z.namelist()) and all(n.startswith('levels/not_so_japan_toge/') and '..' not in n.split('/') for n in names))
 check('Manifest exact member set+hashes',m['files']=={n:h(b) for n,b in files.items()})
 check('Contract actual ZIP copy equals sidecar',files[p34_fixture.BASE+'p34_contract.json']==(BUILD/'contract.json').read_bytes())
 check('Every accepted copied resource exact bytes',all(files[x['member']]==a.read(x['member']) and h(files[x['member']])==x['sha256'] for x in m['source_payloads']))
 records=load_scene_records(z);byname={o['name']:o for o in records}
 check('Scene unique names+IDs',len(byname)==len(records) and len({o['persistentId'] for o in records})==len(records))
 check('Exact scene class cardinality',sorted(o['class'] for o in records)==sorted(['SimGroup']*2+['SpawnSphere','LevelInfo','ScatterSky']+['TerrainBlock']*4+['TSStatic']*2+['SFXEmitter']*2+['SFXSpace']))
 check('No original controller/audio files',[(n,files[n]) for n in names if n.endswith('.lua')]==[(p34_fixture.BASE+'mainLevel.lua',b'local M = {}\nreturn M\n')] and not any(n.lower().endswith(('.mp3','.ogg','.wav','.bank')) for n in names))
 check('No active audio resource bindings',all(not any(k in o for k in ['fileName','filename','track','soundAmbience']) for o in records if o['class'] in ['SFXEmitter','SFXSpace']))
 check('No autoplay emitter',all(o['playOnAdd'] is False and o['volume']==0 for o in records if o['class']=='SFXEmitter'))
 check('Scene file path closure',all(s.lstrip('/') in names or str(Path(s.lstrip('/')).with_suffix('.dds')).replace('\\','/') in names for o in records for s in p34_fixture.strings(o) if s.startswith('/levels/not_so_japan_toge/')))
 mats=[v for n,b in files.items() if n.endswith('.materials.json') and '/art/terrain/' in n for v in json.loads(b).values()]
 check('Terrain internalNames unique',len(mats)==2 and len({v['internalName'] for v in mats})==2)
 check('Terrain material attachments resolve uniquely',all(sum(v['internalName']==t['material_internal_name'] for v in mats)==1 for t in c['terrains']))
 report=[]
 poses=json.loads(p34_fixture.PLACEMENTS.read_text())
 for stage in ['akina','akagi']:
  archive='gameproject_akina_day_dry.zip' if stage=='akina' else 'gameproject_akagi.zip'
  with zipfile.ZipFile('D:/Initial D The Arcade Map Ports/'+archive) as source:
   source_rows=load_scene_records(source);sr=next(x for x in source_rows if x['class']=='TerrainBlock');original=source.read(sr['terrainFile'].lstrip('/'))
   for t in [t for t in c['terrains'] if t['stage']==stage]:
    actual=byname[t['name']];angle=math.radians(poses[stage]['yaw_degrees'] if t['kind']=='yaw' else 0);rot=np.array([[math.cos(angle),-math.sin(angle),0],[math.sin(angle),math.cos(angle),0],[0,0,1]])
    expectedp=rot@sr['position']+np.array(poses[stage]['translation_xyz_m'])+([0,12000,0] if t['kind']=='reference' else np.zeros(3));expectedr=rot@np.array(sr['rotationMatrix']).reshape(3,3)
    check(t['name']+' exact independently composed source pose',np.array_equal(expectedp,actual['position']) and np.array_equal(expectedr.ravel(),actual['rotationMatrix']))
    check(t['name']+' source size/maxHeight/omitted scale preserved',actual['maxHeight']==sr['maxHeight'] and actual['squareSize']==sr['squareSize'] and ('scale' in actual)==('scale' in sr))
    terrain=files[actual['terrainFile'].lstrip('/')]
    check(t['name']+' original height/layer prefix exact',terrain[:196613]==original[:196613])
    if stage=='akina':check('Akina full terrain original bytes',terrain==original)
    for p in t['probes']:
     point=np.array(p['world_xyz_m']);local=np.linalg.solve(expectedr,point-expectedp);inside=bool(np.all((local[:2]>0)&(local[:2]<3570)))
     check(t['name']+'/'+p['label']+' independent hit prediction',inside==p['expected_hit'])
     for other in c['terrains']:
      if other['name']==t['name']:continue
      local_other=np.linalg.solve(np.array(other['rotation_matrix']),point-other['position_m'])
      check(t['name']+'/'+p['label']+' no other-terrain ray contamination '+other['name'],not np.all((local_other[:2]>=0)&(local_other[:2]<=3584)))
     report.append({'terrain':t['name'],'probe':p['label'],'local_xy_m':local[:2].tolist(),'inside':inside})
  for w in [w for w in c['witnesses'] if w.get('source_stage')==stage or stage in w['name']]:
   original=next(o for o in source_rows if o['_member']==w['source_member'] and o['_line']==w['source_line']);actual=byname[w['name']]
   check(w['name']+' omitted source fields retained',all(k not in original and k not in actual for k in w['omitted']))
   omitted={'name','class','persistentId','__parent','shapeName','fileName','filename','track','soundAmbience','playOnAdd','volume'}
   check(w['name']+' other source fields preserved',all(actual.get(k)==v for k,v in original.items() if not k.startswith('_') and k not in omitted))
 check('Fresh deterministic repeat directory',not (OUT/'repeat_fixture02').exists())
 repeat=p34_fixture.build(OUT/'repeat_fixture02')
 check('Package rebuilt byte identical',payload==(OUT/'repeat_fixture02/nsjt_p34_terrain.zip').read_bytes())
 check('All three generated files rebuilt byte identical',all((BUILD/n).read_bytes()==(OUT/'repeat_fixture02'/n).read_bytes() for n in ['contract.json','manifest.json','nsjt_p34_terrain.zip']))
(OUT/'artifact_checks.local.json').write_text(json.dumps({'status':'Verified by independent static checks','checks_passed':len(checks),'checks':checks,'probes':report,'package_sha256':h(payload),'package_bytes':len(payload),'native_acceptance':'Unknown'},indent=2)+'\n')
print(json.dumps({'checks_passed':len(checks),'package_sha256':h(payload),'package_bytes':len(payload)}))
