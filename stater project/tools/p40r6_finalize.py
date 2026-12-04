"""Freeze bounded R6 results without rewriting any historical evidence."""
from pathlib import Path
import argparse,hashlib,json
from p40_context import ROOT,DATA,load,save,sha

PREFIX=(
    '**P4.0R6 bounded offline result (2026-12-04):** Actual sample1822 reconstruction has1332newfacets,'
    'terrain gradients<=1+1e-7 and exact original generated prefix, but complete closure remainsBlocked: '
    '12new unsupported edges(27.198m),153reheighted exterior edges(163.967m),3Tjoints and21unqualified prop crossings. '
    'Coupled root141 planted function/scalar finite caps qualify locally;46standing-shell pairs qualify by finite '
    'sections/source corners. Whole root-rim closure remainsBlocked: clipped05ends unsupported; expanded12finite '
    'cutcell twicearea1.04844e-13m2 is nonzero but below unchanged1e-12export threshold. No complete successor '
    'composition/ZIP,environment regeneration or native proposal.315relatedtestsPassed; independent source/mesh '
    'replays and319prior reference checks retained. Adaptive12 accepted component not reopened; source stages,'
    '69337Forest,OptionBplanes,frozen7.5kmroad and history preserved. Next exact constructions: complete finite '
    'sample omitted-soil domain and shared3Dgenerated rim arrangement. No source/road/stage change,GIS,cleanup,'
    'staging/start,installation change orP5. See P4_0R6_IMPLEMENTATION.md and P4_0R6_VERIFICATION.md. '
    'Earlier statuses remain historical.\n\n'
).encode('utf-8')

def reference():
    return load(DATA/'p40r6/independent01/r5_retention_start01.json')['checks']

def status():
    output=DATA/'p40r6/status_prefix01'
    if output.exists():raise ValueError('R6 status already recorded')
    expected={r['path']:r['expected_sha256']for r in reference()};rows=[];bodies={}
    for path in(ROOT/'AGENTS.md',ROOT/'CURRENT_STATUS.md'):
        raw=path.read_bytes();pin=hashlib.sha256(raw).hexdigest()
        if pin!=expected[str(path)]:raise ValueError('Historical status changed before additive update')
        bodies[path]=raw;rows.append({'path':str(path),'historical_body_sha256':pin,'historical_body_bytes':len(raw),
            'prefix_bytes':len(PREFIX),'prefix_sha256':hashlib.sha256(PREFIX).hexdigest()})
    output.mkdir(parents=True);save(output/'receipt.json',{'schema':'nsjt-r6-additive-status-prefix/1','files':rows})
    for path,raw in bodies.items():path.write_bytes(PREFIX+raw)
    return {'status_prefixes':len(rows),'historical_bodies_rewritten':False}

def freeze(output):
    output=Path(output)
    if output.exists():raise ValueError('Fresh R6 final receipt required')
    prefix={r['path']:r for r in load(DATA/'p40r6/status_prefix01/receipt.json')['files']};checks=[]
    for row in reference():
        path=Path(row['path']);expected=row['expected_sha256'];actual=sha(path);kind='Whole retained reference exact';passed=actual==expected
        if not passed and str(path)in prefix:
            p=prefix[str(path)];raw=path.read_bytes();front=raw[:p['prefix_bytes']];body=raw[p['prefix_bytes']:]
            passed=(hashlib.sha256(body).hexdigest()==expected and len(body)==p['historical_body_bytes']
                and hashlib.sha256(front).hexdigest()==p['prefix_sha256'])
            kind='Historical R5 status body exact; R6 prefix separately recorded'
        if not passed:raise ValueError('Retained source/history mismatch: '+str(path))
        checks.append({'path':str(path),'expected_historical_sha256':expected,'actual_current_sha256':actual,'kind':kind,'passed':passed})
    test=load(DATA/'p40r6/tests_final01/result.json')
    if test['exit_code']!=0:raise ValueError('Final related tests failed')
    for key in('tool_pins','test_pins'):
        for path,pin in test[key].items():
            if sha(ROOT/path)!=pin:raise ValueError('Tested implementation changed: '+path)
    world=DATA/'p35r/integrated01/not_so_japan_toge.zip'
    if sha(world)!='73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d':raise ValueError('Frozen world changed')
    r6=DATA/'p40r6';files=[*ROOT.glob('P4_0R6_*.md'),*ROOT.glob('tools/p40r6_*.py'),*ROOT.glob('tests/test_p40r6_*.py'),
        *[p for p in r6.rglob('*')if p.is_file()and output not in p.parents and '__pycache__'not in p.parts]]
    result={'schema':'nsjt-p40r6-final-bounded-offline-receipt/1','retained_checks':checks,
        'frozen_world':{'path':str(world),'sha256':sha(world)},'files':{str(p):sha(p)for p in sorted(set(files))},
        'tests':{'passed':315,'r6_tests_included':30,'log_sha256':test['log_sha256'],'result_sha256':sha(DATA/'p40r6/tests_final01/result.json')},
        'independent_scope_sha256':sha(r6/'independent01/final_scope_review02.json'),
        'observed_last_construction':{'path':str(r6/'joint12'),'result':'Rejected by unchanged export minimum-area/nondegeneracy contract',
            'reported_input_face':555175,'nonzero_twice_area_m2':1.04843954950927e-13,'export_threshold_m2':1e-12,
            'complete_geometry_exported':False,'evidence':str(r6/'independent01/joint12_guard_witness02.json')},
        'execution_history_limits':['joint06 ran across a code edit; its end-time code hash is not an execution binding',
            'joint01 serialization failure and rejected joint/sample attempts remain historical; no missing success report fabricated',
            'interfaces09 empty failed dependent attempt retained; never reused'],
        'runtime_readiness':'Blocked','whole_world_qualified':False,'complete_zip_created':False,'environment_rebuilt':False,
        'native_proposal_created':False,'staging':False,'native_start':False,'cleanup':False,'P5_started':False,
        'mandatory_blockers':['sample1822 complete finite omitted-soil domain/boundary, T joints and actual raised-prop contacts',
            'root141 expanded finite3D generated rim arrangement/export and endclosure',
            'actual final composed ownership/clearance/accuracy/coverage, generated environment and deterministic registry/resource compilation await qualified soil']}
    output.mkdir(parents=True);save(output/'receipt.json',result)
    return {'retained_checks':len(checks),'snapshot_files':len(result['files']),'tests_passed':315,'runtime_readiness':'Blocked'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--status',action='store_true');p.add_argument('--output');a=p.parse_args()
    if not a.status and not a.output:p.error('--output required for freeze')
    print(json.dumps(status()if a.status else freeze(a.output)))
