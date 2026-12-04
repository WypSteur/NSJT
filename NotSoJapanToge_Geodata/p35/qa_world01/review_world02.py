"""Independent P35 source-to-overlay check. Evidence only; never stages game."""
import collections,hashlib,json,math,sys,zipfile
from pathlib import Path
import numpy as np
ROOT=Path(r'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter')
sys.path.insert(0,str(ROOT/'tools'))
from p1_geometry import load_scene_records
BASE='levels/not_so_japan_toge/'
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def rows(b):return [json.loads(x) for x in b.splitlines() if x.strip()]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main(directory):
    folder=Path(directory);report=read(folder/'manifest.json');ledger=read(folder/'source_disposition.json');forests=read(folder/'forest_manifest.json')
    placements=read(r'D:\NotSoJapanToge_Geodata\p33\engineering03\haruna_akagi_3_7500_3301\placements.json')
    failures=[];checks=collections.Counter();maxpos=0.;maxrot=0.
    def check(value,label):
        checks[label]+=1
        if not value:failures.append(label)
    def matrix(stage):
        p=placements[stage];a=math.radians(p['yaw_degrees']);c=math.cos(a);s=math.sin(a)
        return np.array([[c,-s,0],[s,c,0],[0,0,1]])
    def position(v,stage):
        p=placements[stage];return matrix(stage)@(np.asarray(v)-[*p['source_anchor_xy_m'],0])+p['translation_xyz_m']
    payload={p.relative_to(folder/'overlay').as_posix():p.read_bytes() for p in (folder/'overlay').rglob('*') if p.is_file()}
    allrows=[r for n,b in payload.items() if n.endswith('items.level.json') for r in rows(b)];byname={r['name']:r for r in allrows}
    check(len(byname)==len(allrows),'Unique scene names');check(len({r['persistentId'] for r in allrows})==len(allrows),'Unique persistent IDs')
    counts=collections.Counter(r['class'] for r in allrows)
    for cls,expected in [('Forest',1),('ForestWindEmitter',1),('LevelInfo',1),('ScatterSky',1),('TimeOfDay',1),('Precipitation',1),('TerrainBlock',0)]:check(counts[cls]==expected,'Single world owner '+cls)
    check(report['selected_route']=='haruna_akagi_3_7500_3301','Only selected route');check(report['runtime_ready'] is False and report['source_representation_adopted'] is False,'Approval gate retained')
    check(not any(r['name'].startswith('p30_') for r in allrows),'No active old viaduct')
    for n,d in report['files'].items():check(hashlib.sha256(payload[n]).hexdigest()==d,'Serialized overlay file hashes')
    with zipfile.ZipFile(report['base_package']) as base:
        canonical={r['name']:r for n in base.namelist() if n.endswith('items.level.json') for r in rows(base.read(n))}
        check(sha(report['base_package'])==report['base_package_sha256'],'Accepted package unchanged')
        for stage,sid in [('akina','gameproject_akina_day_dry'),('akagi','gameproject_akagi')]:
            with zipfile.ZipFile('D:/Initial D The Arcade Map Ports/'+sid+'.zip') as z:
                source={r['_member']+':'+str(r['_line']):r for r in load_scene_records(z)}
                stageledger=[r for r in ledger if r['stage']==stage];check(set(source)=={r['source'] for r in stageledger},'Complete source ledger '+stage)
                for row in stageledger:
                    src=source[row['source']];name=row['generated_name'];dst=byname.get(name)
                    if row['disposition']=='Canonical source asset unchanged; rigid scene transform':
                        check(dst is not None,'Transformed object present')
                        error=float(np.max(np.abs(np.asarray(dst['position'])-position(src.get('position',[0,0,0]),stage))));maxpos=max(maxpos,error);check(error<1e-8,'Rigid source position')
                        if 'rotationMatrix' in dst:
                            e=float(np.max(np.abs(np.asarray(dst['rotationMatrix']).reshape(3,3)-matrix(stage)@np.asarray(src.get('rotationMatrix',np.eye(3))).reshape(3,3))));maxrot=max(maxrot,e);check(e<1e-10,'Rigid source orientation')
                        old=canonical[name]
                        check({k:v for k,v in dst.items() if k not in {'position','rotationMatrix','nodes'}}=={k:v for k,v in old.items() if k not in {'position','rotationMatrix','nodes'}},'Untouched canonical fields/collision/scale')
                        if src['class']=='DecalRoad':
                            check(len(src['nodes'])==len(dst['nodes']),'Complete road nodes')
                            for a,b in zip(src['nodes'],dst['nodes']):check(np.allclose(position(a[:3],stage),b[:3],rtol=0,atol=1e-8) and a[3:]==b[3:],'World-coordinate AI nodes')
                for file in [f for f in forests if f['stage']==stage]:
                    a=rows(z.read(file['source']));b=rows(payload[file['canonical_member']]);old=rows(base.read(file['canonical_member']))
                    check(len(a)==len(b)==file['count'],'Complete forest file '+stage)
                    for src,dst,original in zip(a,b,old):
                        check(np.allclose(position(src['pos'],stage),dst['pos'],rtol=0,atol=1e-8),'Forest source position')
                        check(np.allclose(matrix(stage)@np.asarray(src['rotationMatrix']).reshape(3,3),np.asarray(dst['rotationMatrix']).reshape(3,3),rtol=0,atol=1e-10),'Forest source rotation')
                        check({k:v for k,v in original.items() if k not in {'pos','rotationMatrix'}}=={k:v for k,v in dst.items() if k not in {'pos','rotationMatrix'}},'Forest type/scale/ctxid metadata')
        available=set(base.namelist())|set(payload)
        for r in allrows:
            if r.get('shapeName'):check(r['shapeName'].lstrip('/') in available,'Scene shape closure')
        check(len([n for n in payload if n.endswith('mainLevel.lua')])==1,'One controller override')
        check('require(' not in payload[BASE+'mainLevel.lua'].decode() and 'setDryWetMaterials' not in payload[BASE+'mainLevel.lua'].decode(),'No original controller execution')
    reg=read(folder/'registry.json');oldreg=read(ROOT/'build/p31_lod_fix/release01/registry.json');rmap={r['canonical_id']:r for r in reg['resources']}
    for r in oldreg['resources']:check(rmap.get(r['canonical_id'])==r,'Accepted registry entry exact')
    result={'schema':'nsjt-p35-independent-world-review/1','build':str(folder),'build_manifest_sha256':sha(folder/'manifest.json'),'checks':dict(checks),'total_checks':sum(checks.values()),'failures':failures,'passed':not failures,'maximum_source_position_error_m':maxpos,'maximum_source_basis_error':maxrot,'scope':'Offline source-to-serialized-overlay only; no native rendering/contact/query acceptance','runtime_ready':False}
    target=Path(__file__).parent/(folder.name+'_review02.json')
    with target.open('x',encoding='utf8') as f:json.dump(result,f,indent=2)
    print(json.dumps(result))
    if failures:raise SystemExit(1)
if __name__=='__main__':main(sys.argv[1])
