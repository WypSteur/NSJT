"""Independent offline P3.5R2 protocol tests. All driving/camera data synthetic.

Only this owned ignored directory is written. No profiles, game or staged files.
"""
from pathlib import Path
import sys,json,copy,hashlib,math,subprocess,tempfile,base64
from unittest.mock import patch

ROOT=Path(r'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter')
OUT=Path(__file__).resolve().parent
PROTOCOL=Path(r'D:\NotSoJapanToge_Geodata\p35r2\protocol01')
OLD=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p35ri_runtime01\session_integrated01')
sys.path.insert(0,str(ROOT/'tools'))
import p35r2_contract as cb
import p35r2_collect as col

def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,v):Path(p).write_text(json.dumps(v,indent=2,sort_keys=True,allow_nan=False)+'\n')
def logtext(pairs):return '\n'.join(f'{i+1}.000|I|{col.PRODUCER}| {m}|'+json.dumps(r,allow_nan=False) for i,(m,r) in enumerate(pairs))+'\n'

def fixture(c):
    # Reuse actual frozen world rows and native ray returns, explicitly relabelled
    # into a synthetic *successor-format* fixture. Driving/views are invented
    # only to test collector rejection, never represented as engine evidence.
    raw=(OLD/'runtime/beamng.log').read_text(encoding='utf8')
    old=[json.loads(l.split('P35RI_OBSERVATION|',1)[1]) for l in raw.splitlines() if 'P35RI_OBSERVATION|' in l]
    pairs=[('P35R2_OBSERVATION',copy.deepcopy(r)) for r in old if r['kind'] in ('context','object','material','forest_type','forest_witness')]
    next(r for _,r in pairs if r['kind']=='context')['ground_planes']=0
    independent=read(OUT/'evidence_receipt.json')
    by={e['id']:e for e in independent['expectations']}
    for q in c['ray_queries']:
        e=by[q['id']]
        rows={'physics':e['actual_physics_observation'],**{r['method']:r for r in e['actual_game_observations']}}
        for method in c['ray_methods']:
            row=copy.deepcopy(rows[method]);row['arguments']=cb.method_arguments(q,method)
            if method=='physics':
                p=next(p for p in c['physics_expectations'] if p['id']==q['id'])
                row.update(expected_classification=p['classification'],classification=p['classification'],matched=True)
            pairs.append(('P35R2_OBSERVATION',row))
    for id_ in c['precheck_groups']:
        pairs.append(('P35R2_OBSERVATION',{'kind':'precheck','id':id_,'status':'Passed','passed':True}))
    v={'id':123,'jbeam':c['vehicle_model'],'partConfig':c['vehicle_configuration']}
    pairs.append(('P35R2_OBSERVATION',{'kind':'vehicle','id':'initial','vehicle':v}))
    pairs.append(('P35R2_START_PASSED',{'synthetic_protocol_fixture':True}))
    for i,e in enumerate(c['checkpoints']):
        pairs.append(('P35R2_OBSERVATION',{'kind':'checkpoint','id':e['id'],'position_m':e['position_m'],'vehicle_id':123,'elapsed_s':float(i+1)}))
    images=[]
    for i,e in enumerate(c['views']):
        d=e['forward'];q=[d[2],0,-d[0],1+d[1]];n=math.sqrt(sum(x*x for x in q));q=[x/n for x in q]
        camera={'kind':'camera','id':e['id'],'position_m':e['position_m'],'forward':d,'quaternion':q,'fov_deg':60,
                'source':'core_camera.finalCameraData','applied_frame':100+i*10,'readback_frame':105+i*10,'stable_frames':3}
        pairs.append(('P35R2_OBSERVATION',camera))
        pairs.append(('P35R2_VIEW_READY',{'id':e['id']}))
        path='screenshots/synthetic_'+e['id']+'.png'
        pairs.append(('P35R2_OBSERVATION',{'kind':'camera_image','id':e['id'],'path':path,'job_id':i+1,'phase':'done','result':0,
          'source':'screenshot.getScreenshotJobsSnapshotJson/onScreenshotAllDone','ready_frame':camera['readback_frame'],
          'saved_frame':camera['readback_frame']+1,'bytes':1,'camera':camera}))
        pairs.append(('P35R2_IMAGE_RECORDED',{'id':e['id'],'path':path}))
        images.append({'path':path,'virtual_path':path,'sha256':'a'*64,'bytes':1})
    pairs.extend([('P35R2_OBSERVATION',{'kind':'camera_return','id':'vehicle','action':'Camera only; no vehicle placement'}),
       ('P35R2_OBSERVATION',{'kind':'vehicle','id':'final','vehicle':v}),
       ('P35R2_OBSERVATION',{'kind':'traversal','id':'final','mission_changes':0,'vehicle_changes':0,'large_position_jumps':0,'vehicle_resets':0,
                            'elapsed_s':100,'checkpoints':len(c['checkpoints'])}),
       ('P35R2_CAPTURE_COMPLETE',{'synthetic_protocol_fixture':True})])
    return pairs,images

def run():
    c=read(PROTOCOL/'contract.json');receipt=cb.validate_contract(c)
    independent=read(OUT/'evidence_receipt.json')
    tests=[]
    def check(name,value,detail=None):
        tests.append({'test':name,'passed':bool(value),'detail':detail})
        if not value:raise AssertionError(name)
    for q,e,f,p in zip(c['ray_queries'],independent['expectations'],c['finite_expectations'],c['physics_expectations']):
        check('independent_exact_query_'+q['id'],q['id']==e['id'] and q['start_m']==e['start_m'] and q['end_m']==e['end_m'])
        check('independent_finite_'+q['id'],f['hit']==e['finite']['hit'] and (not f['hit'] or f['height_m']==e['finite']['height_m'] and f['normal']==e['finite']['normal']))
        expected=e['physics'];name='ordinary_finite_match' if expected['classification']=='finite_geometry_match' else expected['classification']
        check('independent_physics_'+q['id'],p['hit']==expected['hit'] and p['distance_m']==expected['distance_m'] and p['classification']==name)
    pairs,images=fixture(c)
    # Receipt validation already run unchanged above. Mutations test real
    # collector logic without rereading/hash-scanning 584MB for every row edit.
    def evaluate(rows,pics=None,exitcode=0):
        with patch.object(col,'validate_contract',return_value=receipt):
            return col.evaluate(logtext(rows),c,exitcode,images if pics is None else pics)
    baseline=evaluate(pairs)
    check('synthetic_complete_protocol_passes_only_automated_scope',baseline['diagnostic_verdict']=='PassedAutomatedEvidence' and baseline['full_acceptance']=='UnknownPendingHumanReview')
    mutations=[]
    def mutate(name,kind,id_,change):
        rows=copy.deepcopy(pairs)
        row=next(r for _,r in rows if r.get('kind')==kind and r.get('id')==id_)
        change(row);mutations.append((name,rows))
    material=c['materials'][0]['id'];forest=c['forest_witnesses'][0]['id']
    plane=next(e['id'] for e in c['objects'] if e.get('basis_reference',{}).get('kind')=='generated_plane')
    mutate('wrong_material_binding','material',material,lambda r:r.update(mapTo='wrong_namespace'))
    mutate('missing_forest_witness','forest_witness',forest,lambda r:r.update(found=False))
    mutate('wrong_forest_basis','forest_witness',forest,lambda r:r['columns'][0].__setitem__(0,r['columns'][0][0]+.1))
    mutate('misoriented_plane','object',plane,lambda r:r['transform']['columns'][0].__setitem__(0,r['transform']['columns'][0][0]+.1))
    mutate('missing_plane','object',plane,lambda r:r.update(found=False))
    def raymut(name,id_,method,change):
        rows=copy.deepcopy(pairs);row=next(r for _,r in rows if r.get('kind')=='ray' and r['id']==id_ and r['method']==method);change(row);mutations.append((name,rows))
    raymut('finite_footprint_false_positive','akina_outside','game_collision',lambda r:r.update(hit=True,point_m=r['end_m'],normal=[0,0,1]))
    raymut('finite_positive_miss','akina_inside','game_render',lambda r:r.update(hit=False))
    raymut('positive_height_wrong','akagi_inside','game_collision',lambda r:r['point_m'].__setitem__(2,r['point_m'][2]+1))
    raymut('positive_normal_wrong','akina_inside','game_render',lambda r:r.update(normal=[1,0,0]))
    raymut('unknown_physics_fifth_z0','zero_above_only','physics',lambda r:r.update(hit=True,distance_m=5))
    raymut('known_physics_disappeared','zero_far_a','physics',lambda r:r.update(hit=False,distance_m=10))
    raymut('reverse_physics_positive','zero_far_a_reverse','physics',lambda r:r.update(hit=True,distance_m=5))
    raymut('physics_nan','akina_inside','physics',lambda r:r.update(status='Unknown',distance_m=None))
    raymut('wrong_query_flags','akina_inside','game_render',lambda r:r['arguments'].update(includeTerrain=True))
    raymut('fake_physics_disposition','akina_inside','physics',lambda r:r.update(classification='observed_z0_query_behavior'))
    raymut('fake_physics_match','zero_far_a','physics',lambda r:r.update(matched=False))
    mutate('bad_native_precheck','precheck','source_world',lambda r:r.update(status='Failed',passed=False))
    for kind in ('object','material','forest_type','forest_witness','ray','precheck','checkpoint','camera','camera_image','traversal'):
        rows=copy.deepcopy(pairs);ix=next(i for i,(_,r) in enumerate(rows) if r.get('kind')==kind);rows.pop(ix);mutations.append(('missing_'+kind,rows))
    rows=copy.deepcopy(pairs);rows[-1]=('P35R2_STOP',{'reason':'actual failure'});mutations.append(('stop_retained',rows))
    rows=copy.deepcopy(pairs);rows.pop();mutations.append(('incomplete_capture',rows))
    for marker in ('P35R2_VIEW_READY','P35R2_IMAGE_RECORDED'):
        rows=copy.deepcopy(pairs);rows.pop(next(i for i,(m,r) in enumerate(rows) if m==marker));mutations.append(('missing_'+marker,rows))
    for name,rows in mutations:
        result=evaluate(rows);check('reject_'+name,result['diagnostic_verdict']=='Failed',result['failures'][:3])
    check('reject_abnormal_native_exit',evaluate(pairs,exitcode=3221225477)['diagnostic_verdict']=='Failed')
    check('reject_missing_screenshots',evaluate(pairs,pics=[])['diagnostic_verdict']=='Failed')
    badimages=copy.deepcopy(images);badimages[0]['bytes']=2
    check('reject_image_file_mismatch',evaluate(pairs,pics=badimages)['diagnostic_verdict']=='Failed')
    # Strict evidence/contract validation is exercised separately with actual
    # derivation, rather than mocked validation above.
    stale=copy.deepcopy(c);stale['evidence_binding']['package_sha256']='0'*64
    try:cb.validate_contract(stale)
    except ValueError:check('reject_stale_contract_binding',True)
    else:check('reject_stale_contract_binding',False)
    try:cb.load_verified_receipt(OUT/'missing_receipt.json')
    except (ValueError,FileNotFoundError):check('reject_missing_or_unreviewed_receipt',True)
    else:check('reject_missing_or_unreviewed_receipt',False)
    with patch.object(col,'validate_contract',return_value=receipt):
        result=col.evaluate((OLD/'runtime/beamng.log').read_text(encoding='utf8'),c,0,[])
    check('historical_stop_not_laundered_into_completed_protocol',result['diagnostic_verdict']=='Failed')
    # Actual collector CLI exercises filesystem evidence and process exit.
    cli=OUT/'cli_tests02';cli.mkdir(exist_ok=False)
    png=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII=')
    pics=cli/'screenshots';pics.mkdir();actualpairs=copy.deepcopy(pairs)
    for row in images:
        name=Path(row['virtual_path']).name;(pics/name).write_bytes(png)
        record=next(r for _,r in actualpairs if r.get('kind')=='camera_image' and Path(r['path']).name==name);record['bytes']=len(png)
    dump(cli/'exit.json',{'ExitCode':0});(cli/'synthetic.log').write_text(logtext(actualpairs))
    def command(log,exit_,contract,dest):
        return [sys.executable,'-B',str(ROOT/'tools/p35r2_collect.py'),'collect','--log',str(log),'--exit',str(exit_),
           '--contract',str(contract),'--evidence-receipt',str(PROTOCOL/'evidence_receipt.json'),'--screenshot-root',str(pics),'--output',str(dest)]
    cases=[('synthetic_complete',cli/'synthetic.log',cli/'exit.json',PROTOCOL/'contract.json',0),
           ('historical_stop',OLD/'runtime/beamng.log',cli/'exit.json',PROTOCOL/'contract.json',1)]
    dump(cli/'crash_exit.json',{'ExitCode':1});cases.append(('abnormal_exit',cli/'synthetic.log',cli/'crash_exit.json',PROTOCOL/'contract.json',1))
    dump(cli/'stale_contract.json',stale);cases.append(('stale_contract',cli/'synthetic.log',cli/'exit.json',cli/'stale_contract.json',2))
    for name,log,exit_,contract,expected in cases:
        p=subprocess.run(command(log,exit_,contract,cli/name),capture_output=True,text=True)
        result=read(cli/name/'result.json');check('actual_cli_'+name,p.returncode==expected,{'exit':p.returncode,'verdict':result['diagnostic_verdict']})
    result={'verdict':'Passed','scope':'Independent offline mutation/CLI QA; synthetic traversal and images are NOT engine evidence',
            'tests':tests,'test_count':len(tests),'code_at_review':[{ 'path':str(ROOT/'tools'/n),'sha256':sha(ROOT/'tools'/n)} for n in ('p35r2_contract.py','p35r2_collect.py')],
            'contract_sha256':sha(PROTOCOL/'contract.json'),'receipt_sha256':sha(PROTOCOL/'evidence_receipt.json'),
            'independent_receipt_sha256':sha(OUT/'evidence_receipt.json')}
    dump(OUT/'collector_review02.json',result);print(json.dumps({'verdict':result['verdict'],'tests':len(tests)}))
if __name__=='__main__':run()
