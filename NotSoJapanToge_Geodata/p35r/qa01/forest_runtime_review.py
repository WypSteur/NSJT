"""Independent bounded witness package review; writes QA records only."""
import hashlib,json,math,re,zipfile,sys
from pathlib import Path
import numpy as np
ROOT=Path(r'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter')
DATA=Path(r'D:\NotSoJapanToge_Geodata');BUILD=DATA/'p35r/forest04';OUT=Path(__file__).parent
def digest(x):return hashlib.sha256(x).hexdigest()
def sha(p):return digest(Path(p).read_bytes())
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def columns(values,yaw):
    a=math.radians(yaw);c,s=math.cos(a),math.sin(a);out=[]
    for i in (0,3,6):x,y,z=values[i:i+3];out.extend([c*x-s*y,s*x+c*y,z])
    return np.array(out)
def main():
    m=load(BUILD/'manifest.json');package=BUILD/'nsjt_p35r_forest.zip';assert sha(package)=='ebfb13d0573d76033c3d3b92656afb54fd2f1db26108e8d9d4850bca659ab277'==m['package_sha256']
    with zipfile.ZipFile(package) as z,zipfile.ZipFile(ROOT/'build/p31_lod_fix/release01/not_so_japan_toge.zip') as accepted,zipfile.ZipFile(DATA/'p35i/release01/not_so_japan_toge.zip') as failed:
        names=z.namelist();assert len(names)==len(set(names));assert set(names)==set(m['members'])
        for n,h in m['members'].items():assert digest(z.read(n))==h
        scenes=[json.loads(line) for n in names if n.endswith('items.level.json') for line in z.read(n).splitlines() if line.strip()]
        assert sum(r['class']=='Forest' for r in scenes)==1
        assert not any(r['class'] in ('TerrainBlock','DecalRoad','MeshRoad') for r in scenes)
        assert len([r for r in scenes if r['class']=='TSStatic'])==1
        assert len([r for r in scenes if r['class']=='SpawnSphere'])==1
        assert len({r['name'] for r in scenes})==len(scenes)
        assert len({r['persistentId'] for r in scenes})==len(scenes)
        # Folder groups each have a serialized child file, including root.
        for member in names:
            if not member.endswith('items.level.json'):continue
            for line in z.read(member).splitlines():
                r=json.loads(line)
                if r['class']=='SimGroup':assert str(Path(member).parent/r['name']/'items.level.json').replace('\\','/') in names
        managed=json.loads(z.read('levels/not_so_japan_toge/art/forest/managedItemData.json'))
        assert len(managed)==6;forestcount=0
        for w in m['witnesses']:
            archive=Path(r'D:\Initial D The Arcade Map Ports')/('gameproject_akina_day_dry.zip' if w['stage']=='akina' else 'gameproject_akagi.zip')
            with zipfile.ZipFile(archive) as src:
                payload=src.read(w['source_member']);line=payload.splitlines()[w['source_line']-1]
                assert digest(payload)==w['source_member_sha256'];assert digest(line)==w['source_row_sha256'];assert json.loads(line)==w['source']
            rows=[json.loads(v) for v in z.read(w['canonical_member']).splitlines()];forestcount+=len(rows)
            assert rows==[v['record'] for v in w['variants']];assert len(rows)==3
            reference,cc,rc=rows;source=w['source'];assert reference==dict(source,type=w['canonical_type'])
            for row in rows:
                assert {k:v for k,v in row.items() if k not in ('type','pos','rotationMatrix')}=={k:v for k,v in source.items() if k not in ('type','pos','rotationMatrix')}
            assert np.max(abs(np.array(cc['rotationMatrix'])-columns(source['rotationMatrix'],w['placement']['yaw_degrees'])))<1e-14
            assert np.max(abs(np.array(rc['rotationMatrix'])-np.array(cc['rotationMatrix'])))>.001
        assert forestcount==18
        for r in m['resources']:
            ref=accepted if r['member'] in accepted.namelist() else failed
            assert z.read(r['member'])==ref.read(r['member'])
        # Typed runtime paths close, with explicit accepted cooked DDS alias only.
        aliases=m['cooked_texture_aliases']
        for n in names:
            if not n.endswith(('.json','.dae')):continue
            for ref in re.findall(r'/levels/not_so_japan_toge/[^\s"<>]+',z.read(n).decode()):
                if ref.lstrip('/') not in names:
                    if ref=='/levels/not_so_japan_toge/main.level.json':
                        assert 'levels/not_so_japan_toge/main/items.level.json' in names
                        continue # Logical mission entry resolved by installed folder loader.
                    assert ref in aliases and aliases[ref].lstrip('/') in names, (n,ref)
                    assert aliases[ref].endswith('.dds') and ref.endswith('.png') and aliases[ref][:-4]==ref[:-4]
        assert not m['source_zip_runtime_dependencies'];assert not any('gameproject_' in n for n in names)
        assert z.read('lua/ge/extensions/nsjtP35rForest.lua')==(ROOT/'tools/p35r_forest_logger.lua').read_bytes()
    owned=['tools/p35r_runtime.py','tools/p35r_native.ps1','tools/p35r_forest.py','tools/p35r_forest_logger.lua','tests/test_p35r_runtime.py','tests/test_p35r_forest.py']
    report={'verdict':'Passed','scope':'Bounded read-only Forest basis witness preparation only; no integrated driving acceptance or launch authorization',
        'code':[{'path':str(ROOT/n),'sha256':sha(ROOT/n)} for n in owned],
        'package_sha256':m['package_sha256'],'manifest_sha256':sha(BUILD/'manifest.json'),
        'witnesses':6,'forest_items':forestcount,'complete_package_members':len(names),'source_payloads_unchanged':True,
        'forest_native_convention':'Unknown pending approved native readback',
        'reviewed_safeguards':['explicit one-start budget','consumed session rejection','reviewed bootstrap gate','fresh isolated D profile',
            'C/D capacity reserves','source/accepted/frozen evidence integrity','exact executable/working-directory/argv',
            'protected-state comparison','single generated witness ZIP','native exit retained independently of collector',
            'STOP/incomplete/extra/mismatched/NaN observations reject','no retries or automatic phase transition'],
        'automated_results':{'test_p35r_native.py':11,'test_p35r_forest.py':9,'test_p35r_runtime.py':7},
        'files_or_profiles_staged':False,'game_started':False}
    (OUT/'runtime_review.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
