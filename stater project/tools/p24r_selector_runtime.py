"""Prepare/verify a bounded complete-Akina canonical candidate; never launch/stage.

Only the separate explicitly authorized human-operated native wrapper may copy
one self-contained generated ZIP to a fresh isolated profile. No existing profile mutation is performed here.
"""
import argparse
import json
from pathlib import Path
import sys
import shutil
import zipfile
import re

from p21_probe import dump, sha
from p21_runtime import load, assert_plain, fingerprints, check_retention, read_runtime_log
from p21_0405_runtime import VERSION, EXE_SHA256, validate_discovery, check_engine_records
from p21b_runtime import assert_protected, prior_bootstrap
from p2_runtime import protected_snapshot
from p24_forest_terrain import SOURCE, SOURCE_SHA256
from p24_build import release_gate

ROOT=Path(__file__).resolve().parents[1]
PREP=ROOT/'reports/p24r_selector_preparation'
EVIDENCE=ROOT/'reports/p24r_selector_runtime01'
PLAN=EVIDENCE/'plan.local.json'
EXE=Path(r'D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe')
BUILD=ROOT/'build/p24r_akina/release03'
LOGGER=ROOT/'tools/nsjtP24rCandidateReference.lua'
PHASES=('Bootstrap','Candidate')


def target_profile():return Path.home()/'BeamNG_P24R'/'akina02'


def validate_shape(p,plan_path,phase):
    if phase not in PHASES or p['schema']!='nsjt-p24r-selector-runtime-1':raise ValueError('Only two canonical candidate gates exist')
    if Path(plan_path).resolve()!=PLAN.resolve():raise ValueError('Unexpected evidence plan')
    root=target_profile();current=root/'current'
    if p['profile']!=str(root) or p['effective_userpath']!=str(current):raise ValueError('Fresh P24R profile mismatch')
    if p['version']!=VERSION or p['executable_sha256']!=EXE_SHA256 or Path(p['executable'])!=EXE or Path(p['cwd'])!=EXE.parent:
        raise ValueError('Reviewed 0.40.5 native executable context mismatch')
    if p['argv']!=['-userpath',str(root),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener']:
        raise ValueError('Arguments differ from proven context')
    package=Path(p['package']['path'])
    if p.get('original_zip_runtime_dependency') is not False or p.get('production_behavior_acceptance') is not False:
        raise ValueError('Canonical dry-freeroam gate only; no original ZIP runtime dependency or full behavior claim')
    if package.name!='not_so_japan_toge.zip' or package.parent!=BUILD or p['package']['destination']!=str(current/'mods/not_so_japan_toge.zip'):
        raise ValueError('Unexpected generated package or destination')
    if p['manifest']['path']!=str(BUILD/'manifest.json'):
        raise ValueError('Unexpected candidate manifest')
    if p['logger']['path']!=str(LOGGER) or p['logger']['destination']!=str(current/'lua/ge/extensions/nsjtP24rCandidateReference.lua'):
        raise ValueError('Unexpected candidate logger path')
    if p['preparation_protected_snapshot']!=str(PREP/'protected_reference.local.json'):
        raise ValueError('Unexpected current protected baseline path')
    if p['allowed_identical_byte_ini']!=load(PREP/'discovery.local.json')['global_ini']:
        raise ValueError('Only the reviewed global version INI timestamp exception is permitted')
    if p['python_executable']!=sys.executable:raise ValueError('Reviewed Python interpreter path changed')
    if set(p['sessions'])!=set(PHASES) or set(p['authorization'])!=set(PHASES) or set(p['launch_budget'])!=set(PHASES):
        raise ValueError('Unexpected gate set')
    if any(type(x) is not bool for x in p['authorization'].values()) or any(type(x) is not int or x not in (0,1) for x in p['launch_budget'].values()):
        raise ValueError('Explicit boolean approvals and zero/one budgets required')
    session=Path(p['sessions'][phase])
    if session!=EVIDENCE/('session_'+phase.lower()+'01'):raise ValueError('Unexpected session directory')
    for path in (root,current,session,package,Path(p['package']['destination']),LOGGER,Path(p['logger']['destination']),EXE,SOURCE):assert_plain(path)
    if session.exists():raise ValueError('Attempt record already exists; no retries')
    if phase=='Bootstrap' and root.exists():raise ValueError('Fresh profile already exists; no reuse')
    if p['reviews']['Bootstrap']['verified'] and p['reviews']['Bootstrap']['protected_snapshot']!=str(EVIDENCE/'session_bootstrap01/protected_after.local.json'):
        raise ValueError('Bootstrap review must use its actual protected-after evidence')


def source_check(rows):
    for row in rows:
        path=Path(row['path'])
        if not path.is_file() or sha(path)!=row['sha256'] or path.stat().st_size!=row['size_bytes'] or path.stat().st_mtime_ns!=row['mtime_ns']:
            raise ValueError('Immutable source archive changed: '+str(path))
    return len(rows)


def preflight(plan_path=PLAN,phase='Bootstrap'):
    p=load(plan_path);validate_shape(p,plan_path,phase)
    verify_preparation_scope(p)
    if sha(EXE)!=EXE_SHA256:raise ValueError('Executable pin changed')
    verify_package(p)
    if sha(LOGGER)!=p['logger']['sha256']:raise ValueError('Pinned read-only candidate logger changed')
    check_retention(p['toolchain']);check_retention(p['retention']);check_engine_records(p['engine_code']);source_check(p['source_archives'])
    reference=load(p['preparation_protected_snapshot'])
    if phase=='Candidate':
        prior_bootstrap(p)
        reference=load(p['reviews']['Bootstrap']['protected_snapshot'])
        mods=Path(p['effective_userpath'])/'mods'
        assert_plain(mods)
        if not mods.is_dir() or {x.name for x in mods.iterdir()}!={'db.json'} or load(mods/'db.json')['mods']:
            raise ValueError('Reviewed bootstrap mods are not empty')
        for directory in ('levels','lua'):
            if (Path(p['effective_userpath'])/directory).exists():raise ValueError('Unexpected loose override/logger before staging')
    if sha(p['preparation_protected_snapshot'])!=p['preparation_protected_sha256']:
        raise ValueError('Reviewed new protected baseline changed')
    # A fresh discovery is additionally required immediately before the native
    # wrapper mutates anything. This read-only preflight never reinterprets the
    # historical November9 baseline as current.
    assert_protected(reference,protected_snapshot(load(PREP/'discovery.local.json')),p['allowed_identical_byte_ini'])
    return {'status':'Read-only preflight passed','phase':phase,'authorized':p['authorization'][phase],
            'launch_budget':p['launch_budget'][phase],'staged_or_launched':False}


def verify_package(p):
    row=p['package'];path=Path(row['path'])
    if not path.is_file() or sha(path)!=row['sha256'] or path.stat().st_size!=row['size_bytes']:
        raise ValueError('Pinned candidate package changed')
    if sha(Path(p['manifest']['path']))!=p['manifest']['sha256']:
        raise ValueError('Pinned candidate manifest changed')
    with zipfile.ZipFile(path) as archive:
        names=archive.namelist()
        if not names or len(names)!=len(set(names)) or any(not x.startswith('levels/not_so_japan_toge/') or '..' in x.split('/') or '\\' in x for x in names):
            raise ValueError('Unexpected/duplicate/noncanonical package entries')
    return True


def verify_manifest(m):
    release_gate(m)
    if m.get('schema')!='nsjt-p24r-akina-selector-candidate-1' or m.get('source_sha256')!=SOURCE_SHA256 or m.get('level')!='not_so_japan_toge':
        raise ValueError('Unexpected source/candidate identity')
    if m.get('runtime_preparation_ready') is not True or m.get('runtime_ready') is not False or m.get('runtime_launched') is not False or m.get('native_acceptance')!='Unknown' or m.get('full_source_behavior_equivalent') is not False:
        raise ValueError('Candidate must remain statically prepared, native acceptance Unknown')
    if m.get('config',{}).get('controller')!='project-owned-scoped-read-only-freeroam' or m['config'].get('connectors') is not False:
        raise ValueError('Only scoped project dry-freeroam controller, no connectors')
    correction=m.get('selector_correction',{})
    if correction.get('source_package_sha256')!='12779e42a98376d5004e3024f0e539447d38cc91812f5357173ff8aed20cf612' or correction.get('changed_runtime_files')!=['levels/not_so_japan_toge/info.json'] or correction.get('geometry_scene_forest_unchanged') is not True or correction.get('native_selection_verified') is not False:
        raise ValueError('Only the reviewed UI-only selector correction is permitted')
    return True


def verify_preparation_scope(p):
    required={str(PREP/name) for name in ('discovery.local.json','protected_reference.local.json','sources_before.local.json','engine_before.local.json','retention_before.local.json')}
    rows=p.get('preparation_records',[])
    if len(rows)!=5 or {r['path'] for r in rows}!=required:raise ValueError('Exact five frozen preparation references required')
    check_retention(rows)
    for key,filename in [('source_archives','sources_before.local.json'),('engine_code','engine_before.local.json'),('retention','retention_before.local.json')]:
        if p.get(key)!=load(PREP/filename):raise ValueError('Preparation protection scope changed: '+key)
    return True


def classify_mission_load(text):
    loading=re.findall(r"Level loading: '([^']+)'",text)
    loaded=re.findall(r'Level loaded: ([^\s]+)',text)
    expected_loading='/levels/not_so_japan_toge/'
    expected_loaded='/levels/not_so_japan_toge/main.level.json'
    wrong=sorted(set([x for x in loading if x!=expected_loading]+[x for x in loaded if x!=expected_loaded]))
    failures=[]
    if loading!=[expected_loading]:failures.append('Expected canonical level-loading record exactly once; no fallback mission permitted')
    if loaded!=[expected_loaded]:failures.append('Expected canonical level-loaded record exactly once; no fallback mission permitted')
    return {'level_loading_records':loading,'level_loaded_records':loaded,'wrong_levels':wrong,'canonical_mission_loaded_once':not failures,'mission_failures':failures}


def prepare(build_dir=BUILD):
    if Path(build_dir).resolve()!=BUILD.resolve():raise ValueError('Only reviewed release03 candidate supported')
    if EVIDENCE.exists():raise ValueError('Preserve existing candidate preparation')
    if target_profile().exists():raise ValueError('Fresh candidate profile already exists')
    manifest=BUILD/'manifest.json';m=load(manifest);verify_manifest(m);pkg=m['runtime_package']
    path=BUILD/pkg['path']
    if pkg['path']!='not_so_japan_toge.zip':raise ValueError('Unexpected manifest package')
    d=load(PREP/'discovery.local.json');install=validate_discovery(d)
    if Path(install['executable'])!=EXE:raise ValueError('Unexpected installed executable')
    snapshot=load(PREP/'protected_reference.local.json')
    assert_protected(snapshot,protected_snapshot(d),d['global_ini'])
    retention=load(PREP/'retention_before.local.json');check_retention(retention)
    engine=load(PREP/'engine_before.local.json');check_engine_records(engine)
    sources=load(PREP/'sources_before.local.json');source_check(sources)
    paths=list((ROOT/'tools').glob('*.py'))+[ROOT/'tools'/name for name in
        ('p24r_native_selector.ps1','p2_discover_runtime.ps1','nsjtP24rCandidateReference.lua')]
    paths+=list((ROOT/'tests').glob('test_p24r*.py'))
    paths += [PREP/'discovery.local.json',PREP/'protected_reference.local.json',manifest]
    if not all(x.is_file() for x in paths):raise ValueError('Candidate toolchain incomplete')
    baseline=PREP/'protected_reference.local.json'
    p={'schema':'nsjt-p24r-selector-runtime-1','status':'Prepared; no approvals, staging or game start',
       'version':VERSION,'executable':str(EXE),'executable_sha256':EXE_SHA256,'cwd':str(EXE.parent),
       'profile':str(target_profile()),'effective_userpath':str(target_profile()/'current'),
       'argv':['-userpath',str(target_profile()),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener'],
       'python_executable':sys.executable,
       'logger':{'path':str(LOGGER),'sha256':sha(LOGGER),'destination':str(target_profile()/'current/lua/ge/extensions/nsjtP24rCandidateReference.lua')},
       'manifest':{'path':str(manifest),'sha256':sha(manifest)},
       'package':{'path':str(path),'sha256':pkg['sha256'],'size_bytes':pkg['size_bytes'],
                  'destination':str(target_profile()/'current/mods/not_so_japan_toge.zip')},
       'original_zip_runtime_dependency':False,'production_behavior_acceptance':False,
       'sessions':{phase:str(EVIDENCE/('session_'+phase.lower()+'01')) for phase in PHASES},
       'authorization':{phase:False for phase in PHASES},'launch_budget':{phase:0 for phase in PHASES},
       'reviews':{'Bootstrap':{'verified':False,'log_sha256':None,'protected_snapshot':None}},
       'preparation_protected_snapshot':str(baseline),'preparation_protected_sha256':sha(baseline),
       'allowed_identical_byte_ini':d['global_ini'],'source_archives':sources,'engine_code':engine,
       'retention':retention,'toolchain':fingerprints(paths),'approval_record':None,
       'preparation_records':fingerprints([PREP/name for name in ('discovery.local.json','protected_reference.local.json','sources_before.local.json','engine_before.local.json','retention_before.local.json')]),
       'human_scope':'Empty menu then conditional complete Akina canonical candidate; spawns/scenery/forest/terrain/cautious driving; one pinned read-only GE capture then quit; no editor/material changes/retry',
       'rights':'Unknown; private local technical experimentation only'}
    verify_package(p)
    EVIDENCE.mkdir(parents=True);dump(PLAN,p)
    return preflight()


def collect(plan_path,phase):
    p=load(plan_path)
    if phase not in PHASES:raise ValueError('Unknown phase')
    session=Path(p['sessions'][phase]);current=Path(p['effective_userpath']);errors=[]
    result={'phase':phase,'errors':errors,'native_stage_acceptance':'Unknown until logs and human observations reviewed'}
    for name,fn in [('sources',lambda:source_check(p['source_archives'])),('retention',lambda:check_retention(p['retention'])),
                    ('toolchain',lambda:check_retention(p['toolchain'])),('engine',lambda:check_engine_records(p['engine_code']))]:
        try:result[name]=fn() or True
        except Exception as e:errors.append(name+': '+str(e))
    result['active_archives']=fingerprints(list((current/'mods').glob('*.zip')))
    expected=[] if phase=='Bootstrap' else [{'path':str(current/'mods/not_so_japan_toge.zip'),'sha256':p['package']['sha256']}]
    if result['active_archives']!=expected:errors.append('Unexpected active candidate archives')
    db=current/'mods/db.json'
    if db.is_file():
        shutil.copyfile(db,session/'mod_database.local.json')
        result['mod_database_sha256']=sha(db)
    captures=[]
    for image in sorted((current/'screenshots').rglob('*.png')):
        assert_plain(image)
        destination=session/'screenshots'/(sha(image)+'.png')
        destination.parent.mkdir(parents=True,exist_ok=True)
        if not destination.exists():shutil.copyfile(image,destination)
        if sha(destination)!=sha(image):errors.append('Screenshot copy integrity failed')
        captures.append({'source':str(image),'copy':str(destination),'sha256':sha(image)})
    dump(session/'screenshots.local.json',captures)
    try:verify_package(p)
    except Exception as e:errors.append('package: '+str(e))
    if phase=='Candidate':
        log=session/'runtime/beamng.log'
        text=read_runtime_log(log) if log.is_file() else ''
        missions=classify_mission_load(text)
        result['original_source_level_loaded']=any(path.startswith('/levels/'+name+'/') for path in missions['level_loading_records']+missions['level_loaded_records'] for name in ('gameproject_akina_day_dry','gameproject_akagi'))
        if result['original_source_level_loaded']:result.setdefault('test_failures',[]).append('Unexpected original source mission detected')
        result['observation_status']='Unknown until complete-stage native evidence and human observations reviewed'
        if not Path(p['logger']['destination']).is_file() or sha(Path(p['logger']['destination']))!=p['logger']['sha256']:
            errors.append('Staged read-only candidate logger changed/missing')
        lines=[x for x in text.splitlines() if '|GELua.nsjtP24rCandidateReference.P24R_CANDIDATE|' in x]
        dump(session/'candidate_logger_lines.local.json',lines)
        records=[]
        for line in lines:
            payload=line.split('| ',1)[-1]
            if payload.startswith('{'):
                try:records.append(json.loads(payload))
                except ValueError:errors.append('Malformed candidate logger JSON')
        result['candidate_capture_records']=len(records)
        result['candidate_capture_complete']=any('P24R_CANDIDATE_CAPTURE_COMPLETE' in x for x in lines)
        if len(records)!=1 or not result['candidate_capture_complete'] or any('REFUSED' in x for x in lines):result.setdefault('test_failures',[]).append('Missing/duplicate/refused/incomplete candidate capture; no retry')
        dump(session/'candidate_observation.local.json',records)
        result.update(missions)
        result['test_failures']=result.get('test_failures',[])+result.pop('mission_failures')
        result['native_gate_status']='Failed' if result['test_failures'] else 'Unknown until human and runtime material/terrain/forest observations reviewed'
    dump(session/'integrity_closure.local.json',result)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True);sub.add_parser('prepare')
    for command in ('preflight','collect'):
        p=sub.add_parser(command);p.add_argument('plan',type=Path);p.add_argument('phase',choices=PHASES)
    args=parser.parse_args()
    result=prepare() if args.command=='prepare' else {'preflight':preflight,'collect':collect}[args.command](args.plan,args.phase)
    print(json.dumps(result,indent=2))
    if result.get('errors'):raise SystemExit(1)
