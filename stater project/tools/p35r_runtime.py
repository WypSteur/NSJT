"""Fresh read-only Forest witness gates; no profile creation/staging/launch here."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

from p21_probe import sha
from p21_runtime import load, assert_plain, fingerprints, check_retention, read_runtime_log
from p21b_runtime import assert_protected
from p2_runtime import protected_snapshot, isolated_path
from p31r0406_version import EXE, EXE_SHA256, VERSION, validate_discovery, prior_bootstrap
from p31r0406_runtime import discovery_shell
from p31_storage_gate import check_capacity
from p35i_runtime import evaluate_log, dump
import p35r_forest

ROOT=Path(__file__).resolve().parents[1]
BUILD=Path(r'D:\NotSoJapanToge_Geodata\p35r\forest05')
PROFILE=Path(r'D:\NotSoJapanToge_Runtime\forest_rotation01')
EVIDENCE=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p35r_forest02')
PLAN=EVIDENCE/'plan.local.json'
QA=Path(r'D:\NotSoJapanToge_Geodata\p35r\qa01\runtime_review03.json')
PHASES=('Bootstrap','Witness')
OWNED=('p35r_runtime.py','p35r_native.ps1','p35r_forest.py','p35r_forest_logger.lua')
MUTABLE={'authorization','launch_budget','approval','reviews','status'}


def immutable(p): return {k:v for k,v in p.items() if k not in MUTABLE}


def validate_build():
    m=load(BUILD/'manifest.json'); package=BUILD/'nsjt_p35r_forest.zip'
    check_retention([{'path':p,'sha256':h} for p,h in m.get('inputs',{}).items()])
    if sha(package)!=m['package_sha256'] or package.stat().st_size!=m['package_bytes']:raise ValueError('Witness package changed')
    with zipfile.ZipFile(package) as z:
        names=z.namelist()
        if len(names)!=len(set(names)) or set(names)!=set(m['members']):raise ValueError('Witness closure changed')
        for name,digest in m['members'].items():
            if hashlib.sha256(z.read(name)).hexdigest()!=digest:raise ValueError('Witness member changed')
            if not name.startswith(('levels/not_so_japan_toge/','lua/ge/extensions/nsjtP35rForest.')):raise ValueError('Unexpected witness namespace')
        embedded=json.loads(z.read('lua/ge/extensions/nsjtP35rForest.contract.json'))
        if embedded['witnesses']!=m['witnesses'] or embedded['total_forest_items']!=18:raise ValueError('Witness contract mismatch')
        if z.read('lua/ge/extensions/nsjtP35rForest.lua')!=(ROOT/'tools/p35r_forest_logger.lua').read_bytes():raise ValueError('Logger changed since packaging')
    if m['source_zip_runtime_dependencies'] or len(m['witnesses'])!=6:raise ValueError('Unreviewed witness scope')
    return m


def validate_qa():
    q=load(QA); rows=q.get('code',[])
    required={str(ROOT/'tools'/n) for n in OWNED}|{str(ROOT/'tests/test_p35r_runtime.py'),str(ROOT/'tests/test_p35r_forest.py')}
    if q.get('verdict')!='Passed' or not required.issubset({r['path'] for r in rows}):raise ValueError('Exact independent runtime review required')
    check_retention(rows); m=validate_build()
    if q.get('package_sha256')!=m['package_sha256'] or q.get('manifest_sha256')!=sha(BUILD/'manifest.json'):raise ValueError('QA not bound to witness package')


def capacity(p,staged=False):
    r=check_capacity({d:shutil.disk_usage(d+'\\').free for d in ('C:','D:')},'D:',p['package']['size_bytes'],staged)
    if not r['passed']:raise ValueError('C:/D: declared capacity reserves failed')
    return r


def prepare():
    if EVIDENCE.exists() or PROFILE.exists():raise ValueError('Fresh evidence and profile required')
    validate_qa(); m=validate_build()
    pins=[{'path':r['path'],'sha256':r['sha256']} for r in load(ROOT/'reports/p33_verification03/baseline_integrity.local.json')['checks']]
    if len(pins)!=15:raise ValueError('Explicit original/accepted pin coverage required')
    check_retention(pins)
    for p in (PROFILE,EVIDENCE,BUILD):assert_plain(p)
    EVIDENCE.mkdir(parents=True)
    discovery=EVIDENCE/'discovery.local.json'
    subprocess.run([discovery_shell(),'-NoProfile','-File',str(ROOT/'tools/p2_discover_runtime.ps1'),'-OutputPath',str(discovery)],check=True,capture_output=True)
    d=load(discovery); install=validate_discovery(d)
    isolated_path(PROFILE,d['normal_profile'],install['install_root']);isolated_path(PROFILE,EVIDENCE,install['install_root'])
    snapshot=protected_snapshot(d); dump(EVIDENCE/'protected_reference.local.json',snapshot)
    historical=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p35i_runtime01\session_integrated01')
    previous=load(historical/'protected_after.local.json')
    before={r['path']:r['sha256'] for r in previous['files']};after={r['path']:r['sha256'] for r in snapshot['files']}
    dump(EVIDENCE/'historical_drift.local.json',{'reference':str(historical/'protected_after.local.json'),
         'changed':sorted(k for k in before.keys()&after.keys() if before[k]!=after[k]),
         'added':sorted(after.keys()-before.keys()),'removed':sorted(before.keys()-after.keys()),
         'policy':'Retain history; no attribution or restoration. Current reviewed reference only.'})
    code=[ROOT/'tools'/n for n in OWNED]+[ROOT/'tests/test_p35r_runtime.py',ROOT/'tests/test_p35r_forest.py',QA]
    code += [ROOT/'tools'/n for n in ('p2_discover_runtime.ps1','p2_runtime.py','p21_runtime.py','p21b_runtime.py','p31r0406_version.py','p31r0406_runtime.py','p31_storage_gate.py','p35i_runtime.py')]
    p={'schema':'nsjt-p35r-forest-runtime/1','version':VERSION,'executable':str(EXE),'executable_sha256':EXE_SHA256,'cwd':str(EXE.parent),
       'python_executable':sys.executable,'profile':str(PROFILE),'effective_userpath':str(PROFILE/'current'),
       'argv':['-userpath',str(PROFILE),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener'],
       'package':{'path':str(BUILD/'nsjt_p35r_forest.zip'),'sha256':m['package_sha256'],'size_bytes':m['package_bytes'],
                  'destination':str(PROFILE/'current/mods/nsjt_p35r_forest.zip')},
       'contract':str(BUILD/'manifest.json'),'sessions':{k:str(EVIDENCE/('session_'+k.lower()+'01')) for k in PHASES},
       'discovery':str(discovery),'preparation_protected_snapshot':str(EVIDENCE/'protected_reference.local.json'),
       'allowed_identical_byte_ini':d['global_ini'],'sources_and_accepted':pins,
       'frozen_failed_session':fingerprints([f for f in historical.rglob('*') if f.is_file()]),
       'code':fingerprints(code),'preparation_pins':fingerprints([discovery,EVIDENCE/'protected_reference.local.json',BUILD/'manifest.json']),
       'authorization':{k:False for k in PHASES},'launch_budget':{k:0 for k in PHASES},'approval':None,
       'reviews':{'Bootstrap':{'verified':False,'log_sha256':None,'protected_snapshot':None,'protected_snapshot_sha256':None}},
       'status':'Prepared only; no staging/start authorized','scope':'18 Forest orientation witnesses only; no driving/camera/editor',
       'original_zip_runtime_dependency':False}
    dump(EVIDENCE/'capacity_preparation.local.json',capacity(p));dump(EVIDENCE/'scope.local.json',immutable(p));dump(PLAN,p)
    return {'plan':str(PLAN),'protected_files':len(snapshot['files']),'profile_created':False,'staged_or_launched':False,'package_sha256':m['package_sha256']}


def scope(p):
    if immutable(p)!=load(EVIDENCE/'scope.local.json'):raise ValueError('Frozen scope changed')
    expected={'schema':'nsjt-p35r-forest-runtime/1','version':VERSION,'executable':str(EXE),'executable_sha256':EXE_SHA256,
              'cwd':str(EXE.parent),'profile':str(PROFILE),'effective_userpath':str(PROFILE/'current'),'python_executable':sys.executable,
              'argv':['-userpath',str(PROFILE),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener'],
              'sessions':{k:str(EVIDENCE/('session_'+k.lower()+'01')) for k in PHASES}}
    if any(p.get(k)!=v for k,v in expected.items()):raise ValueError('Unreviewed native context')
    for key in ('sources_and_accepted','frozen_failed_session','code','preparation_pins'):check_retention(p[key])
    if sha(EXE)!=EXE_SHA256:raise ValueError('Executable changed')
    m=validate_build();r=p['package']
    if r!={'path':str(BUILD/'nsjt_p35r_forest.zip'),'sha256':m['package_sha256'],'size_bytes':m['package_bytes'],
           'destination':str(PROFILE/'current/mods/nsjt_p35r_forest.zip')}:raise ValueError('Unreviewed staging identity')
    for path in (PROFILE,PROFILE/'current',PROFILE/'current/mods',EVIDENCE,*map(Path,p['sessions'].values())):assert_plain(path)


def approval(p,phase,required=False):
    if phase not in PHASES or set(p['authorization'])!=set(PHASES) or set(p['launch_budget'])!=set(PHASES):raise ValueError('Unknown gate')
    if any(type(v)is not bool for v in p['authorization'].values()) or any(type(v)is not int or v not in (0,1) for v in p['launch_budget'].values()):raise ValueError('Invalid start budget')
    if not p['authorization'][phase]:
        if required or p['launch_budget'][phase]!=0:raise ValueError('Renewed explicit approval required')
        return
    r=p.get('approval')
    if not r or sha(r['path'])!=r['sha256']:raise ValueError('Exact approval record absent/changed')
    a=load(r['path'])
    if a.get('approved')is not True or a.get('scope_sha256')!=sha(EVIDENCE/'scope.local.json') or phase not in a.get('phases',[]) or p['launch_budget'][phase]!=1:raise ValueError('Approval outside exact scope')


def preflight(plan,phase,required=False):
    if Path(plan).resolve()!=PLAN or phase not in PHASES:raise ValueError('Unreviewed plan/phase')
    p=load(plan)
    if Path(p['sessions'][phase]).exists():raise ValueError('Consumed session; no retry')
    scope(p);approval(p,phase,required);capacity(p)
    reference=load(p['preparation_protected_snapshot'])
    if phase=='Bootstrap':
        if PROFILE.exists():raise ValueError('Fresh profile already exists')
    else:
        prior_bootstrap(p);review=p['reviews']['Bootstrap'];reference_path=Path(p['sessions']['Bootstrap'])/'protected_after.local.json'
        if review.get('protected_snapshot')!=str(reference_path) or review.get('protected_snapshot_sha256')!=sha(reference_path):raise ValueError('Exact bootstrap snapshot review required')
        reference=load(reference_path); mods=PROFILE/'current/mods'
        if not mods.is_dir() or {x.name for x in mods.iterdir()}!={'db.json'} or load(mods/'db.json').get('mods'):raise ValueError('Reviewed empty mods required')
        if (PROFILE/'current/lua').exists() or (PROFILE/'current/levels').exists():raise ValueError('Unexpected loose override')
    assert_protected(reference,protected_snapshot(load(p['discovery'])),p['allowed_identical_byte_ini'])
    return {'phase':phase,'authorized':p['authorization'][phase],'launch_budget':p['launch_budget'][phase],'status':'Read-only preflight Passed'}


def native_before(plan,phase):
    if Path(plan).resolve()!=PLAN or phase not in PHASES:raise ValueError('Unreviewed scope')
    p=load(plan);scope(p);s=Path(p['sessions'][phase]);validate_discovery(load(s/'discovery_before.local.json'))
    ref=p['preparation_protected_snapshot'] if phase=='Bootstrap' else p['reviews']['Bootstrap']['protected_snapshot']
    assert_protected(load(ref),load(s/'protected_before.local.json'),p['allowed_identical_byte_ini'])
    return {'status':'Native identity verified before profile/staging writes'}


def collect(plan,phase):
    if Path(plan).resolve()!=PLAN or phase not in PHASES:raise ValueError('Unreviewed collection')
    p=load(plan);s=Path(p['sessions'][phase]);exit_record=load(s/'exit.local.json');failures=[]
    scope(p);assert_protected(load(s/'protected_before.local.json'),load(s/'protected_after.local.json'),p['allowed_identical_byte_ini'])
    text=read_runtime_log(s/'runtime/beamng.log');failures+=evaluate_log(text,phase,p['effective_userpath'])
    if exit_record.get('ExitCode')!=0:failures.append('Native exit nonzero/unknown')
    mods=PROFILE/'current/mods';expected={'db.json'} if phase=='Bootstrap' else {'db.json','nsjt_p35r_forest.zip'}
    if not mods.is_dir() or {x.name for x in mods.iterdir()}!=expected:failures.append('Unexpected active mod set')
    database=load(mods/'db.json').get('mods',{})
    if (phase=='Bootstrap' and database) or (phase=='Witness' and len(database)!=1):failures.append('Unexpected mod database')
    if phase=='Witness':
        if sha(p['package']['destination'])!=p['package']['sha256']:failures.append('Staged bytes changed')
        result=p35r_forest.collect(p['contract'],s/'runtime/beamng.log')
        dump(s/'forest_result.local.json',result)
        if result.get('status')!='Passed':failures.append('Forest convention not established')
        failures+=result.get('failures',[])
    result={'phase':phase,'native_exit_code':exit_record.get('ExitCode'),'test_failures':failures,
            'acceptance':'Read-only witness only; no integrated or driving acceptance'}
    dump(s/'collection.local.json',result);return result


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('command',choices=['prepare','preflight','native-before','collect','capacity'])
    parser.add_argument('plan',nargs='?',default=str(PLAN));parser.add_argument('phase',nargs='?',choices=PHASES,default='Bootstrap')
    parser.add_argument('--require-approval',action='store_true');parser.add_argument('--staged',action='store_true');a=parser.parse_args()
    result=(prepare() if a.command=='prepare' else preflight(a.plan,a.phase,a.require_approval) if a.command=='preflight'
            else native_before(a.plan,a.phase) if a.command=='native-before' else collect(a.plan,a.phase) if a.command=='collect'
            else capacity(load(a.plan),a.staged))
    print(json.dumps(result))
    if a.command=='collect' and result['test_failures']:raise SystemExit(1)
