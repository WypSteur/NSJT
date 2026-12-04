"""Independent read-only review of completed fresh akina02 empty Bootstrap."""
import collections
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import p24r_selector_runtime as runtime
from p21_runtime import load,check_retention
from p21_0405_runtime import check_engine_records,validate_discovery
from p21b_runtime import assert_protected
from p2_runtime import protected_snapshot

plan=load(runtime.PLAN);session=Path(plan['sessions']['Bootstrap']);current=Path(plan['effective_userpath']);checks={}
def check(name,condition):
    checks[name]=bool(condition)
    if not condition:raise RuntimeError(name)

if not (session/'closure.local.json').is_file() or not (session/'integrity_closure.local.json').is_file():
    print(json.dumps({'verdict':'Pending native-wrapper final collection; no failure inferred'}));raise SystemExit(0)
closure=load(session/'closure.local.json');exit_record=load(session/'exit.local.json');integrity=load(session/'integrity_closure.local.json')
check('clean_final_closure',closure['Phase']=='Bootstrap' and closure['ExitCode']==0 and closure['Launched'] is True and closure['Staged'] is False and closure['Failure'] is None and closure['CollectionErrors']==[] and closure['TestFailures']==[])
check('dedicated_exit0_record',exit_record['ExitCode']==0 and exit_record['Pid']==31548)
check('integrity_closure_clean',integrity['errors']==[] and integrity['active_archives']==[] and integrity['sources']==13 and integrity['retention'] is True and integrity['toolchain'] is True and integrity['engine'] is True)
raw=(session/'runtime/beamng.log').read_bytes();log=raw.decode('utf-8-sig',errors='replace');log_sha=hashlib.sha256(raw).hexdigest()
manifest=load(session/'runtime/evidence_manifest.json')['files'][0]
check('frozen_log_hash',manifest['sha256']==log_sha and manifest['size_bytes']==len(raw) and manifest['source_stable_during_copy'] and manifest['source_hash_matches_copy'])
check('current_log_matches_frozen',runtime.sha(current/'beamng.log')==log_sha)
check('exact_akina02_userpath',str(current)==str(Path.home()/'BeamNG_P24R/akina02/current') and ('Virtual Filesystem: user path: '+str(current)+'\\ (Command line argument (-userpath))') in log)
check('version0_40_5_build302427','v 0.40.5.0 - x64 - build 302427' in log)
check('d3d12_initialized','d3d12 render initialized' in log)
check('steam_cloud_inactive','Steam not in use' in log and 'SaveData cloud sync status: inactive' in log)
check('command_listener_disabled','Command listener disabled' in log)
check('no_level_load',all(x not in log for x in ['Level loaded:','Level loading:','Loading level:']))
check('shutdown_sequence_complete','*** shutdown ***' in log and 'This part of shutdown procedure took' in log)
mods=current/'mods'
check('mods_only_empty_database',{x.name for x in mods.iterdir()}=={'db.json'} and load(mods/'db.json')['mods']=={} and load(session/'mod_database.local.json')['mods']=={})
check('no_active_package',not list(mods.rglob('*.zip')))
check('no_lua_or_level_override',not (current/'lua').exists() and not (current/'levels').exists())
runtime.verify_preparation_scope(plan);checks['five_frozen_preparation_records_match']=len(plan['preparation_records'])==5
runtime.verify_package(plan);checks['revised_release03_package_pinned']=True
check('logger_source_still_pinned',runtime.sha(Path(plan['logger']['path']))==plan['logger']['sha256'])
check('source13_unchanged',runtime.source_check(plan['source_archives'])==13)
check_engine_records(plan['engine_code']);checks['engine28_unchanged']=len(plan['engine_code'])==28
check_retention(plan['toolchain']);checks['toolchain61_unchanged']=len(plan['toolchain'])==61
check_retention(plan['retention']);checks['retention12810_unchanged']=len(plan['retention'])==12810
discovery=load(session/'discovery_after.local.json');validate_discovery(discovery)
check('no_game_running',discovery['running_beamng_processes']==[])
before=load(session/'protected_before.local.json');after=load(session/'protected_after.local.json')
assert_protected(load(plan['preparation_protected_snapshot']),before,plan['allowed_identical_byte_ini'])
assert_protected(before,after,plan['allowed_identical_byte_ini'])
assert_protected(after,protected_snapshot(discovery),plan['allowed_identical_byte_ini'])
checks['protected66_prep_before_after_current_match']=len(after['files'])==66
identity=(session/'native_identity.txt').read_bytes().decode('utf-16')
check('native_non_elevated_medium_token','S-1-16-8192' in identity and 'S-1-5-21-1768557270-2341564667-3314389917-1001' in identity)
memory=load(session/'process_memory.local.json');samples=memory['Samples']
check('optional_memory_summary_exists_and_consistent',memory['Status']=='Observed process samples' and memory['SampleCount']==len(samples) and memory['MaxWorkingSetBytes']==max(x['WorkingSetBytes'] for x in samples) and memory['MaxPrivateMemoryBytes']==max(x['PrivateMemoryBytes'] for x in samples))
check('bootstrap_budget_consumed',plan['authorization']['Bootstrap'] is False and plan['launch_budget']['Bootstrap']==0)
severities=collections.Counter(re.findall(r'^\s*[0-9.]+\|([DIWEA])\|',log,re.M))
check('no_error_severity',severities['E']==0)
result={
 'verdict':'Passed clean technical Bootstrap gate; coordinator review still required before conditional Candidate',
 'checks':checks,'checks_passed':sum(checks.values()),'checks_total':len(checks),
 'log_sha256':log_sha,'log_bytes':len(raw),'severity_counts':dict(severities),
 'counts':{'source_archives':len(plan['source_archives']),'engine_records':len(plan['engine_code']),'toolchain':len(plan['toolchain']),'retention':len(plan['retention']),'protected':len(after['files']),'preparation_records':len(plan['preparation_records'])},
 'warnings':[x for x in log.splitlines() if re.match(r'^\s*[0-9.]+\|W\|',x)],
 'limitations':[
  'No visual menu correctness or canonical Akina loading/rendering/material/terrain/forest/contact acceptance inferred.',
  'Memory summary verifies wrapper collection only; it is empty-bootstrap whole-process data, not stage RAM/VRAM/frame-time evidence.',
  'No profile/plan/source/code/installation edits, staging, game launch or automatic gate transition performed by reviewer.'
 ]
}
(Path(__file__).parent/'review.local.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print(json.dumps(result,indent=2,ensure_ascii=False))
