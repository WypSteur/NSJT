"""Versioned one-Candidate continuation after a specifically reviewed post-exit bug.

No generic failed-bootstrap waiver. No profile writes, staging or game launches.
Old evidence is never modified; the exact failed closure stays part of the gate.
"""
import argparse
import copy
import json
from pathlib import Path
import shutil
import sys

import p24r_candidate_runtime as original
from p21_probe import dump, sha
from p21_runtime import load, assert_plain, fingerprints, check_retention, read_runtime_log
from p21_0405_runtime import validate_discovery, check_engine_records, VERSION, EXE_SHA256
from p21b_runtime import assert_protected
from p2_runtime import protected_snapshot

ROOT=original.ROOT
OLD_PLAN=ROOT/'reports/p24r_candidate_runtime01/plan.local.json'
BOOTSTRAP=OLD_PLAN.parent/'session_bootstrap01'
REVIEW=ROOT/'reports/p24r_candidate_bootstrap_review/verification.local.json'
EVIDENCE=ROOT/'reports/p24r_candidate_runtime02'
PLAN=EVIDENCE/'plan.local.json'
CLOSURE_SHA='99a09918f2712492864864fedc87583f892eead97a4d5e182b43b8456967420a'
BOOTSTRAP_LOG_SHA='b96fa514b6c880c8d847cda3abf334feb330e67bdfb6896e1a4e248986822c09'
PACKAGE_SHA='12779e42a98376d5004e3024f0e539447d38cc91812f5357173ff8aed20cf612'
LOGGER_SHA='5ed86d4fddd4f311547c1cd596ea72f77290b03db028a3f13370b7d4b69879f7'
EXACT_POSTEXIT_FAILURE='Impossible de traiter l’argument car la valeur de l’argument «\u00a0Property\u00a0» n’est pas valide. Modifiez la valeur de l’argument «\u00a0Property\u00a0» et réexécutez l’opération.'
NEW_TOOLCHAIN_PATHS=(ROOT/'tools/p24r_candidate_resume.py',ROOT/'tools/p24r_native_candidate_v2.ps1',ROOT/'tests/test_p24r_candidate_resume.py')


def verify_bootstrap(closure, log, review):
    """Only this recorded native-success/postprocessing-failure combination."""
    if closure.get('Phase')!='Bootstrap' or closure.get('ExitCode')!=0 or closure.get('Launched') is not True or closure.get('Staged') is not False or closure.get('CollectionErrors')!=[]:
        raise ValueError('Original native bootstrap did not satisfy the scoped successful-exit conditions')
    if closure.get('Failure')!=EXACT_POSTEXIT_FAILURE or closure.get('FurtherStartAuthorized') is not False:
        raise ValueError('Only the exact retained post-exit Property failure is reviewed')
    if review.get('reviewed_native_bootstrap') is not True or review.get('postprocessing_failure_preserved') is not True or review.get('bootstrap_closure_sha256')!=CLOSURE_SHA or review.get('bootstrap_log_sha256')!=BOOTSTRAP_LOG_SHA:
        raise ValueError('Explicit scoped native-bootstrap review missing or mismatched')
    expected='Virtual Filesystem: user path: '+str(original.target_profile()/'current')+'\\ (Command line'
    if not all(s in log for s in [expected,'build 302427','d3d12 render initialized','Steam not in use','SaveData cloud sync status: inactive','Command listener disabled']):
        raise ValueError('Native bootstrap isolation/version/renderer/suppression evidence missing')
    if any(s in log for s in ['Level loaded:','Level loading:']):raise ValueError('Bootstrap unexpectedly loaded a level')
    return True


def profile_records(current):
    result=[]
    for path in sorted(Path(current).rglob('*')):
        assert_plain(path)
        if path.is_file():result.append({'relative_path':path.relative_to(current).as_posix(),'sha256':sha(path),'size_bytes':path.stat().st_size})
    return result


def validate_shape(p,plan_path=PLAN):
    if Path(plan_path).resolve()!=PLAN.resolve() or p.get('schema')!='nsjt-p24r-candidate-continuation-1':raise ValueError('Only the versioned Candidate continuation plan is supported')
    root=original.target_profile();current=root/'current'
    if p['profile']!=str(root) or p['effective_userpath']!=str(current):raise ValueError('Only the reviewed existing empty akina01 profile is permitted')
    if p['version']!=VERSION or p['executable_sha256']!=EXE_SHA256 or Path(p['executable'])!=original.EXE or Path(p['cwd'])!=original.EXE.parent:raise ValueError('Native executable/context changed')
    if p['argv']!=['-userpath',str(root),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener']:raise ValueError('Proven arguments changed')
    if set(p['sessions'])!={'Candidate'} or set(p['authorization'])!={'Candidate'} or set(p['launch_budget'])!={'Candidate'}:raise ValueError('No bootstrap, retry or other launch gate is allowed')
    if type(p['authorization']['Candidate']) is not bool or type(p['launch_budget']['Candidate']) is not int or p['launch_budget']['Candidate'] not in (0,1):raise ValueError('Explicit boolean approval and zero/one budget required')
    if p['sessions']['Candidate']!=str(EVIDENCE/'session_candidate01'):raise ValueError('Unexpected new Candidate session')
    if p['package']['sha256']!=PACKAGE_SHA or p['logger']['sha256']!=LOGGER_SHA:raise ValueError('Only unchanged previously reviewed package/logger permitted')
    if p['package']['path']!=str(original.BUILD/'not_so_japan_toge.zip') or p['package']['destination']!=str(current/'mods/not_so_japan_toge.zip') or p['logger']['path']!=str(original.LOGGER) or p['logger']['destination']!=str(current/'lua/ge/extensions/nsjtP24rCandidateReference.lua'):raise ValueError('Package/logger staging destinations changed')
    if p['python_executable']!=sys.executable:raise ValueError('Python context changed')
    for path in (root,current,Path(p['sessions']['Candidate']),Path(p['package']['destination']),Path(p['logger']['destination'])):assert_plain(path)
    if Path(p['sessions']['Candidate']).exists():raise ValueError('Candidate attempt already exists; no retry')
    if not current.is_dir():raise ValueError('Reviewed bootstrap profile missing; do not create another')
    if p['bootstrap_reference']['old_plan']!=str(OLD_PLAN) or p['bootstrap_reference']['review']!=str(REVIEW):raise ValueError('Unexpected historical bootstrap/reference source')
    if p['authorization']['Candidate']:
        if not p.get('approval_record') or not p.get('approval_record_sha256') or sha(Path(p['approval_record']))!=p['approval_record_sha256']:raise ValueError('Renewed continuation approval record required')
    return True


def check_original_evidence(p):
    ref=p['bootstrap_reference']
    if sha(OLD_PLAN)!=ref['old_plan_sha256'] or sha(REVIEW)!=ref['review_sha256']:raise ValueError('Frozen original plan/review changed')
    if sha(BOOTSTRAP/'closure.local.json')!=CLOSURE_SHA or sha(BOOTSTRAP/'runtime/beamng.log')!=BOOTSTRAP_LOG_SHA:raise ValueError('Exact original failed closure/native log changed')
    old=load(OLD_PLAN)
    verify_inherited_pins(p,old)
    if any(old['authorization'].values()) or any(old['launch_budget'].values()):raise ValueError('Original launch plan must be explicitly closed/superseded')
    verify_bootstrap(load(BOOTSTRAP/'closure.local.json'),read_runtime_log(BOOTSTRAP/'runtime/beamng.log'),load(REVIEW))
    return True


def verify_inherited_pins(p,old):
    """A new editable plan cannot shrink the frozen original protection scope."""
    if p.get('source_archives')!=old['source_archives']:
        raise ValueError('Original source archive pins must be inherited exactly')
    if p.get('engine_code')!=old['engine_code']:
        raise ValueError('Original installed engine pins must be inherited exactly')
    retained={}
    for row in p.get('retention',[]):
        if row['path'] in retained:raise ValueError('Duplicate continuation retention pin')
        retained[row['path']]=row
    for row in old['retention']+old['toolchain']:
        if retained.get(row['path'])!=row:
            raise ValueError('Original retention/toolchain protection was dropped or changed: '+row['path'])
    tools=p.get('toolchain',[])
    if len(tools)!=len(NEW_TOOLCHAIN_PATHS) or {row['path'] for row in tools}!={str(path) for path in NEW_TOOLCHAIN_PATHS}:
        raise ValueError('Exact three continuation toolchain pins required')
    return True


def preflight(plan_path=PLAN,phase='Candidate'):
    if phase!='Candidate':raise ValueError('Only one Candidate start; no Bootstrap or retries')
    p=load(plan_path);validate_shape(p,plan_path);check_original_evidence(p)
    original.verify_package(p)
    if sha(original.EXE)!=EXE_SHA256 or sha(original.LOGGER)!=LOGGER_SHA:raise ValueError('Pinned executable/logger changed')
    check_retention(p['toolchain']);check_retention(p['retention']);check_engine_records(p['engine_code']);original.source_check(p['source_archives'])
    current=Path(p['effective_userpath'])
    if sha(current/'beamng.log')!=BOOTSTRAP_LOG_SHA or profile_records(current)!=p['bootstrap_profile_records']:raise ValueError('Reviewed empty bootstrap profile changed before staging')
    mods=current/'mods'
    if {x.name for x in mods.iterdir()}!={'db.json'} or load(mods/'db.json')['mods']:raise ValueError('Reviewed bootstrap mods are not empty')
    if any((current/x).exists() for x in ('levels','lua')):raise ValueError('Unexpected loose overrides/logger before staging')
    discovery=load(BOOTSTRAP/'discovery_after.local.json');validate_discovery(discovery)
    if p['allowed_identical_byte_ini']!=discovery['global_ini'] or p['preparation_protected_snapshot']!=str(BOOTSTRAP/'protected_after.local.json'):raise ValueError('Protected context changed')
    if sha(Path(p['preparation_protected_snapshot']))!=p['preparation_protected_sha256']:raise ValueError('Reviewed bootstrap protected reference changed')
    assert_protected(load(p['preparation_protected_snapshot']),protected_snapshot(discovery),p['allowed_identical_byte_ini'])
    return {'status':'Read-only continuation preflight passed','phase':'Candidate','authorized':p['authorization']['Candidate'],'launch_budget':p['launch_budget']['Candidate'],'staged_or_launched':False,'historical_postprocessing_failure_preserved':True}


def prepare():
    if EVIDENCE.exists():raise ValueError('Preserve existing continuation preparation; no overwrite')
    old=load(OLD_PLAN)
    if any(old['authorization'].values()) or any(old['launch_budget'].values()):raise ValueError('Close/supersede old authorization before preparing new gate')
    p=copy.deepcopy(old)
    p.update(schema='nsjt-p24r-candidate-continuation-1',status='Prepared Candidate-only continuation; no renewed approval',
             sessions={'Candidate':str(EVIDENCE/'session_candidate01')},authorization={'Candidate':False},launch_budget={'Candidate':0},
             approval_record=None,approval_record_sha256=None,preparation_protected_snapshot=str(BOOTSTRAP/'protected_after.local.json'),preparation_protected_sha256=sha(BOOTSTRAP/'protected_after.local.json'))
    p['bootstrap_reference']={'old_plan':str(OLD_PLAN),'old_plan_sha256':sha(OLD_PLAN),'review':str(REVIEW),'review_sha256':sha(REVIEW),
        'closure_sha256':CLOSURE_SHA,'log_sha256':BOOTSTRAP_LOG_SHA,'historical_failure_preserved':EXACT_POSTEXIT_FAILURE}
    p['bootstrap_profile_records']=profile_records(Path(p['effective_userpath']))
    # Build inherited protection before validating the immutable source gate.
    inherited={row['path']:row for row in old['retention']+old['toolchain']}
    p['retention']=[inherited[k] for k in sorted(inherited)]
    p['toolchain']=fingerprints(NEW_TOOLCHAIN_PATHS)
    check_original_evidence(p);original.verify_package(p)
    original.verify_manifest(load(p['manifest']['path']))
    # Verify old pins before creating any new evidence; never stage a game asset.
    check_retention(old['toolchain']);check_retention(old['retention']);check_engine_records(old['engine_code']);original.source_check(old['source_archives'])
    EVIDENCE.mkdir(parents=True)
    copied=[];current=Path(p['effective_userpath'])
    for row in p['bootstrap_profile_records']:
        src=current/row['relative_path'];dst=EVIDENCE/'bootstrap_profile_preserved'/row['relative_path']
        dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
        if sha(src)!=row['sha256'] or sha(dst)!=row['sha256']:raise ValueError('Bootstrap profile preservation mismatch')
        copied.append(dst)
    review_files=[x for directory in (REVIEW.parent,ROOT/'reports/p24r_candidate_bootstrap_qa') for x in directory.rglob('*') if x.is_file()]
    rows=old['retention']+old['toolchain']+fingerprints([OLD_PLAN]+review_files+[x for x in BOOTSTRAP.rglob('*') if x.is_file()]+copied)
    combined={}
    for row in rows:
        if row['path'] in combined and combined[row['path']]!=row:raise ValueError('Conflicting retention identity')
        combined[row['path']]=row
    p['retention']=[combined[k] for k in sorted(combined)]
    p['toolchain']=fingerprints(NEW_TOOLCHAIN_PATHS)
    dump(PLAN,p)
    return preflight()


def collect(plan_path=PLAN,phase='Candidate'):
    if Path(plan_path).resolve()!=PLAN.resolve() or phase!='Candidate':raise ValueError('Only the new Candidate continuation collection')
    return original.collect(plan_path,phase)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    sub.add_parser('prepare')
    for cmd in ('preflight','collect'):
        q=sub.add_parser(cmd);q.add_argument('plan',type=Path);q.add_argument('phase',nargs='?',default='Candidate',choices=['Candidate'])
    args=parser.parse_args();result=prepare() if args.command=='prepare' else {'preflight':preflight,'collect':collect}[args.command](args.plan,args.phase)
    print(json.dumps(result,indent=2))
    if result.get('errors'):raise SystemExit(1)
