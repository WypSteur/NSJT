"""Read-only independent artifact review. Only writes this QA directory."""
import json, math, hashlib, zipfile
from pathlib import Path
import numpy as np

ROOT=Path(r'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter')
DATA=Path(r'D:\NotSoJapanToge_Geodata')
OUT=Path(__file__).parent
def load(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def records(z):
    return {n+':'+str(i):json.loads(line) for n in z.namelist() if n.lower().endswith('items.level.json')
            for i,line in enumerate(z.read(n).decode('utf-8-sig').splitlines(),1) if line.strip()}
def named(z):return {r['name']:r for r in records(z).values()}
def rotate(v,p):
    x,y,z=v;a=math.radians(p['yaw_degrees']);c,s=math.cos(a),math.sin(a)
    return np.array([c*x-s*y,s*x+c*y,z])
def point(v,p):
    anchor=np.array([*p.get('source_anchor_xy_m',[0,0]),0.])
    return rotate(np.asarray(v)-anchor,p)+p['translation_xyz_m']
def intended_columns(serialized,p):return np.array([rotate(serialized[i:i+3],p) for i in (0,3,6)])

def main():
    scene=DATA/'p35r/scene02';manifest=load(scene/'manifest.json');ledger=load(scene/'source_disposition.json')
    frozen_ledger=load(DATA/'p35i/release01/source_disposition.json')
    assert len(ledger)==len(frozen_ledger)==2448
    for now,before in zip(ledger,frozen_ledger):
        assert (now['stage'],now['source'],now['generated_name'],now['class'])==(before['stage'],before['source'],before['generated_name'],before['class'])
        restored=dict(now)
        if 'failed_release_effective_position' in restored:
            restored['effective_position']=restored.pop('failed_release_effective_position')
            restored['effective_rotation']=restored.pop('failed_release_effective_rotation')
            restored.pop('transform_contract')
        restored.pop('generated_orientation_contract',None);restored.pop('corrected_planar_scene',None)
        assert restored==before
    observed=load(r'D:\NotSoJapanToge_RuntimeEvidence\p35i_runtime01\session_integrated01\diagnostic_collection\result.json')['observations']
    native={r['id']:r for r in observed if r.get('kind')=='object'}
    witness=load(r'D:\NotSoJapanToge_RuntimeEvidence\p34_terrain02\recovery_diagnostic01\observations.local.json')
    defaults={}
    for r in witness:
        if r.get('kind')!='default_witness':continue
        d=defaults.setdefault(r['class'],{})
        if 'position' in r['sourceOmitted']:
            assert r['transform']['position']==[0,0,0];d['position']=[0,0,0]
        if 'rotationMatrix' in r['sourceOmitted']:
            assert r['transform']['columns'][:3]==np.eye(3).tolist();d['rotationMatrix']=np.eye(3).ravel().tolist()
    src={}
    for stage,label in [('akina','gameproject_akina_day_dry'),('akagi','gameproject_akagi')]:
        with zipfile.ZipFile(Path(r'D:\Initial D The Arcade Map Ports')/(label+'.zip')) as z:src[stage]=records(z)
    old_path=DATA/'p35i/release01/not_so_japan_toge.zip'
    with zipfile.ZipFile(old_path) as old,zipfile.ZipFile(ROOT/'build/p31_lod_fix/release01/not_so_japan_toge.zip') as accepted:
        oldrows=named(old);canonical=named(accepted);rows=dict(oldrows)
        for member,expected_sha in manifest['files'].items():
            path=scene/'overlay'/member;assert sha(path)==expected_sha
            if member.endswith('items.level.json'):
                rows.update({r['name']:r for r in map(json.loads,path.read_text().splitlines())})
        counts={};native_match=0;old_rejected=0;max_scene_error=0.;max_native_error=0.;omission_count=0
        for e in ledger:
            if e.get('effective_position') is None:continue
            s=src[e['stage']][e['source']];r=rows[e['generated_name']];base=canonical[e['generated_name']]
            p=manifest['stage_placements'][e['stage']];counts[s['class']]=counts.get(s['class'],0)+1
            mutable={'position','rotationMatrix','nodes'}
            assert {k:v for k,v in r.items() if k not in mutable}=={k:v for k,v in base.items() if k not in mutable}
            assert r.get('scale')==base.get('scale')
            position=s.get('position',defaults.get(s['class'],{}).get('position'));assert position is not None
            assert np.max(abs(np.asarray(r['position'])-point(position,p)))<1e-10
            rot=s.get('rotationMatrix',defaults.get(s['class'],{}).get('rotationMatrix'))
            if rot is not None:
                expected=intended_columns(rot,p);actual=np.array(r['rotationMatrix']).reshape(3,3)
                err=np.max(abs(actual-expected));max_scene_error=max(max_scene_error,float(err));assert err<1e-14
                previous=np.array(oldrows[r['name']]['rotationMatrix']).reshape(3,3)
                old_rejected+=bool(np.max(abs(previous-expected))>2e-5)
                n=native.get(r['name'])
                if n and n.get('transform') and 'columns' in n['transform']:
                    native_error=np.max(abs(np.array(n['transform']['columns'][:3])-previous))
                    max_native_error=max(max_native_error,float(native_error));assert native_error<2e-5;native_match+=1
            else:assert 'rotationMatrix' not in r;omission_count+=1
            if s['class']=='DecalRoad':
                expect=[[*point(v[:3],p),*v[3:]] for v in s['nodes']]
                assert np.max(abs(np.array(r['nodes'])-expect))<1e-10
        planes={}
        import xml.etree.ElementTree as ET
        ns={'c':'http://www.collada.org/2005/11/COLLADASchema'}
        for stage,claim in load(scene/'planes.json').items():
            row=rows[claim['corrected_scene']['name']];terrain=next(r for r in src[stage].values() if r['class']=='TerrainBlock')
            payload=old.read(row['shapeName'].lstrip('/'));root=ET.fromstring(payload)
            arrays=root.findall('./c:library_geometries/c:geometry/c:mesh/c:source/c:float_array',ns)
            positions=np.fromstring(arrays[0].text,sep=' ').reshape(-1,3);assert len(positions)==4
            source_corners=np.array([[0,0,0],[3584,0,0],[3584,3584,0],[0,3584,0]],float)
            authored=np.array(terrain['rotationMatrix']).reshape(3,3)
            assert np.array_equal(positions,source_corners@authored)
            expected=np.array([point(v@authored+terrain['position'],manifest['stage_placements'][stage]) for v in source_corners])
            effective=positions@np.array(row['rotationMatrix']).reshape(3,3)+row['position']
            previous=positions@np.array(oldrows[row['name']]['rotationMatrix']).reshape(3,3)+oldrows[row['name']]['position']
            error=float(np.max(np.linalg.norm(effective-expected,axis=1)));assert error<1e-9
            planes[stage]={'corners_error_m':error,'old_max_displacement_m':float(np.max(np.linalg.norm(previous-expected,axis=1))),
                           'shape_payload_sha256':hashlib.sha256(payload).hexdigest()}
        for n in old.namelist():
            if n.endswith(('.dae','.dds','.forest4.json','.materials.json')):assert n not in manifest['files']
    report={'verdict':'Passed within scene-only offline scope','counts':counts,'scene_record_count':sum(counts.values()),
            'native_captured_matrix_matches':native_match,'old_transform_rejections':old_rejected,
            'max_scene_matrix_error':max_scene_error,'max_native_chunk_error':max_native_error,
            'orientation_omissions_preserved':omission_count,'planes':planes,
            'source_disposition_coverage':2448,'disposition_history_retained':True,
            'canonical_nontransform_fields_and_scale_preserved':True,'asset_payloads_not_reemitted':True,
            'forest_native_orientation':'Unknown','integrated_driving_readiness':'Blocked',
            'code':[{'path':str(ROOT/'tools'/n),'sha256':sha(ROOT/'tools'/n)} for n in ['p35r_native.py','p35r_verify.py','p35r_compile.py']]}
    (OUT/'scene_review02.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()

