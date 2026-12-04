"""Reproduce P23 empty bootstrap review; no launch, stage or profile mutation."""
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from p21_runtime import load,read_runtime_log
from p21_probe import sha
from p21b_runtime import assert_protected
from p2_runtime import protected_snapshot
import p23_runtime as runtime


def review():
    p=load(runtime.EVIDENCE/'plan.local.json')
    s=Path(p['sessions']['Bootstrap']);current=Path(p['effective_userpath'])
    checks={}
    def check(name,condition):
        checks[name]=bool(condition)
        if not condition:raise ValueError('Bootstrap review failed: '+name)
    c=load(s/'closure.local.json');integrity=load(s/'integrity_closure.local.json')
    launch=load(s/'launch.local.json');exit=load(s/'exit.local.json')
    check('exit0_clean_collection',c['Launched'] is True and c['ExitCode']==exit['ExitCode']==0 and not c['Failure'] and not c['CollectionErrors'])
    check('native_context_matches_plan',launch['Args']==p['argv'] and launch['Executable']==p['executable'] and launch['WorkingDirectory']==p['cwd'])
    check('bootstrap_start_consumed',p['authorization']['Bootstrap'] is False and p['launch_budget']['Bootstrap']==0)
    check('control_pair_not_started',all(not Path(p['sessions'][k]).exists() and p['launch_budget'][k]==1 for k in ('Control','Pair')))
    check('approval_for_conditional_control_pair',load(runtime.EVIDENCE/'authorization.local.json')['answer']=='Approve Bootstrap + conditional Control and Pair')
    runtime.validate_stock_vehicle(p['stock_vehicle']);checks['installed_stock_vehicle_pin_match']=True
    logpath=s/'runtime/beamng.log';log=read_runtime_log(logpath)
    check('frozen_current_log_match',sha(logpath)==sha(current/'beamng.log'))
    check('effective_userpath_exact',re.findall(r'Virtual Filesystem: user path: (.*?) \(Command line',log)==[str(current)+'\\'])
    check('version_renderer','v 0.40.5.0 - x64 - build 302427' in log and 'd3d12 render initialized' in log)
    check('no_level_loaded',not any(x in log for x in ['Level loaded:','Level loading:']))
    check('steam_cloud_listener_suppressed',all(x in log for x in ['Steam not in use','SaveData cloud sync status: inactive','Command listener disabled']))
    errors=[line for line in log.splitlines() if re.match(r'^\s*[\d.]+\|E\|',line)]
    warnings=[line for line in log.splitlines() if re.match(r'^\s*[\d.]+\|W\|',line)]
    check('no_error_severity_lines',not errors)
    check('empty_mods_no_loose_level',{x.name for x in (current/'mods').iterdir()}=={'db.json'} and load(current/'mods/db.json')['mods']=={} and not (current/'levels').exists())
    check('integrity_closure_pass',not integrity['errors'] and integrity['source_archives']==13 and integrity['retention_and_engine'] is True and integrity['toolchain'] is True and not integrity['staged_packages'])
    runtime.source_check(p['source_archives']);checks['13_source_archives_unchanged']=True
    runtime.check_history_engine(p['retention'],p['engine_code']);checks['2441_history_21_engine_match']=True
    runtime.check_toolchain(p['toolchain']);checks['173_current_toolchain_match']=True
    d=load(runtime.EVIDENCE/'bootstrap_review_discovery.local.json')
    check('no_game_process',not d['running_beamng_processes'])
    fresh=protected_snapshot(d)
    a=load(s/'protected_before.local.json');b=load(s/'protected_after.local.json')
    assert_protected(load(p['preparation_protected_snapshot']),a,p['allowed_identical_byte_ini'])
    assert_protected(a,b,p['allowed_identical_byte_ini']);assert_protected(b,fresh,p['allowed_identical_byte_ini'])
    checks['35_protected_contents_registry_unchanged']=len(fresh['files'])==35
    check('35_protected_contents_registry_unchanged',checks['35_protected_contents_registry_unchanged'])
    index={r['path']:r for r in a['files']}
    changed=[r['path'] for r in b['files'] if index[r['path']]['mtime_ns']!=r['mtime_ns']]
    check('only_allowed_identical_byte_timestamp',set(changed)<= {p['allowed_identical_byte_ini']})
    prospective=dict(p);prospective['reviews']={'Bootstrap':{'verified':True,'log_sha256':sha(logpath),'protected_snapshot':str(s/'protected_after.local.json')}}
    runtime.prior_bootstrap(prospective);checks['reusable_gate_actual_evidence_pass']=True
    return {'status':'Verified runtime empty-menu bootstrap only','checks':checks,'errors':[],
        'launch':launch,'exit':exit,'log_sha256':sha(logpath),'log_bytes':logpath.stat().st_size,
        'warnings':warnings,'protected_mtime_changes':changed,'canonical_roads':'Unknown; Control and Pair not run',
        'no_launch_staging_or_profile_write_by_coordinator':True}


if __name__=='__main__':print(json.dumps(review(),indent=2))
