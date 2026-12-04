"""Read-only QA of wrong-level selector session; never grants retry or acceptance."""
import collections
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import p24r_candidate_resume as resume
from p21_runtime import load,check_retention
from p21b_runtime import assert_protected
from p21_0405_runtime import check_engine_records,validate_discovery
from p2_runtime import protected_snapshot

plan=load(ROOT/'reports/p24r_candidate_runtime02/plan.local.json')
old=load(resume.OLD_PLAN)
session=Path(plan['sessions']['Candidate'])
current=Path(plan['effective_userpath'])
checks={}
def check(name,condition):
    checks[name]=bool(condition)
    if not condition:raise RuntimeError(name)

closure=load(session/'closure.local.json');exit_record=load(session/'exit.local.json')
check('native_exit0_recorded',closure['ExitCode']==0 and exit_record['ExitCode']==0 and closure['Launched'] and closure['Staged'])
check('wrapper_failure_null_collection_failure_preserved',closure['Failure'] is None and closure['CollectionErrors']==['Read-only evidence/preflight failed: 1'])
integrity=load(session/'integrity_closure.local.json')
check('missing_capture_preserved',integrity['errors']==['Missing/duplicate/refused/incomplete candidate capture; no retry'] and integrity['candidate_capture_records']==0 and not integrity['candidate_capture_complete'])
raw=(session/'runtime/beamng.log').read_bytes();log=raw.decode('utf-8-sig',errors='replace')
log_sha=hashlib.sha256(raw).hexdigest();manifest=load(session/'runtime/evidence_manifest.json')['files'][0]
check('frozen_log_copy_hash',manifest['sha256']==log_sha and manifest['size_bytes']==len(raw) and manifest['source_stable_during_copy'] and manifest['source_hash_matches_copy'])
check('current_log_matches_frozen',resume.sha(current/'beamng.log')==log_sha)
check('isolated_userpath',('Virtual Filesystem: user path: '+str(current)+'\\ (Command line argument (-userpath))') in log)
check('version_renderer_suppression',all(x in log for x in ['v 0.40.5.0 - x64 - build 302427','d3d12 render initialized','Steam not in use','SaveData cloud sync status: inactive','Command listener disabled']))
loaded=re.findall(r'\|GELua\.levelLoading\| Level loaded: ([^\r\n]+)',log)
loading=re.findall(r'\|GELua\.levelLoading\| Level loading: ([^\r\n]+)',log)
check('only_west_coast_loaded_twice',loaded==['/levels/west_coast_usa/main.level.json']*2)
check('nsjt_not_loaded',not any('not_so_japan_toge' in x for x in loaded+loading))
check('original_source_mission_not_loaded',not integrity['original_source_level_loaded'])
check('candidate_capture_absent',load(session/'candidate_observation.local.json')==[] and load(session/'candidate_logger_lines.local.json')==[])
mods=list((current/'mods').glob('*.zip'))
check('only_pinned_self_contained_zip_active',len(mods)==1 and str(mods[0])==plan['package']['destination'] and resume.sha(mods[0])==plan['package']['sha256'])
check('source_and_staged_package_same',resume.sha(Path(plan['package']['path']))==plan['package']['sha256'] and Path(plan['package']['destination']).stat().st_size==plan['package']['size_bytes'])
check('logger_source_staged_pinned',resume.sha(Path(plan['logger']['path']))==plan['logger']['sha256'] and resume.sha(Path(plan['logger']['destination']))==plan['logger']['sha256'])
db=load(current/'mods/db.json')['mods']
check('mod_database_single_active_package',set(db)=={'not_so_japan_toge'} and db['not_so_japan_toge']['active'] is True)
resume.verify_inherited_pins(plan,old);checks['all_inherited_pin_lists_retained']=True
check_retention(plan['retention']);checks['all_retention_hashes_match']=True
check_retention(plan['toolchain']);checks['new_toolchain_hashes_match']=True
check_retention(old['toolchain']);checks['old_toolchain_hashes_match']=True
check_engine_records(plan['engine_code']);checks['engine_records_match']=True
check('all13_source_archives_unchanged',resume.original.source_check(plan['source_archives'])==13)
discovery=load(session/'discovery_after.local.json');validate_discovery(discovery)
before=load(session/'protected_before.local.json');after=load(session/'protected_after.local.json')
assert_protected(load(plan['preparation_protected_snapshot']),before,plan['allowed_identical_byte_ini'])
assert_protected(before,after,plan['allowed_identical_byte_ini'])
assert_protected(after,protected_snapshot(discovery),plan['allowed_identical_byte_ini'])
checks['all66_protected_files_match']=len(after['files'])==66
check('all_launch_budgets_consumed',not any(plan['authorization'].values()) and not any(plan['launch_budget'].values()) and not any(old['authorization'].values()) and not any(old['launch_budget'].values()))
check('original_bootstrap_failed_closure_preserved',resume.sha(resume.BOOTSTRAP/'closure.local.json')==resume.CLOSURE_SHA)
check('session_screenshots_empty',load(session/'screenshots.local.json')==[])
severities=collections.Counter(re.findall(r'^\s*[0-9.]+\|([DIWEA])\|',log,re.M))
shutdown=float(re.search(r'^\s*([0-9.]+)\|D\|engine::MainLoop::shutdown\| \*\*\* shutdown',log,re.M).group(1))
error_groups=collections.Counter()
for line in log.splitlines():
    match=re.match(r'^\s*([0-9.]+)\|E\|([^|]+)\|',line)
    if match:
        if match.group(2)=='d3d12ma':error_groups['d3d12ma_shutdown_diagnostics']+=1
        elif 'not_so_japan_toge' in line:error_groups['nsjt_selector_image_requests']+=1
        elif 'Failed to load image' in line:error_groups['cef_image_load_errors']+=1
        else:error_groups['other']+=1
check('d3d12ma_errors_only_after_shutdown',all(float(m.group(1))>=shutdown for m in re.finditer(r'^\s*([0-9.]+)\|E\|d3d12ma\|',log,re.M)))
result={
 'verdict':'NSJT selection/load blocked; complete Akina runtime acceptance remains Unknown, no retry authorized',
 'checks':checks,'passed':sum(checks.values()),'check_count':len(checks),
 'loaded_missions':loaded,'loading_events':loading,
 'log_sha256':log_sha,'log_bytes':len(raw),'severity_counts':dict(severities),'error_groups':dict(error_groups),
 'retention_count':len(plan['retention']),'source_count':len(plan['source_archives']),'engine_count':len(plan['engine_code']),'old_toolchain_count':len(old['toolchain']),'new_toolchain_count':len(plan['toolchain']),'protected_count':len(after['files']),
 'selector_observations':{
  'spawnpoint_validation_failures':log.count('Spawnpoint validation failed, fetching tile'),
  'setSpawnPoint_signature_warnings':log.count("Lua signature mismatch for 'freeroam_freeroamConfigurator.setSpawnPoint'"),
  'missing_default_preview_requests':log.count('request_fail | reason=NOT_FOUND url=levels/not_so_japan_toge/_preview.png'),
  'double_prefixed_image_requests':log.count('request_fail | reason=NOT_FOUND url=levels/not_so_japan_toge//levels/not_so_japan_toge/')
 },
 'limitations':[
  'No NSJT canonical mission was loaded; no Akina mesh, forest, terrain, material, collision, driving, contact or physical acceptance can be inferred.',
  'Both actual level loads were stock West Coast USA. Mission frames and process measurements belong to this wrong-level session, not complete Akina.',
  'D3D12 allocation diagnostics occurred during shutdown after the stock-map session. This does not establish an Akina-specific defect or prove the diagnostics harmless.',
  'No collected Ctrl+P PNG exists. No visual screenshot acceptance is claimed.',
  'Exit0 does not satisfy the complete-stage gate: required logger/candidate observations are absent and collection failure remains recorded.',
  'No profile, plan, source, tool or installation edits; no staging, launch, retry, reconstructed record or approval bypass performed by reviewer.'
 ]
}
(Path(__file__).parent/'review.local.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print(json.dumps(result,indent=2,ensure_ascii=False))
