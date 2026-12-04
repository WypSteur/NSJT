"""Independent P3.5R2 evidence contract. No prior execution-module imports.

Only frozen files are read. A receipt is recomputed from the raw native rays,
not from a caller's Passed flag or current contract expectations.
"""
import argparse,copy,hashlib,json,math,re
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
DATA=Path(r'D:\NotSoJapanToge_Geodata')
OUT=DATA/'p35r2/protocol01'
SCHEMA='nsjt-p35r2-integrated-contract/1'
RECEIPT_SCHEMA='nsjt-p35r2-evidence-receipt/1'
MISSION='/levels/not_so_japan_toge/main.level.json'
METHODS=['physics','game_collision','game_render']
Z0_IDS={'akina_outside','akina_unrotated_only','zero_far_a','zero_far_b'}
PACKAGE=DATA/'p35r/integrated01/not_so_japan_toge.zip'
EXE=Path(r'D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe')
SOURCE_CONTRACT=DATA/'p35r/integrated01/diagnostic_contract.json'
RAY_CONTRACT=DATA/'p35r/ray_comparison01/contract.json'
NATIVE=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p35rr_rays01\session_observation01')
STOP_LOG=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p35ri_runtime01\session_integrated01\runtime\beamng.log')
ANCHORS={
 PACKAGE:'73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d',
 EXE:'e3d05c05332676aa0b90c869b61002e9ab0aaee020a93611715ae7871a4c929a',
 SOURCE_CONTRACT:'6defe13efcdd07bbc6451a94530b13fd770c62b10c4ca618b086ac8caf0f1b69',
 RAY_CONTRACT:'f3e0e349140821cdd095756f7a352aeccfd503bf290514af0a915865581590f5',
 NATIVE/'runtime/beamng.log':'40f566edac1b1adf2e4ec3d03bb740411c60207e90eae96c121d4f0866731cd5',
 NATIVE/'exit.local.json':'a5c740cc0e4a950666af71a1890cc427c599a6642802420c582b71c9608042a1',
 NATIVE/'closure.local.json':'b8cf99bc4de41a43bd2087a6730be1907619c3a7857dd0a3d17273fcae8757d1',
 DATA/'p35r/integrated_geometry_qa02/result.json':'07e44d75d8bed1d4298c801d1225235c4e5bf24c704d0c3a73447264cbbc9205',
 DATA/'p35r/integrated_stop_geometry02/result.json':'a9490060a573b553e7f8c85efda52fca44a67a9d50bd96e120a167664d867916',
 DATA/'p35r/integrated_stop_geometry02/query_clearance.json':'1ac602a37b939cb1a353c85cd460d18f70224672d484ff01decd49a1b54f1f62',
 DATA/'p35r/forest_verified02/verified_contract.json':'8d9a31656bfa54cdc5259b988e15f4d5c936061727451673a418a8ec613963c8',
 DATA/'p35r/ray_native_review01/result.json':'5536c89760c54a60dc2742537f3c8f0b05342087608179a72d010f8b6b279401',
 Path(r'D:\NotSoJapanToge_RuntimeEvidence\p35rr_rays01\review_observation01\review.local.json'):'4db34b6ac839fafb32be2a1b1127f4bfd2342388e32003a653db4a33d252c86d',
 STOP_LOG:'37f96bd281666a5e62bfb325ce248e902d22ecd70923a82fc1e202dbe335062a',
}
WORLD_KEYS=('objects','materials','forest_types','forest_witnesses','views','checkpoints','vehicle_model','vehicle_configuration','static_forest_placements')

def load(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def bytes_json(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()+b'\n'
def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def finite(v):return type(v) in (int,float) and math.isfinite(v)
def vector(v,n=3):return isinstance(v,list) and len(v)==n and all(finite(x) for x in v)
def close(a,b,tol):return isinstance(b,list) and vector(a,len(b)) and vector(b,len(b)) and max((abs(x-y) for x,y in zip(a,b)),default=0)<=tol
def source_columns(source,yaw):
    if not vector(source,9) or not finite(yaw):raise ValueError('Finite original native basis/yaw required')
    a=math.radians(yaw);c,s=math.cos(a),math.sin(a)
    return [[c*x-s*y,s*x+c*y,z] for x,y,z in (source[i:i+3] for i in (0,3,6))]
def expected_basis(row):
    p=row.get('basis_reference',{})
    if p.get('kind') not in ('source_scene','generated_plane') or not isinstance(p.get('source_ref'),str) or not p['source_ref']:raise ValueError('Source-qualified native basis required')
    expected=source_columns(p.get('source_rotationMatrix'),p.get('stage_yaw_degrees'))
    if not isinstance(row.get('expected_columns'),list) or len(row['expected_columns'])!=3 or not all(close(row['expected_columns'][i],expected[i],1e-12) for i in range(3)):raise ValueError('Independent source/native basis mismatch')
    if 'rotationMatrix' in row and not close(row['rotationMatrix'],[v for col in expected for v in col],1e-12):raise ValueError('Wrong native column serialization')
    return expected

def parse_frozen(text):
    pattern=re.compile(r'^\s*\d+(?:\.\d+)?\|[DIWE]\|GELua\.nsjtP35RRays\.P35RR\|\s*(P35RR_[A-Z_]+)\|(.*)$')
    return [(m[1],json.loads(m[2])) for line in text.splitlines() if (m:=pattern.fullmatch(line))]

def method_arguments(q,method):
    if method=='physics':return {'api':'castRayStatic','direction':[(b-a)/10 for a,b in zip(q['start_m'],q['end_m'])],'max_distance_m':10}
    if method in ('game_collision','game_render'):return {'api':'castRay','includeTerrain':False,'renderGeometry':method=='game_render'}
    raise ValueError('Unrecognized ray method')

def ray_failure(row,q,expectation,method,require_arguments=True):
    if row.get('status')!='Observed' or type(row.get('hit')) is not bool:return 'Native ray unavailable/malformed'
    if row.get('id')!=q['id'] or row.get('method')!=method or not close(row.get('start_m'),q['start_m'],1e-8) or not close(row.get('end_m'),q['end_m'],1e-8):return 'Changed ray identity/segment'
    if require_arguments and row.get('arguments')!=method_arguments(q,method):return 'Changed query API/arguments'
    if row['hit'] is not expectation['hit']:return 'Unexpected hit/no-hit'
    if method=='physics':
        d=row.get('distance_m')
        if not finite(d) or not 0<=d<=10.001 or row['hit']!=(d<9.999):return 'Invalid physics distance/hit'
        if abs(d-expectation['distance_m'])>.03:return 'Changed evidence-derived physics distance'
        if row['hit']:
            point=[a+(b-a)*(d/10) for a,b in zip(q['start_m'],q['end_m'])]
            if abs(point[2]-expectation['height_m'])>.03:return 'Changed inferred physics hit elevation'
        return None
    if row['hit']:
        point=row.get('point_m');normal=row.get('normal')
        if not vector(point) or not vector(normal) or not close(normal,expectation['normal'],.003):return 'Invalid/wrong native hit point/normal'
        expected=[q['start_m'][0],q['start_m'][1],expectation['height_m']]
        if not close(point,expected,.03):return 'Native finite hit at wrong coordinates/elevation'
        direction=[(b-a)/10 for a,b in zip(q['start_m'],q['end_m'])]
        along=sum((v-a)*d for v,a,d in zip(point,q['start_m'],direction))
        if not -.03<=along<=10.03 or math.dist(point,[a+along*d for a,d in zip(q['start_m'],direction)])>.03:return 'Native hit outside bounded query'
    return None

def make_receipt():
    for path,digest in ANCHORS.items():
        if sha(path)!=digest:raise ValueError('Stale/substituted evidence anchor: '+str(path))
    if type(load(NATIVE/'exit.local.json').get('ExitCode')) is not int or load(NATIVE/'exit.local.json')['ExitCode']!=0:raise ValueError('Reference native exit abnormal')
    closure=load(NATIVE/'closure.local.json')
    if closure.get('Failure') or closure.get('CollectionErrors') or closure.get('TestFailures'):raise ValueError('Reference closure incomplete/failed')
    source=load(SOURCE_CONTRACT);ray=load(RAY_CONTRACT)
    if source.get('source_package_sha256')!=ANCHORS[PACKAGE] or ray.get('package_sha256')!=ANCHORS[PACKAGE]:raise ValueError('Evidence package mismatch')
    for o in source['objects']:
        if 'rotationMatrix' in o:expected_basis(o)
    if len(source['objects'])!=2410 or len(source['materials'])!=134 or len(source['forest_types'])!=35 or len(source['forest_witnesses'])!=6 or source['static_forest_placements']!=69337:raise ValueError('Source/world coverage mismatch')
    queries=ray['queries']
    if len(queries)!=20 or len({q['id'] for q in queries})!=20 or ray['methods']!=METHODS:raise ValueError('Twenty exact three-method controls required')
    clearance=load(DATA/'p35r/integrated_stop_geometry02/query_clearance.json');byclear={q['id']:q for q in clearance}
    original={q['id']:q for q in source['probes']};finite_expectations=[]
    for q in queries:
        if not vector(q['start_m']) or not vector(q['end_m']) or abs(math.dist(q['start_m'],q['end_m'])-10)>1e-9:raise ValueError('Unbounded reference segment')
        if q['id'] in original:
            old=original[q['id']]
            if q['start_m']!=old['start_m'] or q['end_m']!=old['start_m'][:2]+[old['start_m'][2]-old['length_m']]:raise ValueError('Original control changed')
            e={'id':q['id'],'hit':old['expected_hit']}
            if e['hit']:e.update(height_m=old['height_m'],normal=[0,0,1])
        else:
            proof=byclear.get(q['id'])
            if not proof or proof['start_m']!=q['start_m'] or proof['end_m']!=q['end_m'] or proof['known_finite_any_authored_mesh_hits'] or proof['known_finite_colliding_mesh_hits'] or proof['forest_bound_candidates']:raise ValueError('New negative control lacks independent finite isolation')
            e={'id':q['id'],'hit':False}
        finite_expectations.append(e)
    pairs=parse_frozen((NATIVE/'runtime/beamng.log').read_text(errors='replace'))
    if not pairs or pairs[0][0]!='P35RR_BEGIN' or pairs[-1][0]!='P35RR_CAPTURE_COMPLETE' or sum(m=='P35RR_BEGIN' for m,_ in pairs)!=1 or sum(m=='P35RR_CAPTURE_COMPLETE' for m,_ in pairs)!=1 or any(m not in ('P35RR_BEGIN','P35RR_OBSERVATION','P35RR_CAPTURE_COMPLETE') for m,_ in pairs):raise ValueError('Frozen ray capture incomplete/STOP')
    if pairs[0][1].get('schema')!='nsjt-p35rr-ray-comparison/1' or pairs[0][1].get('read_only') is not True or pairs[-1][1].get('queries')!=20 or pairs[-1][1].get('methods')!=3:raise ValueError('Frozen capture schema/count changed')
    rows=[r for m,r in pairs if m=='P35RR_OBSERVATION'];contexts=[r for r in rows if r.get('kind')=='context']
    if len(contexts)!=1 or contexts[0].get('mission')!=MISSION or contexts[0].get('forest_managers')!=1 or contexts[0].get('terrain_blocks')!=0:raise ValueError('Frozen native context changed')
    rays=[r for r in rows if r.get('kind')=='ray']
    if [(r['id'],r['method']) for r in rays]!=[(q['id'],m) for q in queries for m in METHODS]:raise ValueError('Raw native sixty-ray sequence changed')
    physics=[];differences=[]
    for q,e in zip(queries,finite_expectations):
        actual={r['method']:r for r in rays if r['id']==q['id']}
        for method in METHODS[1:]:
            error=ray_failure(actual[method],q,e,method,False)
            if error:raise ValueError('Native finite geometry evidence mismatch: '+q['id']+': '+error)
        r=actual['physics'];hit=r.get('hit');d=r.get('distance_m')
        if type(hit) is not bool or not finite(d) or not 0<=d<=10.001 or hit!=(d<9.999):raise ValueError('Malformed raw physics observation')
        entry={'id':q['id'],'hit':hit,'distance_m':d,'classification':'ordinary_finite_match'}
        if hit:entry['height_m']=q['start_m'][2]+(q['end_m'][2]-q['start_m'][2])*(d/10)
        if hit!=e['hit']:
            if q['id'] not in Z0_IDS or e['hit'] or not hit or q['start_m'][2]!=5 or q['end_m'][2]!=-5 or abs(entry['height_m'])>1e-8:raise ValueError('Unrecognized physics discrepancy')
            entry['classification']='observed_z0_query_behavior';differences.append(q['id'])
        elif hit and abs(entry['height_m']-e['height_m'])>.03:raise ValueError('Ordinary finite physics height mismatch')
        error=ray_failure(r,q,entry,'physics',False)
        if error:raise ValueError('Raw physics reference invalid: '+error)
        physics.append(entry)
    if set(differences)!=Z0_IDS or len(differences)!=4:raise ValueError('Exact four-query observed pattern required')
    stopped=STOP_LOG.read_text(errors='replace')
    if not re.search(r'\|GELua\.nsjtP35RIntegrated\.P35RI\|\s*P35RI_STOP\|',stopped) or 'P35RI_CAPTURE_COMPLETE|' in stopped:raise ValueError('Historical STOP must remain stopped')
    return {'schema':RECEIPT_SCHEMA,'producer_code_sha256':sha(Path(__file__)),
      'anchors':[{'path':str(p),'sha256':h} for p,h in ANCHORS.items()],
      'package_sha256':ANCHORS[PACKAGE],'executable_sha256':ANCHORS[EXE],
      'native_log_sha256':ANCHORS[NATIVE/'runtime/beamng.log'],
      'finite_expectations':finite_expectations,'physics_expectations':physics,
      'observed_z0_query_ids':sorted(differences),'native_ray_records':60,
      'historical_integrated_STOP_retained':True,'historical_driving_acceptance':'Not tested',
      'causation':'Unknown; bounded direction-dependent query behavior, not proof of physical floor or wheel contact'}

def load_verified_receipt(path=None):
    path=Path(path or OUT/'evidence_receipt.json')
    if path.resolve()!=(OUT/'evidence_receipt.json').resolve():raise ValueError('Exact versioned receipt path required')
    actual=load(path);expected=make_receipt()
    if actual!=expected:raise ValueError('Stale/substituted evidence receipt')
    return actual

def make_contract(receipt):
    source=load(SOURCE_CONTRACT);ray=load(RAY_CONTRACT)
    c={key:copy.deepcopy(source[key]) for key in WORLD_KEYS}
    c.update(schema=SCHEMA,mission=MISSION,ray_queries=ray['queries'],ray_methods=METHODS,
      finite_expectations=receipt['finite_expectations'],physics_expectations=receipt['physics_expectations'],
      evidence_binding={'receipt_sha256':hashlib.sha256(bytes_json(receipt)).hexdigest(),
        'package_sha256':receipt['package_sha256'],'executable_sha256':receipt['executable_sha256'],'native_log_sha256':receipt['native_log_sha256']},
      precheck_groups=['source_world','finite_geometry','physics_pattern'],
      physical_acceptance='Unknown pending human uninterrupted crossing; rays do not establish wheel support')
    return c

def validate_contract(c,receipt_path=None):
    receipt=load_verified_receipt(receipt_path)
    if c!=make_contract(receipt):raise ValueError('Contract differs from independently evidence-derived source/world/ray expectations')
    return receipt

def build(output=OUT):
    output=Path(output)
    if output.resolve()!=OUT.resolve() or output.exists():raise ValueError('Fresh exact versioned protocol output required')
    receipt=make_receipt();contract=make_contract(receipt);output.mkdir(parents=True)
    (output/'evidence_receipt.json').write_bytes(bytes_json(receipt));(output/'contract.json').write_bytes(bytes_json(contract))
    return {'contract':str(output/'contract.json'),'evidence_receipt':str(output/'evidence_receipt.json'),
      'contract_sha256':sha(output/'contract.json'),'evidence_receipt_sha256':sha(output/'evidence_receipt.json'),
      'package_sha256':receipt['package_sha256'],'executable_sha256':receipt['executable_sha256'],'staged_or_launched':False}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=['build','verify']);a=p.parse_args()
    print(json.dumps(build() if a.command=='build' else load_verified_receipt()))
