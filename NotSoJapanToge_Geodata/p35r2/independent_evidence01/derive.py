"""Independent source-evidence expectations for the P3.5R2 successor protocol.
Writes only this new ignored review. Never edits frozen observations/tools.
"""
from pathlib import Path
import json,hashlib,collections,math
import numpy as np
OUT=Path(__file__).resolve().parent
ROOT=Path(r'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter')
OLD=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p35ri_runtime01\session_integrated01')
RAYS=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p35rr_rays01\session_observation01')
DATA=Path(r'D:\NotSoJapanToge_Geodata')
PACKAGE=DATA/'p35r/integrated01/not_so_japan_toge.zip'
RAY_CONTRACT=DATA/'p35r/ray_comparison01/contract.json'
EXE=Path(r'D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe')
SPECIAL={'akina_outside','akina_unrotated_only','zero_far_a','zero_far_b'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def save(name,value):
    p=OUT/name
    if p.exists():raise ValueError('Fresh independent evidence output required')
    p.write_text(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n')
def snapshot(d):return {str(p.relative_to(d)):sha(p) for p in d.rglob('*') if p.is_file()}

def derive():
    old_before=snapshot(OLD);rays_before=snapshot(RAYS)
    if sha(PACKAGE)!='73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d' or PACKAGE.stat().st_size!=584032285:raise ValueError('Exact unchanged world required')
    if sha(RAY_CONTRACT)!='f3e0e349140821cdd095756f7a352aeccfd503bf290514af0a915865581590f5':raise ValueError('Original20query contract changed')
    old_raw=(OLD/'runtime/beamng.log').read_text(encoding='utf8')
    stopped=[json.loads(l.split('P35RI_STOP|',1)[1]) for l in old_raw.splitlines() if 'P35RI_STOP|' in l]
    if len(stopped)!=1 or stopped[0]['frame']!=0:raise ValueError('Historical genuine STOP must remain')
    old_result=read(OLD/'diagnostic_collection/result.json')
    if old_result['diagnostic_verdict']!='Failed' or old_result['native_exit']!=0:raise ValueError('Historical stop outcome changed')
    for id_ in ('akina_outside','akina_unrotated_only'):
        if 'Finite-footprint/control mismatch: '+id_ not in old_result['failures']:raise ValueError('Historical failed assertion missing')
    raw=(RAYS/'runtime/beamng.log').read_text(encoding='utf8')
    observations=[json.loads(l.split('P35RR_OBSERVATION|',1)[1]) for l in raw.splitlines() if 'P35RR_OBSERVATION|' in l]
    comparison=read(RAYS/'ray_comparison.local.json')
    if observations!=comparison['observations'] or comparison['protocol_verdict']!='PassedReadOnlyCapture' or comparison['failures'] or read(RAYS/'exit.local.json')['ExitCode']!=0:
        raise ValueError('Raw/completed native ray evidence mismatch')
    rows=[o for o in observations if o['kind']=='ray'];by={(r['id'],r['method']):r for r in rows}
    if len(rows)!=60 or len(by)!=60:raise ValueError('Exactly60native ray observations required')
    finite_review=read(DATA/'p35r/integrated_stop_geometry02/query_clearance.json');cleared={q['id']:q for q in finite_review}
    expectations=[];max_point_error=0.;finite_differences=[]
    for q in read(RAY_CONTRACT)['queries']:
        id_=q['id'];a=np.asarray(q['start_m']);b=np.asarray(q['end_m']);direction=(b-a)/np.linalg.norm(b-a)
        finite_hit=bool(cleared[id_]['known_finite_colliding_mesh_hits'])
        # Exact source-derived planar/control elevations; observed hit points
        # below validate these values but do not supply the expected value.
        z=(0. if id_.startswith('akina_') else 533.008350025001 if id_.startswith('akagi_') else 100.) if finite_hit else None
        expected_point=[float(a[0]),float(a[1]),z] if finite_hit else None
        native_game=[]
        for method in ('game_collision','game_render'):
            row=by[id_,method]
            if row['hit']!=finite_hit or row['status']!='Observed':raise ValueError('Native finite expectation mismatch')
            if finite_hit:
                e=float(np.linalg.norm(np.asarray(row['point_m'])-expected_point));max_point_error=max(max_point_error,e)
                if e>.002 or row['normal']!=[0,0,1]:raise ValueError('Unexpected actual positive point/normal')
            native_game.append(row)
        p=by[id_,'physics'];classification='observed_z0_query_behavior' if id_ in SPECIAL else 'finite_geometry_match'
        if p['hit']!=finite_hit:finite_differences.append(id_)
        if id_ in SPECIAL:
            if not(p['hit'] and p['distance_m']==5 and a[2]==5 and b[2]==-5):raise ValueError('Changed specific z0 characterization')
        elif p['hit']!=finite_hit:raise ValueError('Unrecognized physics discrepancy')
        expectations.append({'id':id_,'start_m':q['start_m'],'end_m':q['end_m'],'direction':direction.tolist(),'length_m':10.,
          'finite':{'hit':finite_hit,**({'expected_point_m':expected_point,'height_m':z,'normal':[0,0,1]} if finite_hit else {})},
          'physics':{'hit':p['hit'],'distance_m':p['distance_m'],'classification':classification,
                     **({'implied_hit_height_m':float(a[2]-p['distance_m'])} if p['hit'] else {})},
          'actual_game_observations':native_game,'actual_physics_observation':p})
    if set(finite_differences)!=SPECIAL:raise ValueError('Only exact four source-evidence discrepancies allowed')
    files=[PACKAGE,EXE,RAY_CONTRACT,DATA/'p35r/integrated01/diagnostic_contract.json',
       OLD/'runtime/beamng.log',OLD/'exit.local.json',OLD/'diagnostic_collection/result.json',
       RAYS/'runtime/beamng.log',RAYS/'exit.local.json',RAYS/'ray_comparison.local.json',
       DATA/'p35r/integrated_geometry_qa02/result.json',DATA/'p35r/integrated_stop_geometry02/result.json',DATA/'p35r/integrated_stop_geometry02/query_clearance.json',
       DATA/'p35r/ray_native_review01/result.json',DATA/'p35r/forest_verified02/verified_contract.json',
       ROOT/'tools/nsjtP35RRays.lua',Path(__file__)]
    inputs={str(p):{'sha256':sha(p),'bytes':p.stat().st_size} for p in files}
    if sha(EXE)!='e3d05c05332676aa0b90c869b61002e9ab0aaee020a93611715ae7871a4c929a':raise ValueError('Evidence executable identity changed')
    result={'schema':'nsjt-p35r2-independent-native-evidence/1','status':'Verified bounded source-derived interpretation',
      'package_sha256':sha(PACKAGE),'package_bytes':PACKAGE.stat().st_size,'exe_sha256':sha(EXE),'exe_version':'0.40.6.0.312033',
      'historical_integrated':{'native_exit':0,'verdict':'Failed','stop':stopped[0],'historical_failed_finite_physics_queries':['akina_outside','akina_unrotated_only'],
                               'traversal':'Not tested; no retroactive acceptance'},
      'actual_ray_readouts':60,'finite_expectations':20,'finite_positive_count':sum(e['finite']['hit'] for e in expectations),
      'actual_game_geometry_matches':40,'actual_physics_finite_matches':16,'specific_z0_dispositions':sorted(SPECIAL),
      'maximum_observed_positive_point_error_m':max_point_error,'expectations':expectations,'input_hashes':inputs,
      'native_cause_or_global_physical_floor':'Unknown','wheel_contact_friction_and_driving':'Not tested',
      'classification_limit':'Only exact20segments/3methods, unchangedpackage and exactexecutable with reviewed source evidence; arbitraryZ0returns remainunrecognized',
      'new_staging_launch_or_geometry_profile_source_edits':False}
    if snapshot(OLD)!=old_before or snapshot(RAYS)!=rays_before:raise ValueError('Frozen native evidence changed')
    save('evidence_receipt.json',result);save('frozen_evidence_hashes.json',{'old_integrated':old_before,'native_rays':rays_before})
    print(json.dumps({k:v for k,v in result.items() if k not in ('expectations','input_hashes')}))

if __name__=='__main__':derive()
