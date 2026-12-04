"""Prepare/verify a bounded original-Akina terrain reference; never launch/stage.

Only the separate explicitly authorized human-operated native wrapper may copy
the original ZIP and read-only logger to a fresh isolated profile. No canonical
geometry conversion or existing profile mutation is performed here.
"""
import argparse
import json
from pathlib import Path
import sys
import shutil

from p21_probe import dump, sha
from p21_runtime import load, assert_plain, fingerprints, check_retention, read_runtime_log
from p21_0405_runtime import VERSION, EXE_SHA256, validate_discovery, check_engine_records
from p21b_runtime import assert_protected, prior_bootstrap
from p2_runtime import protected_snapshot
from p24_forest_terrain import SOURCE, SOURCE_SHA256

ROOT=Path(__file__).resolve().parents[1]
PREP=ROOT/'reports/p24r_preparation'
EVIDENCE=ROOT/'reports/p24r_runtime01'
PLAN=EVIDENCE/'plan.local.json'
EXE=Path(r'D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe')
LOGGER=ROOT/'tools/nsjtP24rTerrainReference.lua'
PHASES=('Bootstrap','Reference')


def target_profile():return Path.home()/'BeamNG_P24R'/'terrain01'


def validate_shape(p,plan_path,phase):
    if phase not in PHASES or p['schema']!='nsjt-p24r-reference-1':raise ValueError('Only two original-reference gates exist')
    if Path(plan_path).resolve()!=PLAN.resolve():raise ValueError('Unexpected evidence plan')
    root=target_profile();current=root/'current'
    if p['profile']!=str(root) or p['effective_userpath']!=str(current):raise ValueError('Fresh P24R profile mismatch')
    if p['version']!=VERSION or p['executable_sha256']!=EXE_SHA256 or Path(p['executable'])!=EXE or Path(p['cwd'])!=EXE.parent:
        raise ValueError('Reviewed 0.40.5 native executable context mismatch')
    if p['argv']!=['-userpath',str(root),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener']:
        raise ValueError('Arguments differ from proven context')
    if p['source']!={'path':str(SOURCE),'sha256':SOURCE_SHA256}:raise ValueError('Only the original pinned Akina ZIP is allowed')
    logger_dest=current/'lua/ge/extensions/nsjtP24rTerrainReference.lua'
    if p['logger']['path']!=str(LOGGER) or p['logger']['destination']!=str(logger_dest):raise ValueError('Logger source/destination mismatch')
    if p.get('canonical_package') is not None or p.get('production_candidate') is not False:
        raise ValueError('This is original source inspection, not a canonical stage gate')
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
    for path in (root,current,session,logger_dest,LOGGER,EXE,SOURCE):assert_plain(path)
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
    if sha(EXE)!=EXE_SHA256 or sha(LOGGER)!=p['logger']['sha256']:raise ValueError('Executable/logger pin changed')
    check_retention(p['toolchain']);check_retention(p['retention']);check_engine_records(p['engine_code']);source_check(p['source_archives'])
    reference=load(p['preparation_protected_snapshot'])
    if phase=='Reference':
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


def prepare():
    if EVIDENCE.exists():raise ValueError('Preserve existing reference preparation')
    d=load(PREP/'discovery.local.json');install=validate_discovery(d)
    if Path(install['executable'])!=EXE:raise ValueError('Unexpected installed path')
    if target_profile().exists():raise ValueError('Fresh reference profile already exists')
    snapshot=load(PREP/'protected_reference.local.json')
    assert_protected(snapshot,protected_snapshot(d),d['global_ini'])
    retention=load(PREP/'retention_before.local.json');check_retention(retention)
    engine=load(PREP/'engine_before.local.json');check_engine_records(engine)
    sources=load(PREP/'sources_before.local.json');source_check(sources)
    paths=list((ROOT/'tools').glob('*.py'))+[ROOT/'tools'/name for name in
        ('p24r_native_reference.ps1','nsjtP24rTerrainReference.lua','p2_discover_runtime.ps1')]
    paths += [PREP/'discovery.local.json',PREP/'protected_reference.local.json']
    if not all(p.is_file() for p in paths):raise ValueError('Reference toolchain incomplete')
    EVIDENCE.mkdir(parents=True)
    baseline=PREP/'protected_reference.local.json'
    p={'schema':'nsjt-p24r-reference-1','status':'Prepared; no approvals, staging or game start',
       'version':VERSION,'executable':str(EXE),'executable_sha256':EXE_SHA256,'cwd':str(EXE.parent),
       'profile':str(target_profile()),'effective_userpath':str(target_profile()/'current'),
       'argv':['-userpath',str(target_profile()),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener'],
       'python_executable':sys.executable,'source':{'path':str(SOURCE),'sha256':SOURCE_SHA256},
       'logger':{'path':str(LOGGER),'sha256':sha(LOGGER),'destination':str(target_profile()/'current/lua/ge/extensions/nsjtP24rTerrainReference.lua')},
       'canonical_package':None,'production_candidate':False,
       'sessions':{phase:str(EVIDENCE/('session_'+phase.lower()+'01')) for phase in PHASES},
       'authorization':{phase:False for phase in PHASES},'launch_budget':{phase:0 for phase in PHASES},
       'reviews':{'Bootstrap':{'verified':False,'log_sha256':None,'protected_snapshot':None}},
       'preparation_protected_snapshot':str(baseline),'preparation_protected_sha256':sha(baseline),
       'allowed_identical_byte_ini':d['global_ini'],'source_archives':sources,'engine_code':engine,
       'retention':retention,'toolchain':fingerprints(paths),'approval_record':None,
       'human_scope':'Empty menu then conditional original Akina; manual GE read-only logger; no driving, editor, material changes or retry',
       'rights':'Unknown; private local technical experimentation only'}
    dump(PLAN,p);return preflight()


def collect(plan_path,phase):
    p=load(plan_path)
    if phase not in PHASES:raise ValueError('Unknown phase')
    session=Path(p['sessions'][phase]);current=Path(p['effective_userpath']);errors=[]
    result={'phase':phase,'errors':errors,'native_material_selection':'Unknown until actual direct TerrainBlock evidence reviewed'}
    for name,fn in [('sources',lambda:source_check(p['source_archives'])),('retention',lambda:check_retention(p['retention'])),
                    ('toolchain',lambda:check_retention(p['toolchain'])),('engine',lambda:check_engine_records(p['engine_code']))]:
        try:result[name]=fn() or True
        except Exception as e:errors.append(name+': '+str(e))
    result['active_archives']=fingerprints(list((current/'mods').glob('*.zip')))
    expected=[] if phase=='Bootstrap' else [{'path':str(current/'mods/gameproject_akina_day_dry.zip'),'sha256':SOURCE_SHA256}]
    if result['active_archives']!=expected:errors.append('Unexpected active original-reference archives')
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
    if phase=='Reference':
        if not Path(p['logger']['destination']).is_file() or sha(p['logger']['destination'])!=p['logger']['sha256']:
            errors.append('Staged read-only logger missing/changed')
        log=session/'runtime/beamng.log'
        text=read_runtime_log(log) if log.is_file() else ''
        observations=[line for line in text.splitlines() if 'P24R_REFERENCE' in line]
        dump(session/'logger_lines.local.json',observations)
        result['logger_record_lines']=len(observations)
        if not observations:result['observation_status']='Unknown; logger output absent; no retry authorized'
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
