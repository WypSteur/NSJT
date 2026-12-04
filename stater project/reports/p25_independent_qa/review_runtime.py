"""Read-only independent review of the unapproved P25 runtime02 guard scope.

Writes only sibling review artifacts; never stages or starts BeamNG.
The project runtime unittest separately exercises the complete actual hash
preflight. Negative variants below are in-memory only and skip repeated GB
hashes after the early guards; this is not a native Lua execution test.
"""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).parent
sys.path.insert(0,str(ROOT/'tools'))
import p25_runtime as runtime

def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()

def load(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))

checks={}
def check(name,value):
    checks[name]=bool(value)
    if not value:raise AssertionError(name)

plan=load(runtime.PLAN)
frozen=[runtime.PLAN,runtime.LOGGER,ROOT/'tools/p25_runtime.py',ROOT/'tools/p25_native.ps1',
        OUT/'results_release03.local.json',OUT/'packaged_repeat_review.local.json']
before={str(p):sha(p) for p in frozen}
check('version02_separate_from_retained_unapproved_history',
    runtime.PREP.name=='p25_preparation02' and runtime.EVIDENCE.name=='p25_runtime02'
    and runtime.LOGGER.name=='nsjtP25Diagnostic2.lua'
    and all((ROOT/p).exists() for p in ['reports/p25_runtime01/plan.local.json',
        'reports/p25_preparation/diagnostic_contracts.local.json',
        'reports/p25_preapproval_revision01/p25_runtime.py',
        'reports/p25_preapproval_revision01/p25_native.ps1',
        'reports/p25_preapproval_revision01/nsjtP25Diagnostic.lua']))
check('no_authorization_no_budget_no_profile_or_sessions',
    plan['authorization']=={'Bootstrap':False,'Candidate':False}
    and plan['launch_budget']=={'Bootstrap':0,'Candidate':0}
    and plan['approval_record'] is None
    and not runtime.target_profile().exists()
    and not any(Path(p).exists() for p in plan['sessions'].values()))
runtime.verify_preparation_scope(plan)
check('seven_frozen_scope_records_and_exact_source_engine_retention_arrays',
    len(plan['preparation_records'])==7 and len(plan['source_archives'])==13
    and len(plan['engine_code'])==29 and len(plan['retention'])==13853)
check('canonical_package_same_final_static_zip',
    sha(plan['package']['path'])==plan['package']['sha256']==
    '60bcd9ecf0e97fb04d30252eb7cdf37f659c3770752b603bd8240f97c492b912'
    and Path(plan['package']['path']).stat().st_size==571784205)
check('new_helper_pin_and_current_native_toolchain_unchanged',
    sha(runtime.LOGGER)==plan['logger']['sha256']
    and all(sha(r['path'])==r['sha256'] for r in plan['toolchain']))
helper=runtime.LOGGER.read_text(encoding='utf-8')
native=(ROOT/'tools/p25_native.ps1').read_text(encoding='utf-8')
production=(runtime.BUILD/'engineering_tree/levels/not_so_japan_toge/mainLevel.lua').read_text()
check('exact_origin_assertion_separate_from_two_mm_translated_tolerance',
    "if name=='p25_omitted_position_witness' and p[i]~=0 then" in helper
    and 'math.abs(p[i]-e[i])>expected.toleranceMeters' in helper
    and load(runtime.PREP/'diagnostic_contracts.local.json')['toleranceMeters']==0.002)
check('stop_latch_and_mission_guards_no_placement_after_failure',
    'stopped=true;passed=false' in helper
    and helper.count('if stopped or not passed or captured')==2
    and 'mission changed before placement' in helper
    and 'mission changed before capture' in helper)
check('three_whitelisted_once_only_manual_diagnostic_placements',
    set(load(runtime.PREP/'diagnostic_contracts.local.json')['placements'])==
        {'akina_parking','akagi_default','akagi_himeyuri'}
    and 'if not name or used[key]' in helper and 'used[key]=true' in helper
    and helper.count('spawn.safeTeleport(')==1
    and 'safeTeleport' not in production and 'nsjtP25Diagnostic' not in production)
check('native_budget_consumed_before_staging_start',
    native.index('$plan.authorization.$Phase=$false')<native.index('[IO.File]::Copy($plan.package.path')
    <native.index('$proc=Start-Process')
    and '$plan.launch_budget.$Phase=0' in native)
check('exit_before_optional_metric_with_pscustomobject_and_nonfatal_unknown',
    native.index("(Join-Path $session 'exit.local.json')")<native.index('$maxWorkingSet=$null')
    and '[pscustomobject][ordered]@' in native
    and "Status='Unknown';OptionalMeasurementFailure=" in native)
check('no_overwrite_copies_and_no_retry_transition',
    '[IO.File]::Copy($plan.package.path,$zipDest,$false)' in native
    and '[IO.File]::Copy($plan.logger.path,$plan.logger.destination,$false)' in native
    and 'FurtherStartAuthorized=$false' in native)

original_load=runtime.load
def reject(label,mutate,pattern):
    changed=copy.deepcopy(plan);mutate(changed)
    def mocked_load(path):
        return changed if Path(path).resolve()==runtime.PLAN.resolve() else original_load(path)
    with patch.object(runtime,'load',side_effect=mocked_load),patch.object(runtime,'check_retention'), \
         patch.object(runtime,'check_engine_records'),patch.object(runtime,'source_check'):
        try:runtime.preflight(runtime.PLAN,'Bootstrap')
        except ValueError as exc:
            check(label,pattern in str(exc));return
    raise AssertionError(label+' unexpectedly accepted')

reject('negative_wrong_profile_rejected',lambda p:p.update(profile='C:\\wrong'), 'Fresh P25 profile')
reject('negative_extra_flag_rejected',lambda p:p['argv'].append('-windowed'),'Unexpected arguments')
reject('negative_wrong_package_destination_rejected',lambda p:p['package'].update(destination='C:\\wrong.zip'),'Unexpected package staging')
reject('negative_removed_source_scope_rejected',lambda p:p.update(source_archives=[]),'Integrity scope differs')
reject('negative_forged_true_without_approval_record_rejected',lambda p:p['authorization'].update(Bootstrap=True),'New explicit approval record')
reject('negative_boolean_budget_rejected',lambda p:p['launch_budget'].update(Bootstrap=True),'Invalid approval/budget')

shell=shutil.which('powershell') or shutil.which('pwsh')
check('windows_powershell_available',shell is not None)
ps="""$ErrorActionPreference='Stop'
$tokens=$null;$errors=$null
[System.Management.Automation.Language.Parser]::ParseFile($args[0],[ref]$tokens,[ref]$errors)|Out-Null
if($errors.Count){throw ($errors|Out-String)}
$samples=@([pscustomobject][ordered]@{WorkingSetBytes=5;PrivateMemoryBytes=2},[pscustomobject][ordered]@{WorkingSetBytes=7;PrivateMemoryBytes=4})
$maxWorkingSet=$null;$maxPrivate=$null
foreach($sample in $samples){if($null -eq $maxWorkingSet -or $sample.WorkingSetBytes -gt $maxWorkingSet){$maxWorkingSet=$sample.WorkingSetBytes};if($null -eq $maxPrivate -or $sample.PrivateMemoryBytes -gt $maxPrivate){$maxPrivate=$sample.PrivateMemoryBytes}}
if($maxWorkingSet -ne 7 -or $maxPrivate -ne 4){throw 'data-only memory summary mismatch'}
Write-Output 'PARSE_AND_DATA_ONLY_MEMORY_OK'
"""
ps_path=OUT/'runtime_data_only.ps1';ps_path.write_text(ps,encoding='utf-8')
result=subprocess.run([shell,'-NoProfile','-File',str(ps_path),str(ROOT/'tools/p25_native.ps1')],capture_output=True,text=True)
(OUT/'runtime_data_only.txt').write_text(result.stdout+result.stderr,encoding='utf-8')
check('actual_winps_parser_and_optional_memory_data_fixture_passed',result.returncode==0 and 'PARSE_AND_DATA_ONLY_MEMORY_OK' in result.stdout)
check('review_did_not_mutate_frozen_plan_tools_static_or_repeat_evidence',before=={str(p):sha(p) for p in frozen})
check('still_no_profile_sessions_staging_or_launch',not runtime.target_profile().exists() and not any(Path(p).exists() for p in plan['sessions'].values()))
report={'schema':'nsjt-independent-p25-runtime-review-1','checks':checks,'passed':sum(checks.values()),'total':len(checks),
    'plan':str(runtime.PLAN),'frozen_sha256':before,
    'scope_counts':{k:len(plan[k]) for k in ['source_archives','engine_code','retention','toolchain','preparation_records']},
    'verdict':'Prepared for explicit approval request only; no staging or native acceptance',
    'limits':['Lua source guards inspected, not executed in native engine',
        'No game launch, renderer, terrain attachment, omitted-position default, forest placement, per-consumer material rendering or physical contact verified by this review',
        'Diagnostic source-spawn placement may settle/adjust via installed safeTeleport; actual resulting pose must be observed',
        'Two millimeter numerical tolerance applies to translated sample coordinates only; origin witness is strict zero',
        'Native runtime tests and human observations remain mandatory; basic contact cannot prove exact friction equivalence']}
(OUT/'runtime_review.local.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'passed':report['passed'],'total':report['total'],'report':str(OUT/'runtime_review.local.json')}))
