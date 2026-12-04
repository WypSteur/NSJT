"""Independent actual-package QA. Read sources/build; write fresh QA JSON only."""
import collections, hashlib, json, math, sys, zipfile
from pathlib import Path
import numpy as np

ROOT = Path(r'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter')
FROZEN = Path(r'D:\NotSoJapanToge_Geodata\p35\integrated03')
BASE = ROOT/'build/p31_lod_fix/release01/not_so_japan_toge.zip'
PREFIX = 'levels/not_so_japan_toge/'
SOURCES = {'akina': 'gameproject_akina_day_dry', 'akagi': 'gameproject_akagi'}
SOURCE_HASH = {'akina':'77c4c49f70443f873c80d9c72af1a91ca44df4eca89817fd18d6e6d4d27d4b4e', 'akagi':'8573b3f93ac05dd3aab333a59218518917544c6f3f0ec4fbcf1661bd207ff63f'}
def load(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def digest(b): return hashlib.sha256(b).hexdigest()
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''): h.update(b)
    return h.hexdigest()
def rows(b): return [json.loads(x) for x in b.splitlines() if x.strip()]

def main(folder, output):
    folder=Path(folder); output=Path(output)
    if output.exists(): raise ValueError('Fresh QA output required')
    checks=collections.Counter(); failures=[]; errors=[]
    def check(v,label):
        checks[label]+=1
        if not v: failures.append(label)
    fm=load(FROZEN/'manifest.json'); ledger=load(FROZEN/'source_disposition.json'); fl=load(FROZEN/'forest_manifest.json')
    check(sha(FROZEN/'manifest.json')=='c54001f872b84da9e3637e1c2f9787f559eb42ac17af549922d5a02f5200f144','Frozen overlay manifest pin')
    check(sha(BASE)=='77fd6c91836803652e8bdb70140bb14896c12e0c1f79af3785c39beeac1d5de3','Accepted P31S package pin')
    placement=load(r'D:\NotSoJapanToge_Geodata\p33\engineering03\haruna_akagi_3_7500_3301\placements.json')
    def R(s):
        a=math.radians(placement[s]['yaw_degrees']); c=math.cos(a); q=math.sin(a)
        return np.array([[c,-q,0],[q,c,0],[0,0,1.]])
    def P(v,s): return R(s)@(np.array(v)-[*placement[s]['source_anchor_xy_m'],0])+placement[s]['translation_xyz_m']
    with zipfile.ZipFile(BASE) as old, zipfile.ZipFile(folder/'not_so_japan_toge.zip') as new:
        names=new.namelist(); name_set=set(names)
        check(len(names)==len(name_set),'Unique ZIP member names')
        check(all(n.startswith(PREFIX) for n in names),'Exactly one authored level namespace')
        check(PREFIX+'main/items.level.json' in name_set and PREFIX+'main/MissionGroup/items.level.json' in name_set and PREFIX+'info.json' in name_set, 'Accepted folder-based unified mission entry')
        scene=[r for n in names if n.endswith('/items.level.json') for r in rows(new.read(n))]
        byname={r['name']:r for r in scene}
        canon={r['name']:r for n in old.namelist() if n.endswith('/items.level.json') for r in rows(old.read(n))}
        counts=collections.Counter(r['class'] for r in scene)
        check(len(byname)==len(scene),'Unique scene identities')
        check(len({r['persistentId'] for r in scene})==len(scene),'Unique persistent IDs')
        for cls,n in [('Forest',1),('TerrainBlock',0),('LevelInfo',1),('ScatterSky',1),('TimeOfDay',1),('SpawnSphere',4)]: check(counts[cls]==n,'World ownership '+cls)
        check(not any(r['name'].startswith('p30_') for r in scene),'Old connector inactive')
        for n in names:
            if n.endswith('/items.level.json'):
                for r in rows(new.read(n)):
                    if r['class']=='SimGroup': check(n.rsplit('/',1)[0]+'/'+r['name']+'/items.level.json' in name_set,'Every group has child file')
                    if r.get('__parent'):check(r['__parent'] in byname,'Scene parent closure')
                    if r.get('shapeName'):check(r['shapeName'].lstrip('/') in name_set,'Shape closure')
        # All immutable source library payloads compare against actual accepted ZIP.
        lib=[n for n in old.namelist() if n.startswith(PREFIX+'art/canonical/')]
        for n in lib: check(n in name_set and digest(new.read(n))==digest(old.read(n)),'Accepted canonical payload byte equality')
        for n in old.namelist():
            if n.endswith('.ter'):check(n in name_set and new.read(n)==old.read(n),'Original terrain binary retained byte-identical')
        for n,h in fm['files'].items():
            if n.endswith(('mainLevel.lua','info.json')):continue
            if n==PREFIX+'main/MissionGroup/items.level.json':
                frozenrows=rows((FROZEN/'overlay'/n).read_bytes());actualrows=rows(new.read(n))
                check(actualrows[:len(frozenrows)]==frozenrows and len(actualrows)==len(frozenrows)+1 and actualrows[-1]['name']=='P35IntegratedDiagnostics','Only diagnostic group appended to MissionGroup')
                continue
            check(n in name_set and digest(new.read(n))==h,'Frozen transformed overlay byte equality')
        source_records=0; forests=0; matrices=0; nodes=0
        for stage,sid in SOURCES.items():
            path=Path('D:/Initial D The Arcade Map Ports')/(sid+'.zip')
            check(sha(path)==SOURCE_HASH[stage],'Original archive pin '+stage)
            with zipfile.ZipFile(path) as src:
                source={}
                for member in src.namelist():
                    if member.endswith('/items.level.json'):
                        for i,line in enumerate(src.read(member).splitlines(),1):
                            if line.strip(): source[member+':'+str(i)]=json.loads(line)
                stageledger=[x for x in ledger if x['stage']==stage]
                check(set(source)=={x['source'] for x in stageledger},'All source scene records accounted '+stage)
                source_records+=len(source)
                for entry in stageledger:
                    a=source[entry['source']]; b=byname.get(entry['generated_name'])
                    if entry['disposition']=='Canonical source asset unchanged; rigid scene transform':
                        check(b is not None,'Source transformed instance retained')
                        check(np.allclose(P(a.get('position',[0,0,0]),stage),b['position'],rtol=0,atol=1e-8),'Rigid source position')
                        if 'rotationMatrix' in b:
                            matrices+=1;check(np.allclose(R(stage)@np.array(a.get('rotationMatrix',np.eye(3))).reshape(3,3),np.array(b['rotationMatrix']).reshape(3,3),rtol=0,atol=1e-10),'Rigid source basis')
                        before=canon[entry['generated_name']]
                        check({k:v for k,v in b.items() if k not in {'position','rotationMatrix','nodes'}}=={k:v for k,v in before.items() if k not in {'position','rotationMatrix','nodes'}},'Unchanged source canonical fields scale collision')
                        if a['class']=='DecalRoad':
                            check(len(a['nodes'])==len(b['nodes']),'Complete source AI nodes')
                            for x,y in zip(a['nodes'],b['nodes']):nodes+=1;check(np.allclose(P(x[:3],stage),y[:3],rtol=0,atol=1e-8) and x[3:]==y[3:],'Rigid AI node with width retained')
                    elif a['class']=='TerrainBlock':check(b is None,'Exactly original native terrain inactive with source ledger')
                for file in [x for x in fl if x['stage']==stage]:
                    sourceitems=rows(src.read(file['source'])); dst=rows(new.read(file['canonical_member'])); before=rows(old.read(file['canonical_member']))
                    check(len(sourceitems)==len(dst)==file['count'],'Complete forest placement file')
                    forests+=len(dst)
                    for a,b,c in zip(sourceitems,dst,before):
                        check(np.allclose(P(a['pos'],stage),b['pos'],rtol=0,atol=1e-8),'Independent forest position')
                        check(np.allclose(R(stage)@np.array(a['rotationMatrix']).reshape(3,3),np.array(b['rotationMatrix']).reshape(3,3),rtol=0,atol=1e-10),'Independent forest orientation')
                        check({k:v for k,v in b.items() if k not in {'pos','rotationMatrix'}}=={k:v for k,v in c.items() if k not in {'pos','rotationMatrix'}},'Forest type scale ctxid metadata retained')
        check(source_records==2448,'Combined source count2448');check(forests==69337,'All69337forest placements')
    reg=load(folder/'registry.json'); oldreg=load(ROOT/'build/p31_lod_fix/release01/registry.json'); index={x['canonical_id']:x for x in reg['resources']}
    for a in oldreg['resources']:check(index.get(a['canonical_id'])==a,'Accepted registry continuity')
    result={'schema':'nsjt-p35i-independent-package-review/1','package':str(folder/'not_so_japan_toge.zip'),'package_sha256':sha(folder/'not_so_japan_toge.zip'),'checks':dict(checks),'failures':failures,'verdict':'Passed' if not failures else 'Failed','scene_counts':dict(counts),'source_records':source_records,'forest_placements':forests,'source_basis_comparisons':matrices,'AI_node_comparisons':nodes,'accepted_canonical_payloads_compared':len(lib),'scope':'Actual package offline only. Native matrix convention, rendering, physical contact, material projection and forest-native enumeration remain unverified.'}
    output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n',encoding='utf8')
    print(json.dumps(result))
    if failures:raise SystemExit(1)
if __name__=='__main__':main(sys.argv[1],sys.argv[2])
