"""Read-only review of prepared exact P3.5R2 scope; output only owned QA folder."""
from pathlib import Path
import sys,json,subprocess,re
ROOT=Path(r'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter');sys.path.insert(0,str(ROOT/'tools'))
import p35r2_runtime as r
import p35r2_contract as c
OUT=Path(__file__).resolve().parent/'preparation_review01.json'
assert not OUT.exists()
checks=[]
def check(name,value,detail=None):
    checks.append({'test':name,'passed':bool(value),'detail':detail})
    if not value:raise AssertionError((name,detail))
def pin(path):return {'path':str(path),'sha256':c.sha(path)}
p=c.load(r.PLAN);scope=c.load(r.EVIDENCE/'scope.local.json');initial_plan_sha=c.sha(r.PLAN);qa_sha=c.sha(r.QA)
check('frozen_review_receipt_exact',qa_sha=='fb065d435e55ce17fed6236410f4343f98f74ea7b6b9acedca8fc324c4619ab4')
check('immutable_plan_equals_scope',r.immutable(p)==scope)
check('authorizations_false',p['authorization']=={'Bootstrap':False,'Integrated':False} and all(type(v) is bool for v in p['authorization'].values()))
check('budgets_zero',p['launch_budget']=={'Bootstrap':0,'Integrated':0} and all(type(v) is int for v in p['launch_budget'].values()))
check('no_approval_or_bootstrap_review',p['approval'] is None and p['reviews']['Bootstrap']=={'verified':False,'log_sha256':None,'protected_snapshot':None,'protected_snapshot_sha256':None})
check('fresh_profile_absent',not r.PROFILE.exists())
check('no_sessions_or_native_start_artifacts',all(not Path(s).exists() for s in p['sessions'].values()) and not list(r.EVIDENCE.rglob('launch.local.json')))
check('all_destinations_absent',all(not Path(p[k]['destination']).exists() for k in ('package','logger','contract')))
check('explicit_sourceaccepted_count',len(p['sources_and_accepted'])==15)
check('explicit_frozen_pin_count',len(p['frozen_native_reference'])==150)
for group in ('sources_and_accepted','frozen_native_reference','code','preparation_pins'):
    r.check_retention(p[group]);check(group+'_actual_hashes_unchanged',True,{'count':len(p[group])})
for key in ('package','logger','contract'):
    check(key+'_source_pin_matches',c.sha(p[key]['path'])==p[key]['sha256'])
check('world_size_exact',Path(p['package']['path']).stat().st_size==p['package']['size_bytes']==584032285)
check('package_identity_exact',p['package']['sha256']=='73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d')
check('executable_identity_exact',c.sha(r.EXE)==p['executable_sha256']=='e3d05c05332676aa0b90c869b61002e9ab0aaee020a93611715ae7871a4c929a')
reference=c.load(p['preparation_protected_snapshot']);discovery=c.load(p['discovery']);live=r.protected_snapshot(discovery)
check('protected67_current_and_reference',len(reference['files'])==len(live['files'])==67)
r.assert_protected(reference,live,p['allowed_identical_byte_ini']);check('protected67_actual_content_metadata_registry_unchanged',True)
history=c.load(r.EVIDENCE/'historical_protected_comparison.local.json');historical=c.load(history['historical_reference'])
a={v['path']:v for v in historical['files']};b={v['path']:v for v in reference['files']}
check('historical67_actual_zero_content_drift',len(a)==len(b)==67 and set(a)==set(b) and all(a[k]['sha256']==b[k]['sha256'] for k in a))
check('history_report_actual_zero_drift',history['changed']==history['added']==history['removed']==[])
cap=c.load(r.EVIDENCE/'capacity_preparation.local.json')
check('recorded_capacity_passed_unstaged',cap['passed'] is True and cap['package_already_staged'] is False and cap['staged_or_launched'] is False)
check('recorded_capacity_math_valid',all(cap['observed_free_bytes'][d]>=needed for d,needed in cap['required_free_bytes'].items()))
live_capacity=r.capacity(p);check('current_capacity_passed',live_capacity['passed'],live_capacity)
validate=(r.EVIDENCE/'bootstrap_validate_only.txt').read_text(encoding='utf-8-sig')
expected={'phase':'Bootstrap','status':'Read-only preflight passed','authorized':False,'launch_budget':0}
check('saved_validate_only_output_exact',json.loads(validate.splitlines()[0])==expected and 'Read-only preflight only; no profile/staging/start.' in validate)
actual=r.preflight(r.PLAN,'Bootstrap');check('actual_readonly_preflight_passes_now',actual==expected)
proposal=ROOT/'P3_5R2_INTEGRATED_RUNTIME_PROPOSAL.md';text=proposal.read_text(encoding='utf8')
for label,token in [('profile',str(r.PROFILE)),('evidence',str(r.EVIDENCE)),('exe',str(r.EXE)),('package_sha',p['package']['sha256']),('logger_sha',p['logger']['sha256']),('contract_sha',p['contract']['sha256']),('receipt_sha',c.sha(r.RECEIPT))]:
    check('proposal_exact_'+label,token in text)
views=re.findall(r"Integrated\.view\('([a-z_]+)'\)",text)
check('proposal_camera_order_matches_frozen_contract',views==[v['id'] for v in c.load(r.CONTRACT)['views']])
for label,token in [('no_native_authority','aucun lancement autorisés'),('bootstrap_review','Attendre ma revue'),('conditional_integrated','seulement après cette revue'),('no_retry','Ni passage automatique, ni retry'),('stop_marker','P35R2_STOP'),('human_report','Le compte rendu humain reste indispensable'),('planar_contact_unknown','contact/friction sur les plans distants')]:
    check('proposal_boundary_'+label,token in text)
proc=subprocess.run(['powershell.exe','-NoProfile','-Command',"@(Get-Process -Name 'BeamNG*' -ErrorAction SilentlyContinue).Count"],capture_output=True,text=True,check=True)
check('no_beamng_process',proc.stdout.strip()=='0')
check('review_did_not_change_plan_or_qa',c.sha(r.PLAN)==initial_plan_sha and c.sha(r.QA)==qa_sha)
check('profile_and_sessions_still_absent',not r.PROFILE.exists() and all(not Path(s).exists() for s in p['sessions'].values()))
result={'schema':'nsjt-p35r2-preparation-review/1','verdict':'Passed','blockers':[],'scope':'Read-only exact prepared scope review; no native/staging/code changes',
 'checks':checks,'check_count':len(checks),'inputs':[pin(r.PLAN),pin(r.EVIDENCE/'scope.local.json'),pin(p['preparation_protected_snapshot']),pin(r.EVIDENCE/'historical_protected_comparison.local.json'),pin(r.EVIDENCE/'capacity_preparation.local.json'),pin(r.EVIDENCE/'bootstrap_validate_only.txt'),pin(proposal),pin(r.QA)],
 'source_accepted_count':15,'frozen_pin_count':150,'protected_reference_count':67,'protected_history_changed_added_removed':[0,0,0],
 'current_capacity':live_capacity,'profile_absent':True,'sessions_absent':True,'authorizations':p['authorization'],'launch_budget':p['launch_budget'],
 'staged_or_launched':False,'runtime_qa_receipt_unchanged':qa_sha}
r.dump(OUT,result);print(json.dumps({'verdict':'Passed','checks':len(checks),'report':str(OUT),'sha256':c.sha(OUT)}))
