"""Actual runtime collector/conditional gate branches in an owned synthetic sandbox.
No native wrapper approval, game launch or real runtime profile/staging occurs.
Only frozen native context/source/ray logs are reused; vehicle/cameras/images synthetic.
"""
from pathlib import Path
import json,copy,sys,base64
from unittest.mock import patch
from run_independent import ROOT,OUT,old,fixture
sys.path.insert(0,str(ROOT/'tools'))
import p35r2_runtime as r
import p35r2_contract as cb
checks=[]
def check(name,value,detail=None):
    checks.append(dict(test=name,passed=bool(value),detail=detail))
    if not value:raise AssertionError((name,detail))
def dump(path,data):r.dump(path,data)
c=cb.load(cb.OUT/'contract.json');pairs,images=fixture(c)
png=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII=')
for _,row in pairs:
    if row.get('kind')=='camera_image':row['bytes']=len(png)
base=r.read_runtime_log(Path(r'D:\NotSoJapanToge_RuntimeEvidence\p31s_runtime01\session_crossing01\runtime\beamng.log'))
for label,exitcode,variant in [('complete',0,'good'),('wrong_forest',0,'forest'),('no_motion',0,'motion'),('incomplete',0,'incomplete'),('native_crash',1,'good'),('collection_error',0,'error')]:
    root=OUT/('runtime_'+label);root.mkdir()
    active=root/'synthetic_active';session=root/'session_integrated01';session.mkdir()
    mods=active/'current/mods';mods.mkdir(parents=True)
    dump(mods/'db.json',{'mods':{'synthetic_world':{'active':True}}})
    dump(session/'exit.local.json',{'ExitCode':exitcode})
    for n in ('protected_before.local.json','protected_after.local.json'):dump(session/n,{'files':[]})
    runtime=session/'runtime';runtime.mkdir()
    rows=copy.deepcopy(pairs)
    if variant=='forest':next(row for _,row in rows if row.get('kind')=='forest_witness')['columns'][0][0]+=.1
    if variant=='motion':rows=[p for p in rows if not(p[1].get('kind')=='vehicle' and p[1].get('id')=='sample')]
    if variant=='incomplete':rows.pop()
    text=base.replace(r'D:\NotSoJapanToge_Runtime\connector01\current',str(active/'current'))+'\n'+old.logtext(rows)
    (runtime/'beamng.log').write_text(text,encoding='utf8')
    p={'sessions':{'Integrated':str(session)},'effective_userpath':str(active/'current'),'allowed_identical_byte_ini':'none','python_executable':sys.executable}
    dummy=mods/'not_so_japan_toge.zip';dummy.write_bytes(b'SYNTHETIC-NOT-A-GAME-PACKAGE')
    for key,path in [('package',dummy),('logger',ROOT/'tools/nsjtP35R2Integrated.lua'),('contract',cb.OUT/'contract.json')]:
        p[key]={'path':str(path),'destination':str(path),'sha256':r.sha(path)}
    shots=active/'current/screenshots';shots.mkdir()
    for image in images:(shots/Path(image['virtual_path']).name).write_bytes(png)
    plan=root/'plan.local.json';dump(plan,p)
    receipt=root/'missing_receipt.json' if variant=='error' else cb.OUT/'evidence_receipt.json'
    with patch.object(r,'PLAN',plan.resolve()),patch.object(r,'PROFILE',active),patch.object(r,'scope'),patch.object(r,'RECEIPT',receipt):
        result=r.collect(plan,'Integrated')
    diagnostic=cb.load(session/'diagnostic_collection/result.json');process=cb.load(session/'diagnostic_collector_process.local.json')
    check(label+'_runtime_disposition',not result['test_failures'] if label=='complete' else bool(result['test_failures']),result)
    check(label+'_preserve_actual_exit',result['native_exit_code']==exitcode and cb.load(session/'exit.local.json')['ExitCode']==exitcode)
    check(label+'_actual_collector_process',process['exit_code']==(0 if label=='complete' else 2 if variant=='error' else 1),process)
    check(label+'_no_physical_acceptance',diagnostic.get('full_acceptance')!='Passed' and diagnostic.get('planar_wheel_contact')!='Passed')
# Actual conditional Bootstrap evidence and approval validation, no launch or scope mutation.
root=OUT/'gate_sandbox';root.mkdir();active=root/'synthetic_active';current=active/'current';current.mkdir(parents=True)
bs=root/'bootstrap';(bs/'runtime').mkdir(parents=True)
text=r.read_runtime_log(Path(r'D:\NotSoJapanToge_RuntimeEvidence\p34_terrain02\session_bootstrap01\runtime\beamng.log')).replace(r'D:\NotSoJapanToge_Runtime\terrain_transform01\current',str(current))
(bs/'runtime/beamng.log').write_text(text,encoding='utf8');(current/'beamng.log').write_text(text,encoding='utf8')
dump(bs/'closure.local.json',{'ExitCode':0,'Failure':None,'CollectionErrors':[],'TestFailures':[]})
protected=bs/'protected_after.local.json';dump(protected,{'files':[]});mods=current/'mods';mods.mkdir();dump(mods/'db.json',{'mods':{}})
plan=root/'plan.local.json';discovery=root/'discovery.json';dump(discovery,{})
p={'sessions':{'Bootstrap':str(bs),'Integrated':str(root/'never_created')},'effective_userpath':str(current),
   'authorization':{k:False for k in r.PHASES},'launch_budget':{k:0 for k in r.PHASES},'approval':None,
   'preparation_protected_snapshot':str(protected),'discovery':str(discovery),'allowed_identical_byte_ini':'none',
   'reviews':{'Bootstrap':{'verified':True,'log_sha256':r.sha(bs/'runtime/beamng.log'),'protected_snapshot':str(protected),'protected_snapshot_sha256':r.sha(protected)}}}
dump(plan,p);dump(root/'scope.local.json',r.immutable(p))
with patch.object(r,'PLAN',plan.resolve()),patch.object(r,'PROFILE',active),patch.object(r,'EVIDENCE',root),patch.object(r,'scope'),patch.object(r,'capacity'),patch.object(r,'protected_snapshot',return_value={'files':[]}):
    value=r.preflight(plan,'Integrated');check('reviewed_bootstrap_conditional_preflight',value['status']=='Read-only preflight passed' and not value['authorized'])
    try:r.preflight(plan,'Integrated',True)
    except ValueError as e:check('unapproved_cannot_use_conditional_start','renewed' in str(e))
    else:check('unapproved_cannot_use_conditional_start',False)
    p['authorization']['Integrated']=True;p['launch_budget']['Integrated']=1
    approval=root/'synthetic_approval.json';dump(approval,{'approved':True,'scope_sha256':r.sha(root/'scope.local.json'),'phases':['Integrated']})
    p['approval']={'path':str(approval),'sha256':r.sha(approval)};dump(plan,p)
    value=r.preflight(plan,'Integrated',True);check('exact_local_approval_passes_only_readonly_branch',value['authorized'] and value['launch_budget']==1)
    (current/'beamng.log').write_text(text+'changed',encoding='utf8')
    try:r.preflight(plan,'Integrated',True)
    except ValueError as e:check('stale_bootstrap_log_refused','log changed' in str(e))
    else:check('stale_bootstrap_log_refused',False)
    (current/'beamng.log').write_text(text,encoding='utf8');dump(protected,{'files':[],'changed':True})
    try:r.preflight(plan,'Integrated',True)
    except ValueError as e:check('stale_bootstrap_protected_receipt_refused','protected snapshot' in str(e))
    else:check('stale_bootstrap_protected_receipt_refused',False)
check('actual_integrated_session_uncreated',not (root/'never_created').exists())
check('actual_runtime_profile_absent',not r.PROFILE.exists())
dump(OUT/'runtime_review.json',{'verdict':'Passed','checks':checks,'test_count':len(checks),'scope':'Actual runtime functions/collector process, patched exact-path scope only for owned synthetic sandbox; no game/native start/staging'})
print(json.dumps({'verdict':'Passed','checks':len(checks)}))
