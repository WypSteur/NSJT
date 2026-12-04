"""Guarded diagnostic plan/evidence only. Never stage mods or start BeamNG."""
from pathlib import Path
import argparse,json,re,shutil,subprocess,sys
from p33_pipeline import ROOT,sha,load
from p30_backend import json_bytes
from p21_runtime import assert_plain,check_retention,read_runtime_log,fingerprints
from p21b_runtime import assert_protected
from p2_runtime import protected_snapshot,isolated_path
from p31r0406_version import EXE,EXE_SHA256,VERSION,validate_discovery,prior_bootstrap
from p31_storage_gate import check_capacity
from p31r0406_runtime import discovery_shell

BUILD=Path(r'D:\NotSoJapanToge_Geodata\p34\fixture03')
PROFILE=Path(r'D:\NotSoJapanToge_Runtime\terrain_transform01')
EVIDENCE=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p34_terrain02')
PLAN=EVIDENCE/'plan.local.json'
LOGGER=ROOT/'tools/nsjtP34Terrain.lua'
PHASES=('Bootstrap','Diagnostic')
QA=ROOT/'reports/p34_qa01/final_review03.local.json'


def dump(p,value):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(json_bytes(value))


def validate_fixture():
    m=load(BUILD/'manifest.json');check_retention([{'path':p,'sha256':d} for p,d in m['inputs'].items()])
    z=BUILD/'nsjt_p34_terrain.zip'
    if sha(z)!=m['package_sha256'] or z.stat().st_size!=m['package_bytes']:raise ValueError('Pinned fixture package changed')
    import zipfile
    with zipfile.ZipFile(z) as archive:
        if set(archive.namelist())!=set(m['files']):raise ValueError('Diagnostic package member set changed')
        import hashlib
        if any(hashlib.sha256(archive.read(n)).hexdigest()!=d for n,d in m['files'].items()):raise ValueError('Diagnostic member changed')
    return m


def capacity(p,staged=False):
    result=check_capacity({d:shutil.disk_usage(d+'\\').free for d in ('C:','D:')},'D:',p['package']['size_bytes'],staged)
    if not result['passed']:raise ValueError('Capacity reserve failed: '+json.dumps(result))
    return result


def prepare():
    if EVIDENCE.exists() or PROFILE.exists():raise ValueError('Fresh plan/profile required; no retry or overwrite')
    for path in (EVIDENCE,PROFILE,BUILD,LOGGER):assert_plain(path)
    qa=load(QA)
    required={str(ROOT/'tools'/n) for n in ('p34_fixture.py','p34_runtime.py','p34_native.ps1','nsjtP34Terrain.lua')}
    if qa.get('verdict')!='Passed' or not required.issubset({r['path'] for r in qa.get('code',[])}):raise ValueError('Independent exact-toolchain review required')
    check_retention(qa['code'])
    m=validate_fixture();EVIDENCE.mkdir(parents=True)
    discovery=EVIDENCE/'discovery.local.json'
    subprocess.run([discovery_shell(),'-NoProfile','-File',str(ROOT/'tools/p2_discover_runtime.ps1'),'-OutputPath',str(discovery)],check=True,stdout=subprocess.PIPE)
    d=load(discovery);install=validate_discovery(d)
    isolated_path(PROFILE,d['normal_profile'],install['install_root']);isolated_path(PROFILE,EVIDENCE,install['install_root'])
    snapshot=protected_snapshot(d);dump(EVIDENCE/'protected_reference.local.json',snapshot)
    old_path=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p31s_runtime01\session_crossing01\protected_after.local.json')
    if old_path.is_file():
        old={r['path']:r for r in load(old_path)['files']};new={r['path']:r for r in snapshot['files']}
        dump(EVIDENCE/'historical_protected_comparison.local.json',{'historical_reference':str(old_path),
            'changed':[p for p in old.keys()&new.keys() if old[p]['sha256']!=new[p]['sha256']],
            'added':sorted(new.keys()-old.keys()),'removed':sorted(old.keys()-new.keys()),
            'policy':'New current reference, no restoration or attribution. Historical snapshots retained.'})
    baseline=load(ROOT/'reports/p33_verification03/baseline_integrity.local.json')
    pins=[{'path':r['path'],'sha256':r['sha256']} for r in baseline['checks']]
    check_retention(pins)
    code=[ROOT/'tools'/name for name in ('p34_fixture.py','p34_runtime.py','p34_native.ps1','nsjtP34Terrain.lua',
          'p2_discover_runtime.ps1','p2_runtime.py','p21_runtime.py','p21b_runtime.py','p31r0406_version.py','p31r0406_runtime.py','p31_storage_gate.py')]
    code+=list((ROOT/'tests').glob('test_p34*.py'))+[QA]
    p={'schema':'nsjt-p34-runtime/1','version':VERSION,'executable':str(EXE),'executable_sha256':EXE_SHA256,'cwd':str(EXE.parent),
       'python_executable':sys.executable,'profile':str(PROFILE),'effective_userpath':str(PROFILE/'current'),
       'argv':['-userpath',str(PROFILE),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener'],
       'package':{'path':str(BUILD/'nsjt_p34_terrain.zip'),'sha256':m['package_sha256'],'size_bytes':m['package_bytes'],
                  'destination':str(PROFILE/'current/mods/nsjt_p34_terrain.zip')},
       'logger':{'path':str(LOGGER),'sha256':sha(LOGGER),'destination':str(PROFILE/'current/lua/ge/extensions/nsjtP34Terrain.lua')},
       'sessions':{k:str(EVIDENCE/('session_'+k.lower()+'01')) for k in PHASES},
       'preparation_protected_snapshot':str(EVIDENCE/'protected_reference.local.json'),'allowed_identical_byte_ini':d['global_ini'],
       'sources_and_accepted':pins,'code':fingerprints(code),'discovery':str(discovery),
       'preparation_pins':fingerprints([discovery,EVIDENCE/'protected_reference.local.json',BUILD/'manifest.json']),
       'authorization':{k:False for k in PHASES},'launch_budget':{k:0 for k in PHASES},'approval':None,
       'reviews':{'Bootstrap':{'verified':False,'log_sha256':None,'protected_snapshot':None}},
       'scope':'Four source-equivalent flat terrains +five omitted-default witnesses; no roads/driving/editor; manual read-only capture and four camera-only view targets',
       'original_zip_runtime_dependency':False,'status':'Prepared only; no exact runtime authorization recorded'}
    c=capacity(p)
    if not c['passed']:raise ValueError('Capacity reserve failed')
    immutable={k:v for k,v in p.items() if k not in ('authorization','launch_budget','approval','reviews','status')}
    dump(EVIDENCE/'scope.local.json',immutable)
    dump(EVIDENCE/'capacity_preparation.local.json',c);dump(PLAN,p)
    return {'plan':str(PLAN),'package_sha256':p['package']['sha256'],'logger_sha256':p['logger']['sha256'],'profile_created':False,'launch_performed':False,'protected_files':len(snapshot['files'])}


def scope(p):
    frozen=load(EVIDENCE/'scope.local.json')
    if {k:v for k,v in p.items() if k not in ('authorization','launch_budget','approval','reviews','status')}!=frozen:
        raise ValueError('Frozen diagnostic scope changed')
    if p['schema']!='nsjt-p34-runtime/1' or p['profile']!=str(PROFILE) or p['effective_userpath']!=str(PROFILE/'current'):
        raise ValueError('Unreviewed profile/scope')
    expected={'executable':str(EXE),'executable_sha256':EXE_SHA256,'cwd':str(EXE.parent),'python_executable':sys.executable,'version':VERSION,
        'argv':['-userpath',str(PROFILE),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener'],
        'sessions':{k:str(EVIDENCE/('session_'+k.lower()+'01')) for k in PHASES}}
    if any(p.get(k)!=v for k,v in expected.items()):raise ValueError('Unreviewed native context')
    check_retention(p['sources_and_accepted']);check_retention(p['code']);check_retention(p['preparation_pins'])
    if sha(EXE)!=EXE_SHA256:raise ValueError('Installed executable changed')
    m=validate_fixture()
    if p['package']!={'path':str(BUILD/'nsjt_p34_terrain.zip'),'sha256':m['package_sha256'],'size_bytes':m['package_bytes'],'destination':str(PROFILE/'current/mods/nsjt_p34_terrain.zip')}:
        raise ValueError('Unreviewed package staging path')
    if p['logger']!={'path':str(LOGGER),'sha256':sha(LOGGER),'destination':str(PROFILE/'current/lua/ge/extensions/nsjtP34Terrain.lua')}:
        raise ValueError('Unreviewed logger staging path')
    for path in (PROFILE,PROFILE/'current',PROFILE/'current/mods',PROFILE/'current/mods/db.json',
                 p['package']['destination'],p['logger']['destination'],PROFILE/'current/screenshots',
                 EVIDENCE,BUILD,LOGGER,*[Path(x) for x in p['sessions'].values()]):assert_plain(path)


def verify_approval(p,phase):
    if set(p['authorization'])!=set(PHASES) or set(p['launch_budget'])!=set(PHASES):raise ValueError('Invalid authorization phases')
    if any(type(v) is not bool for v in p['authorization'].values()) or any(type(v) is not int or v not in (0,1) for v in p['launch_budget'].values()):
        raise ValueError('Invalid authorization/budget values')
    if not p['authorization'][phase]:return
    record=p.get('approval')
    if not record or not Path(record['path']).is_file() or sha(record['path'])!=record['sha256']:raise ValueError('Exact renewed approval record required')
    a=load(record['path'])
    if a.get('approved') is not True or a.get('scope_sha256')!=sha(EVIDENCE/'scope.local.json') or phase not in a.get('phases',[]) or p['launch_budget'][phase]!=1:
        raise ValueError('Approval does not cover this exact one-start scope')


def preflight(plan,phase):
    if Path(plan).resolve()!=PLAN or phase not in PHASES:raise ValueError('Unreviewed plan/phase')
    p=load(plan)
    if Path(p['sessions'][phase]).exists():raise ValueError('Consumed session; no retry')
    scope(p)
    verify_approval(p,phase)
    c=capacity(p)
    if not c['passed']:raise ValueError('Capacity reserve failed')
    reference=load(p['preparation_protected_snapshot'])
    if phase=='Bootstrap':
        if PROFILE.exists():raise ValueError('Fresh bootstrap profile already exists')
    else:
        prior_bootstrap(p);reference=load(p['reviews']['Bootstrap']['protected_snapshot'])
        mods=PROFILE/'current/mods'
        if not mods.is_dir() or {v.name for v in mods.iterdir()}!={'db.json'} or load(mods/'db.json').get('mods'):
            raise ValueError('Reviewed empty bootstrap mods required')
        if (PROFILE/'current/lua').exists() or (PROFILE/'current/levels').exists():raise ValueError('Unexpected loose override')
    assert_protected(reference,protected_snapshot(load(p['discovery'])),p['allowed_identical_byte_ini'])
    return {'phase':phase,'status':'Read-only preflight passed','authorized':p['authorization'][phase],'launch_budget':p['launch_budget'][phase]}


def native_before(plan,phase):
    """Check fresh native discovery after attempt consumption, before writes."""
    if Path(plan).resolve()!=PLAN or phase not in PHASES:raise ValueError('Unreviewed native evidence scope')
    p=load(plan);scope(p);s=Path(p['sessions'][phase])
    validate_discovery(load(s/'discovery_before.local.json'))
    reference=p['preparation_protected_snapshot'] if phase=='Bootstrap' else p['reviews']['Bootstrap']['protected_snapshot']
    assert_protected(load(reference),load(s/'protected_before.local.json'),p['allowed_identical_byte_ini'])
    return {'status':'Fresh native discovery and protected snapshot verified','profile_or_staging_modified':False}


def collect(plan,phase):
    if Path(plan).resolve()!=PLAN or phase not in PHASES:raise ValueError('Unreviewed collection scope')
    p=load(plan);scope(p);s=Path(p['sessions'][phase]);failures=[]
    assert_protected(load(s/'protected_before.local.json'),load(s/'protected_after.local.json'),p['allowed_identical_byte_ini'])
    text=read_runtime_log(s/'runtime/beamng.log')
    for token in ['Virtual Filesystem: user path: '+p['effective_userpath']+'\\ (Command line','build 312033','d3d12 render initialized',
                  'Steam not in use','SaveData cloud sync status: inactive','Command listener disabled']:
        if token not in text:failures.append('Missing native context evidence: '+token)
    if phase=='Bootstrap':
        if re.search(r'Level load(?:ing|ed):',text):failures.append('Bootstrap unexpectedly loaded a level')
        if load(PROFILE/'current/mods/db.json').get('mods'):failures.append('Bootstrap mods not empty')
    else:
        if 'P34_CAPTURE_COMPLETE|' not in text or 'P34_STOP|' in text:failures.append('Capture incomplete/refused; not automatically a game crash')
        from p31_native_health import classify_mission_load
        failures+=classify_mission_load(text)['mission_failures']
        if re.search(r'(?:Failed to load COLLADA|NoMesh|Error opening.*items\.level\.json)',text,re.I):failures.append('Native scene/shape import diagnostic; review log')
        mods=PROFILE/'current/mods'
        if {v.name for v in mods.iterdir()}!={'db.json','nsjt_p34_terrain.zip'}:failures.append('Unexpected active mod set')
        if sha(p['package']['destination'])!=p['package']['sha256'] or sha(p['logger']['destination'])!=p['logger']['sha256']:failures.append('Staged content changed')
    observations=[json.loads(v.split('P34_OBSERVATION|',1)[1]) for v in text.splitlines() if 'P34_OBSERVATION|' in v]
    if phase=='Diagnostic' and (len([r for r in observations if r.get('kind')=='terrain'])!=4 or len([r for r in observations if r.get('kind')=='default_witness'])!=5):
        failures.append('Expected four terrains and five default observations')
    images=[]
    for f in sorted((PROFILE/'current/screenshots').rglob('*')):
        if f.is_file():
            assert_plain(f);dest=s/'screenshots'/f.relative_to(PROFILE/'current/screenshots');dest.parent.mkdir(parents=True,exist_ok=True)
            assert_plain(dest)
            if dest.exists():raise ValueError('Collected screenshot already exists; preserve state')
            shutil.copyfile(f,dest);images.append({'path':str(dest),'sha256':sha(dest)})
    dump(s/'observations.local.json',observations);dump(s/'screenshots.local.json',images)
    result={'phase':phase,'test_failures':failures,'observations':len(observations),'screenshots':len(images),
        'scope':'Collection completeness/integrity only; query, rendering and contact acceptance require review','native_acceptance':'Unknown'}
    dump(s/'collection.local.json',result);return result


if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('command',choices=['prepare','preflight','native-before','collect','capacity']);a.add_argument('plan',nargs='?',default=str(PLAN));a.add_argument('phase',nargs='?',default='Bootstrap',choices=PHASES);n=a.parse_args()
    print(json.dumps(prepare() if n.command=='prepare' else preflight(n.plan,n.phase) if n.command=='preflight' else native_before(n.plan,n.phase) if n.command=='native-before' else collect(n.plan,n.phase) if n.command=='collect' else capacity(load(n.plan))))
