"""Independent one-shot evidence review. Writes only beside this script."""
from pathlib import Path
import collections
import hashlib
import json
import re
import zipfile

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
SESSION = ROOT / 'reports/p24r_runtime01/session_reference01'
def load(path): return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
    return h.hexdigest()
checks=[]
def check(name, condition, detail=None):
    checks.append({'name':name,'passed':bool(condition),'detail':detail})

p=load(ROOT/'reports/p24r_runtime01/plan.local.json')
raw=SESSION/'runtime/beamng.log'
log=raw.read_text(encoding='utf-8-sig',errors='replace')
records=[json.loads(line.split('| ',1)[1]) for line in log.splitlines() if '|GELua.nsjtP24rTerrainReference.P24R_REFERENCE|' in line]
check('Exactly one actual native observation, no refusal',len(records)==1 and 'REFUSED' not in log)
o=records[0]
check('Independent raw parse matches coordinator extraction',o==load(ROOT/'reports/p24r_reference_review/observation.local.json'))
check('Raw log pinned by frozen evidence manifest',sha(raw)==load(SESSION/'runtime/evidence_manifest.json')['files'][0]['sha256'])
check('Normal exit, no wrapper collection failure',load(SESSION/'exit.local.json')['ExitCode']==0 and load(SESSION/'closure.local.json')['Failure'] is None and not load(SESSION/'closure.local.json')['CollectionErrors'])
check('Exact fresh isolated effective path',r'Virtual Filesystem: user path: C:\Users\WypSteur\BeamNG_P24R\terrain01\current\ (Command line argument (-userpath))' in log)
check('D3D12 actual device, listener disabled, Steam backend inactive','D3D12 device:' in log and 'Command listener disabled' in log and 'Steam not in use, Steam SaveData backend unavailable' in log)
check('Consumed authorization, no remaining starts',p['authorization']=={'Bootstrap':False,'Reference':False} and p['launch_budget']=={'Bootstrap':0,'Reference':0})
check('Bootstrap gate actually reviewed',p['reviews']['Bootstrap']['verified'] is True)
check('Original Akina mission and terrain, one material',o['mission']=='/levels/gameproject_akina_day_dry/main.level.json' and o['terrain']['terrainFile']=='/levels/gameproject_akina_day_dry/terrain.ter' and o['terrain']['materialCount']==1)
selected=o['selectedMaterials'][0]
m=selected['material']
check('Direct zero-based terrain binding agrees with native vector',selected['nativeZeroBasedIndex']==0 and selected['materialName']=='ASPHALT' and len(o['materialsVector'])==1 and o['materialsVector'][0]['material']==m)
check('Native terrain dimensions retained',o['terrain']['squareSize']==14 and o['terrain']['maxHeight']=='0')
with zipfile.ZipFile(p['source']['path']) as z:
    defs=load_source=json.loads(z.read('levels/gameproject_akina_day_dry/art/terrain/main.materials.json'))
    src=defs['ASPHALT']
    stale=defs['ASPHALT-51011c0e-adbb-44f0-8f9e-6d4592296b43']
    check('Direct selected material has exact source identity and physical fields',all(m[k]==src[k] for k in ['internalName','persistentId','diffuseMap','groundmodelName']) and m['className']==src['class'])
    check('Selected diffuse payload exists in original archive',src['diffuseMap'].lstrip('/') in z.namelist())
    check('Stale foreign diffuse absent from original archive',stale['diffuseMap'].lstrip('/') not in z.namelist())
    check('Native definition provenance matches source file',m['fileName']=='/levels/gameproject_akina_day_dry/art/terrain/main.materials.json')
    foreign=[x for x in o['registeredDefinitions'] if x['diffuseMap']==stale['diffuseMap']]
    check('Foreign definition registered but not terrain-bound',len(foreign)==1 and foreign[0]['id']!=m['id'] and foreign[0]['id'] not in [x['material']['id'] for x in o['materialsVector']])
    check('Source identity collision documented rather than ignored',src['internalName']==stale['internalName'] and src['persistentId']==stale['persistentId'] and "Internal name collision; 'ASPHALT' already exists!" in log)
check('Terrain contact explicitly not verified',o['observationOnly'] is True and o['terrainContactVerified'] is False)
clouds=o['environment']['clouds']
check('Three source CloudLayers observed',len(clouds)==3 and all(x['found'] and x['class']['value']=='CloudLayer' for x in clouds))
c=next(x for x in clouds if x['sourceName']=='testclouds1')
static={x['name'] for x in c['staticFields']['value']}
check('Cubemap and clone provenance are dynamic, not native static fields',all(x in c['dynamicFields']['value'] and x not in static for x in ['cubemap0','cloneOrigin']))
check('Observed dynamic values empty; no effective-render claim',c['fields']['cubemap0']['value']=='' and c['fields']['cloneOrigin']['value']=='')
a=o['environment']['airplanes']['value']
check('FMOD remains Unknown, no audible/binding claim',a['count']==3307 and not a['exactMatches'] and a['status']=='Unknown' and not a['provesAudiblePlayback'] and not a['provesEmitterBinding'])
check('Source-only active mod and staged ZIP hash',set(load(SESSION/'mod_database.local.json')['mods'])=={'gameproject_akina_day_dry'} and sha(Path(p['effective_userpath'])/'mods/gameproject_akina_day_dry.zip')==p['source']['sha256'])
check('Read-only logger remains pinned',sha(Path(p['logger']['destination']))==p['logger']['sha256'] and sha(Path(p['logger']['path']))==p['logger']['sha256'])
before=load(SESSION/'protected_before.local.json');after=load(SESSION/'protected_after.local.json')
bf={x['path']:x for x in before['files']};af={x['path']:x for x in after['files']}
check('Protected file set and registry equal',bf.keys()==af.keys() and before['registry_userpath_override']==after['registry_userpath_override'])
check('Protected content same before/after',all(bf[k]['sha256']==af[k]['sha256'] and bf[k]['size_bytes']==af[k]['size_bytes'] for k in bf))
check('Protected timestamps unchanged except approved identical-byte global INI',all(bf[k]['mtime_ns']==af[k]['mtime_ns'] or k==p['allowed_identical_byte_ini'] for k in bf))
check('Current protected content still matches session closure',all(Path(k).is_file() and sha(k)==row['sha256'] for k,row in af.items()))
source_ok=True
for row in p['source_archives']:
    path=Path(row['path'])
    source_ok &= path.is_file() and sha(path)==row['sha256'] and path.stat().st_size==row['size_bytes'] and path.stat().st_mtime_ns==row['mtime_ns']
check('All thirteen source archives unchanged',source_ok,len(p['source_archives']))
check('All retained prior evidence hash-identical',all(Path(x['path']).is_file() and sha(x['path'])==x['sha256'] for x in p['retention']),len(p['retention']))
check('Frozen logger/toolchain records intact',all(Path(x['path']).is_file() and sha(x['path'])==x['sha256'] for x in p['toolchain']),len(p['toolchain']))
engine_ok=True
for x in p['engine_code']:
    if 'member' in x:
        with zipfile.ZipFile(x.get('path',x.get('archive'))) as z: payload=z.read(x['member'])
        engine_ok &= hashlib.sha256(payload).hexdigest()==x['sha256']
    else: engine_ok &= sha(x['path'])==x['sha256']
check('Installed executable and observed engine references intact',engine_ok,len(p['engine_code']))
issues=[]
counts=collections.Counter()
for n,line in enumerate(log.splitlines(),1):
    match=re.match(r'\s*([\d.]+)\|([DIWE])\|([^|]+)\| ?(.*)',line)
    if not match: continue
    t,sev,origin,msg=match.groups();counts[sev]+=1
    if sev in ('E','W'):
        group=('D3D12 shutdown allocations' if origin=='d3d12ma' else 'Source controller deprecated TorqueScriptLua calls and traces' if sev=='E' and origin=='GELua.lua' else 'Source TerrainMaterial identity collision' if 'TerrainMaterial::onAdd' in origin else 'Other warning')
        issues.append({'line':n,'time_seconds':float(t),'severity':sev,'origin':origin,'group':group,'message':msg})
check('Severity counts independently match collected summary',counts['E']==29 and counts['W']==18)
check('No native logger/import error found',not any(x['severity']=='E' and ('P24R_REFERENCE' in x['origin'] or 'Collada' in x['origin'] or 'NoMesh' in x['message']) for x in issues))
report={'schema':'p24r-independent-reference-review-1','passed':sum(x['passed'] for x in checks),'total':len(checks),'checks':checks,'log_sha256':sha(raw),'direct_terrain_material':m,'severity_counts':dict(counts),'issue_groups':dict(collections.Counter(x['group'] for x in issues)),'issues':issues,'unknowns':['Terrain contact/friction and generated canonical terrain behavior are untested.','FMOD event availability and audible source behavior remain Unknown.','Dynamic field reflection does not prove universal harmlessness to arbitrary scripts or effective cloud rendering.','Source material selection shown for this actual 0.40.5 source session; not an endorsed permanent load-order strategy.']}
(OUT/'review.local.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:report[k] for k in ['passed','total','log_sha256','severity_counts','issue_groups']},indent=2))
if report['passed']!=report['total']: raise SystemExit(1)
