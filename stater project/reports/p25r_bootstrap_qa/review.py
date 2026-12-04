"""Independent read-only review of P25R runtime01 empty Bootstrap.

Writes this folder only. No profile, plan, staging or launch changes.
"""
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).parent
sys.path.insert(0,str(ROOT/'tools'))
from p2_runtime import protected_snapshot
from p21b_runtime import assert_protected

def load(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

plan_path=ROOT/'reports/p25r_runtime01/plan.local.json'
plan=load(plan_path)
session=Path(plan['sessions']['Bootstrap']);current=Path(plan['effective_userpath'])
closure=load(session/'closure.local.json');exit_record=load(session/'exit.local.json')
integrity=load(session/'integrity_closure.local.json')
logpath=session/'runtime/beamng.log';text=logpath.read_text(encoding='utf-8',errors='replace')
before=load(session/'protected_before.local.json');after=load(session/'protected_after.local.json')
prep=load(plan['preparation_protected_snapshot'])
frozen={str(p):sha(p) for p in [plan_path,logpath,session/'closure.local.json']}
checks={}
def check(name,value):
    checks[name]=bool(value)
    if not value:raise AssertionError(name)

check('closed_exit_zero_launched_not_staged',closure['ExitCode']==exit_record['ExitCode']==0 and closure['Launched'] is True and closure['Staged'] is False)
check('no_wrapper_collection_or_test_failure',closure['Failure'] is None and closure['CollectionErrors']==[] and closure['TestFailures']==[] and integrity['test_failures']==[])
check('no_automatic_further_start',closure['FurtherStartAuthorized'] is False)
launch=load(session/'launch.local.json')
check('exact_executable_cwd_and_suppression_arguments',launch['Executable']==plan['executable'] and launch['WorkingDirectory']==plan['cwd'] and launch['Args']==plan['argv'])
check('effective_isolated_userpath_in_native_log',('Virtual Filesystem: user path: '+str(current)+'\\ (Command line argument (-userpath))') in text)
check('native_0405_build_and_d3d12', 'v 0.40.5.0 - x64 - build 302427' in text and 'd3d12 render initialized' in text)
check('steam_cloud_listener_telemetry_suppressed',all(s in text for s in ['Steam not in use','SaveData cloud sync status: inactive','Command listener disabled','Telemetry disabled due to -notelemetry argument']))
check('no_mission_level_load',not re.search(r'Level load(?:ing|ed):',text))
check('no_level_diagnostic_observations',load(session/'observations.local.json')==[] and 'P25R_OBSERVATION|' not in text)
check('current_log_identical_to_closed_session',sha(current/'beamng.log')==sha(logpath))
mods=current/'mods'
check('exact_empty_mod_directory_and_database',{p.name for p in mods.iterdir()}=={'db.json'} and load(mods/'db.json')['mods']=={})
check('no_source_zip_generated_package_or_loose_overrides',not Path(plan['package']['destination']).exists() and not list(current.rglob('*.zip')) and not (current/'levels').exists() and not (current/'lua').exists() and not Path(plan['logger']['destination']).exists())
discovery=load(session/'discovery_after.local.json')
check('game_closed_no_registry_override_normal_profile_distinct',discovery['running_beamng_processes']==[] and discovery['registry_userpath_override'] is None and Path(discovery['normal_profile']).resolve()!=current.resolve())
check('discovery_executable_exact_version_hash',discovery['installs'][0]['product_version']=='0.40.5.0.302427' and discovery['installs'][0]['executable_sha256']==plan['executable_sha256'])
identity=(session/'native_identity.txt').read_text(encoding='utf-16')
check('native_wypsteur_medium_integrity_context','desktop-j688b68\\wypsteur' in identity.lower() and 'S-1-16-8192' in identity)

# Independent actual file hashing of the complete frozen scope, not reliance on
# the wrapper's recorded verified-count booleans.
scope={}
for key,expected in [('source_archives',13),('engine_code',39),('toolchain',21),('retention',17774),('preparation_records',7)]:
    rows=plan[key];check(key+'_exact_count',len(rows)==expected)
    for row in rows:
        if 'archive' in row:
            with zipfile.ZipFile(row['archive']) as archive:payload=archive.read(row['member'])
            if hashlib.sha256(payload).hexdigest()!=row['sha256'] or len(payload)!=row['bytes']:
                raise AssertionError(key+' actual archive member mismatch: '+row['member'])
            continue
        p=Path(row['path'])
        if sha(p)!=row['sha256']:raise AssertionError(key+' actual SHA mismatch: '+str(p))
        if 'size_bytes' in row and p.stat().st_size!=row['size_bytes']:raise AssertionError(key+' actual byte count mismatch: '+str(p))
        if 'bytes' in row and p.stat().st_size!=row['bytes']:raise AssertionError(key+' actual byte count mismatch: '+str(p))
        if 'mtime_ns' in row and p.stat().st_mtime_ns!=row['mtime_ns']:raise AssertionError(key+' actual timestamp mismatch: '+str(p))
    check(key+'_all_actual_file_pins_match',True);scope[key]=len(rows)

current_protected=protected_snapshot(discovery)
assert_protected(prep,before,plan['allowed_identical_byte_ini'])
assert_protected(before,after,plan['allowed_identical_byte_ini'])
assert_protected(after,current_protected,plan['allowed_identical_byte_ini'])
check('protected_preparation_before_after_current_66_files_match',len(prep['files'])==len(before['files'])==len(after['files'])==len(current_protected['files'])==66)
changed_mtimes=[b['path'] for a,b in zip(sorted(before['files'],key=lambda r:r['path']),sorted(after['files'],key=lambda r:r['path'])) if a['mtime_ns']!=b['mtime_ns']]
check('only_permitted_identical_byte_ini_timestamp_change',set(changed_mtimes)<={plan['allowed_identical_byte_ini']})
check('review_did_not_modify_plan_log_or_closure',frozen=={p:sha(p) for p in frozen})
errors=[line for line in text.splitlines() if '|E|' in line]
warnings=[line for line in text.splitlines() if '|W|' in line]
check('no_native_error_lines',errors==[])
report={'schema':'nsjt-independent-p25r-bootstrap-qa-1','checks':checks,'passed':sum(checks.values()),'total':len(checks),
    'session':str(session),'scope_actual_hashes_verified':scope,'log_sha256':sha(logpath),'log_bytes':logpath.stat().st_size,
    'exit_code':exit_record['ExitCode'],'warnings':warnings,'errors':errors,'protected_timestamp_changes':changed_mtimes,
    'verdict':'Bootstrap technical gate Passed; conditional Observation may be reviewed/armed by coordinator under existing explicit approval',
    'limits':['No visual menu rendering observation inferred from logs or the user report that the game was closed',
        'No combined-stage loading, source mesh, terrain binding, omitted-position default, vegetation visibility or road contact tested in this empty Bootstrap',
        'No staging or game launch performed by this review; no additional authorization created']}
if (OUT/'review.local.json').exists():raise RuntimeError('Preserve previous QA output')
(OUT/'review.local.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'passed':report['passed'],'total':report['total'],'log_sha256':report['log_sha256'],'warnings':len(warnings),'errors':len(errors),'report':str(OUT/'review.local.json')}))
