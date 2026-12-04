"""Fresh read-only ray-comparison gates. No staging or game start from Python."""
from pathlib import Path
import argparse
import json
import shutil
import subprocess
import sys

import p35ri_runtime as base
import p35rr_probe as probe

ROOT = base.ROOT
PROFILE = Path(r'D:\NotSoJapanToge_Runtime\rural_ray01')
EVIDENCE = Path(r'D:\NotSoJapanToge_RuntimeEvidence\p35rr_rays01')
PLAN = EVIDENCE/'plan.local.json'
CONTRACT = probe.OUT/'contract.json'
LOGGER = ROOT/'tools/nsjtP35RRays.lua'
QA = probe.OUT/'independent_qa01/review.json'
PHASES = ('Bootstrap','Observation')
MUTABLE = base.MUTABLE
OWNED = ('p35rr_runtime.py','p35rr_probe.py','p35rr_native.ps1','nsjtP35RRays.lua')
load, dump, sha = base.load, base.dump, base.sha


def immutable(p):
    return {k:v for k,v in p.items() if k not in MUTABLE}


def validate_inputs():
    base.validate_build()
    if sha(base.BUILD/'not_so_japan_toge.zip') != probe.PACKAGE_SHA:
        raise ValueError('Unchanged integrated package required')
    if load(CONTRACT) != probe.make_contract():
        raise ValueError('Exact deterministic comparison contract required')
    qa = load(QA)
    required = {str(ROOT/'tools'/n) for n in OWNED}|{str(ROOT/'tests/test_p35rr_probe.py')}
    if qa.get('verdict') != 'Passed' or not required.issubset({r['path'] for r in qa.get('code',[])}):
        raise ValueError('Independent exact toolchain QA required')
    base.check_retention(qa['code'])
    if qa.get('package_sha256') != probe.PACKAGE_SHA or qa.get('contract_sha256') != sha(CONTRACT):
        raise ValueError('QA does not cover exact package/contract')


def prepare():
    if EVIDENCE.exists() or PROFILE.exists():
        raise ValueError('Fresh profile/evidence required')
    validate_inputs()
    old = load(base.PLAN)
    if any(old['authorization'].values()) or any(old['launch_budget'].values()):
        raise ValueError('Prior starts must remain consumed')
    for path in (PROFILE,EVIDENCE,CONTRACT,LOGGER):
        base.assert_plain(path)
    EVIDENCE.mkdir(parents=True)
    discovery = EVIDENCE/'discovery.local.json'
    subprocess.run([base.discovery_shell(),'-NoProfile','-File',str(ROOT/'tools/p2_discover_runtime.ps1'),'-OutputPath',str(discovery)],check=True)
    d = load(discovery)
    install = base.validate_discovery(d)
    base.isolated_path(PROFILE,d['normal_profile'],install['install_root'])
    base.isolated_path(PROFILE,EVIDENCE,install['install_root'])
    snapshot = base.protected_snapshot(d)
    dump(EVIDENCE/'protected_reference.local.json',snapshot)
    previous = Path(old['sessions']['Integrated'])/'protected_after.local.json'
    old_files={r['path']:r for r in load(previous)['files']}
    new_files={r['path']:r for r in snapshot['files']}
    dump(EVIDENCE/'historical_protected_comparison.local.json',{
        'previous':str(previous),'changed':[k for k in old_files.keys()&new_files.keys() if old_files[k]['sha256']!=new_files[k]['sha256']],
        'added':sorted(new_files.keys()-old_files.keys()),'removed':sorted(old_files.keys()-new_files.keys()),
        'policy':'Current reviewed baseline; no restoration or attribution of historical drift'})
    current=PROFILE/'current'
    engine_root=base.EXE.parents[1]/'lua/ge'
    engine=[engine_root/'ge_utils.lua',engine_root/'extensions/editor/rayCastTest.lua',engine_root/'extensions/mcp/tools/scene.lua']
    p={
        'schema':'nsjt-p35rr-runtime/1','version':base.VERSION,'executable':str(base.EXE),'executable_sha256':base.EXE_SHA256,
        'cwd':str(base.EXE.parent),'python_executable':sys.executable,'profile':str(PROFILE),'effective_userpath':str(current),
        'argv':['-userpath',str(PROFILE),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener'],
        'package':{'path':str(base.BUILD/'not_so_japan_toge.zip'),'sha256':probe.PACKAGE_SHA,'size_bytes':(base.BUILD/'not_so_japan_toge.zip').stat().st_size,'destination':str(current/'mods/not_so_japan_toge.zip')},
        'logger':{'path':str(LOGGER),'sha256':sha(LOGGER),'destination':str(current/'lua/ge/extensions/nsjtP35RRays.lua')},
        'contract':{'path':str(CONTRACT),'sha256':sha(CONTRACT),'destination':str(current/'lua/ge/extensions/nsjtP35RRays.contract.json')},
        'sessions':{k:str(EVIDENCE/('session_'+k.lower()+'01')) for k in PHASES},
        'discovery':str(discovery),'preparation_protected_snapshot':str(EVIDENCE/'protected_reference.local.json'),
        'allowed_identical_byte_ini':d['global_ini'],'sources_and_accepted':old['sources_and_accepted'],
        'frozen_native_reference':old['frozen_native_reference']+base.fingerprints([f for f in base.EVIDENCE.rglob('*') if f.is_file()])
            +base.fingerprints([Path(old[k]['destination']) for k in ('package','logger','contract')]),
        'code':old['code']+base.fingerprints([ROOT/'tools'/n for n in OWNED]+[ROOT/'tests/test_p35rr_probe.py',QA]),
        'engine_code':base.fingerprints(engine),
        'preparation_pins':base.fingerprints([CONTRACT,discovery,EVIDENCE/'protected_reference.local.json',QA]),
        'authorization':{k:False for k in PHASES},'launch_budget':{k:0 for k in PHASES},'approval':None,
        'reviews':{'Bootstrap':{'verified':False,'log_sha256':None,'protected_snapshot':None,'protected_snapshot_sha256':None}},
        'original_zip_runtime_dependency':False,'scope':'Unchanged complete world; one read-only20query/3method capture; no driving/editor/camera/collision mutation',
        'status':'Prepared only; no staging/start authorized',
    }
    for k in ('sources_and_accepted','frozen_native_reference','code','engine_code','preparation_pins'):
        base.check_retention(p[k])
    dump(EVIDENCE/'capacity_preparation.local.json',capacity(p))
    dump(EVIDENCE/'scope.local.json',immutable(p))
    dump(PLAN,p)
    return {'plan':str(PLAN),'staged_or_launched':False,'profile_created':False,'protected_files':len(snapshot['files'])}


def scope(p):
    if immutable(p) != load(EVIDENCE/'scope.local.json'):
        raise ValueError('Frozen comparison scope changed')
    expected={'schema':'nsjt-p35rr-runtime/1','version':base.VERSION,'executable':str(base.EXE),'executable_sha256':base.EXE_SHA256,
        'cwd':str(base.EXE.parent),'python_executable':sys.executable,'profile':str(PROFILE),'effective_userpath':str(PROFILE/'current'),
        'argv':['-userpath',str(PROFILE),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener'],
        'sessions':{k:str(EVIDENCE/('session_'+k.lower()+'01')) for k in PHASES},'original_zip_runtime_dependency':False}
    if any(p.get(k)!=v for k,v in expected.items()):
        raise ValueError('Unreviewed native context')
    for k in ('sources_and_accepted','frozen_native_reference','code','engine_code','preparation_pins'):
        base.check_retention(p[k])
    if sha(base.EXE)!=base.EXE_SHA256:
        raise ValueError('Executable changed')
    validate_inputs()
    for key,source,target in (
        ('package',base.BUILD/'not_so_japan_toge.zip',PROFILE/'current/mods/not_so_japan_toge.zip'),
        ('logger',LOGGER,PROFILE/'current/lua/ge/extensions/nsjtP35RRays.lua'),
        ('contract',CONTRACT,PROFILE/'current/lua/ge/extensions/nsjtP35RRays.contract.json')):
        row=p[key]
        if row['path']!=str(source) or row['destination']!=str(target) or sha(source)!=row['sha256']:
            raise ValueError('Unreviewed staging identity')
    for path in (PROFILE,PROFILE/'current',PROFILE/'current/mods',PROFILE/'current/lua',EVIDENCE,*[Path(v) for v in p['sessions'].values()]):
        base.assert_plain(path)


def approval(p,phase,required=False):
    if set(p['authorization'])!=set(PHASES) or set(p['launch_budget'])!=set(PHASES):
        raise ValueError('Unexpected phases')
    if any(type(v) is not bool for v in p['authorization'].values()) or any(type(v) is not int or v not in (0,1) for v in p['launch_budget'].values()):
        raise ValueError('Invalid budgets')
    if not p['authorization'][phase]:
        if required or p['launch_budget'][phase]!=0:
            raise ValueError('Renewed exact runtime approval required')
        return
    record=p.get('approval')
    if not record or sha(record['path'])!=record['sha256']:
        raise ValueError('Missing/changed approval record')
    a=load(record['path'])
    if a.get('approved') is not True or a.get('scope_sha256')!=sha(EVIDENCE/'scope.local.json') or phase not in a.get('phases',[]) or p['launch_budget'][phase]!=1:
        raise ValueError('Exact one-start scope not approved')


def capacity(p,staged=False):
    return base.capacity(p,staged)


def preflight(plan,phase,approved=False):
    if Path(plan).resolve()!=PLAN or phase not in PHASES:
        raise ValueError('Unreviewed plan/phase')
    p=load(plan)
    if Path(p['sessions'][phase]).exists():
        raise ValueError('Consumed session; no retry')
    scope(p);approval(p,phase,approved);capacity(p)
    reference=p['preparation_protected_snapshot']
    if phase=='Bootstrap':
        if PROFILE.exists():raise ValueError('Fresh profile already exists')
    else:
        base.prior_bootstrap(p)
        review=p['reviews']['Bootstrap'];expected=Path(p['sessions']['Bootstrap'])/'protected_after.local.json'
        if review.get('protected_snapshot')!=str(expected) or review.get('protected_snapshot_sha256')!=sha(expected):
            raise ValueError('Reviewed exact Bootstrap snapshot required')
        reference=str(expected)
        mods=PROFILE/'current/mods'
        if not mods.is_dir() or {f.name for f in mods.iterdir()}!={'db.json'} or load(mods/'db.json').get('mods'):
            raise ValueError('Reviewed empty mods required')
        if (PROFILE/'current/lua').exists() or (PROFILE/'current/levels').exists():
            raise ValueError('Unexpected loose override')
    base.assert_protected(load(reference),base.protected_snapshot(load(p['discovery'])),p['allowed_identical_byte_ini'])
    return {'phase':phase,'status':'Read-only preflight passed','authorized':p['authorization'][phase],'launch_budget':p['launch_budget'][phase]}


def native_before(plan,phase):
    if Path(plan).resolve()!=PLAN or phase not in PHASES:raise ValueError('Unreviewed context')
    p=load(plan);scope(p);s=Path(p['sessions'][phase])
    base.validate_discovery(load(s/'discovery_before.local.json'))
    reference=p['preparation_protected_snapshot'] if phase=='Bootstrap' else p['reviews']['Bootstrap']['protected_snapshot']
    base.assert_protected(load(reference),load(s/'protected_before.local.json'),p['allowed_identical_byte_ini'])
    return {'status':'Fresh native context verified before profile/staging writes'}


def collect(plan,phase):
    if Path(plan).resolve()!=PLAN or phase not in PHASES:raise ValueError('Unreviewed collection')
    p=load(plan);s=Path(p['sessions'][phase]);failures=[]
    native_exit=load(s/'exit.local.json').get('ExitCode')
    if native_exit!=0:failures.append('Native exit nonzero/unknown')
    scope(p)
    base.assert_protected(load(s/'protected_before.local.json'),load(s/'protected_after.local.json'),p['allowed_identical_byte_ini'])
    text=base.read_runtime_log(s/'runtime/beamng.log')
    failures+=base.evaluate_log(text,'Bootstrap' if phase=='Bootstrap' else 'Integrated',p['effective_userpath'])
    mods=PROFILE/'current/mods'
    expected={'db.json'} if phase=='Bootstrap' else {'db.json','not_so_japan_toge.zip'}
    if not mods.is_dir() or {f.name for f in mods.iterdir()}!=expected:failures.append('Unexpected active package set')
    database=load(mods/'db.json').get('mods',{})
    if phase=='Bootstrap' and database:failures.append('Bootstrap mods not empty')
    if phase=='Observation':
        if len(database)!=1:failures.append('Exactly one generated active package required')
        for k in ('package','logger','contract'):
            if sha(p[k]['destination'])!=p[k]['sha256']:failures.append('Staged hash changed: '+k)
        diagnostic=probe.evaluate(text,load(CONTRACT),native_exit)
        dump(s/'ray_comparison.local.json',diagnostic)
        failures+=diagnostic['failures']
    result={'phase':phase,'native_exit_code':native_exit,'test_failures':failures,
        'acceptance':'Read-only capture only; cause pending review, driving not tested'}
    dump(s/'collection.local.json',result)
    return result


if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('command',choices=['prepare','preflight','native-before','collect','capacity'])
    a.add_argument('plan',nargs='?',default=str(PLAN));a.add_argument('phase',nargs='?',default='Bootstrap',choices=PHASES)
    a.add_argument('--require-approval',action='store_true');a.add_argument('--staged',action='store_true');n=a.parse_args()
    print(json.dumps(prepare() if n.command=='prepare' else preflight(n.plan,n.phase,n.require_approval) if n.command=='preflight'
        else native_before(n.plan,n.phase) if n.command=='native-before' else collect(n.plan,n.phase) if n.command=='collect'
        else capacity(load(n.plan),n.staged)))
