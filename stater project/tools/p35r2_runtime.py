"""P3.5R2 successor gates. Never stage assets or launch BeamNG from Python.

Historical retention lists are not altered or implicitly replayed: this scope
pins the 15 preserved source/accepted inputs plus explicit frozen evidence.
"""
from pathlib import Path
import argparse, hashlib, json, re, shutil, subprocess, sys, zipfile
from p21_probe import sha
from p21_runtime import load, assert_plain, check_retention, fingerprints, read_runtime_log
from p21b_runtime import assert_protected
from p2_runtime import protected_snapshot, isolated_path
from p31r0406_version import EXE, EXE_SHA256, VERSION, validate_discovery, prior_bootstrap
from p31r0406_runtime import discovery_shell
from p31_storage_gate import check_capacity
from p31_native_health import scene_failures
from p35r_forest_native import CONTRACT_PATH as FOREST_CONTRACT
import p35r2_contract as contract_builder

ROOT=Path(__file__).resolve().parents[1]
BUILD=Path(r'D:\NotSoJapanToge_Geodata\p35r\integrated01')
PROFILE=Path(r'D:\NotSoJapanToge_Runtime\rural_r2_01')
EVIDENCE=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p35r2_runtime01')
PLAN=EVIDENCE/'plan.local.json'
LOGGER=ROOT/'tools/nsjtP35R2Integrated.lua'
PROTOCOL=Path(r'D:\NotSoJapanToge_Geodata\p35r2\protocol01')
CONTRACT=PROTOCOL/'contract.json'
RECEIPT=PROTOCOL/'evidence_receipt.json'
QA=Path(r'D:\NotSoJapanToge_Geodata\p35r2\runtime_qa01\review.json')
PHASES=('Bootstrap','Integrated')
MUTABLE={'authorization','launch_budget','approval','reviews','status'}
OWNED=('p35r2_runtime.py','p35r2_native.ps1','p35r2_contract.py','p35r2_collect.py','nsjtP35R2Integrated.lua')

def dump(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf-8')

def immutable(p):return {k:v for k,v in p.items() if k not in MUTABLE}

def validate_build():
    m=load(BUILD/'manifest.json');z=BUILD/'not_so_japan_toge.zip'
    if sha(z)!='73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d' or z.stat().st_size!=584032285:
        raise ValueError('Exact unchanged integrated world required')
    check_retention([{'path':p,'sha256':h} for p,h in m.get('inputs',{}).items()])
    if sha(z)!=m['package_sha256'] or z.stat().st_size!=m['package_bytes']:
        raise ValueError('Integrated package pin mismatch')
    with zipfile.ZipFile(z) as archive:
        names=archive.namelist()
        if len(names)!=len(set(names)) or any(not n.startswith('levels/not_so_japan_toge/') for n in names):
            raise ValueError('Exactly one authored level required')
        expected=m['files']
        if set(names)!=set(expected):raise ValueError('Integrated member set mismatch')
        for n in names:
            target=expected[n]['sha256'] if isinstance(expected[n],dict) else expected[n]
            if hashlib.sha256(archive.read(n)).hexdigest()!=target:raise ValueError('Integrated member changed: '+n)
        # main.level.json is the engine's logical mission path, not a required
        # member of the accepted folder-based scene format.
        required={'levels/not_so_japan_toge/info.json','levels/not_so_japan_toge/main/items.level.json',
                  'levels/not_so_japan_toge/main/MissionGroup/items.level.json'}
        if not required.issubset(names):raise ValueError('Unified folder-based scene entry missing')
    return m

def validate_qa():
    qa=load(QA);rows=qa.get('code',[])
    required={str(ROOT/'tools'/n) for n in OWNED}|{str(ROOT/'tests'/n) for n in ('test_p35r2_runtime.py','test_p35r2_protocol.py','test_p35r2_lua.py')}
    if qa.get('verdict')!='Passed' or not required.issubset({r['path'] for r in rows}):
        raise ValueError('Independent exact runtime toolchain review required')
    check_retention(rows)
    contract_builder.load_verified_receipt(RECEIPT)
    contract_builder.validate_contract(load(CONTRACT))
    m=load(BUILD/'manifest.json')
    expected={'package_sha256':m['package_sha256'],'manifest_sha256':sha(BUILD/'manifest.json'),
              'contract_sha256':sha(CONTRACT),'evidence_receipt_sha256':sha(RECEIPT)}
    if any(qa.get(k)!=v for k,v in expected.items()):raise ValueError('Independent QA is not bound to exact package/manifest/contract')

def capacity(p,staged=False):
    result=check_capacity({d:shutil.disk_usage(d+'\\').free for d in ('C:','D:')},'D:',p['package']['size_bytes'],staged)
    if not result['passed']:raise ValueError('C:/D: storage reserve failed: '+json.dumps(result))
    return result

def prepare():
    if EVIDENCE.exists() or PROFILE.exists():raise ValueError('Fresh evidence/profile required; preserve consumed attempts')
    for path in (BUILD,EVIDENCE,PROFILE,LOGGER,CONTRACT,RECEIPT):assert_plain(path)
    validate_qa();m=validate_build()
    if not CONTRACT.is_file():raise ValueError('Exact tested capture contract required')
    baseline=load(ROOT/'reports/p33_verification03/baseline_integrity.local.json')
    pins=[{'path':r['path'],'sha256':r['sha256']} for r in baseline['checks']]
    if len(pins)!=15:raise ValueError('Explicit 13 originals +accepted package/registry scope required')
    check_retention(pins)
    previous=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p35rr_rays01')
    old_plan=load(previous/'plan.local.json')
    if any(old_plan['authorization'].values()) or any(old_plan['launch_budget'].values()):
        raise ValueError('Previous ray scope must remain consumed')
    check_retention(old_plan['frozen_native_reference']);check_retention(old_plan['code'])
    EVIDENCE.mkdir(parents=True)
    discovery=EVIDENCE/'discovery.local.json'
    subprocess.run([discovery_shell(),'-NoProfile','-File',str(ROOT/'tools/p2_discover_runtime.ps1'),'-OutputPath',str(discovery)],check=True,stdout=subprocess.PIPE)
    d=load(discovery);install=validate_discovery(d)
    if Path(install['executable'])!=EXE:raise ValueError('Unexpected executable')
    isolated_path(PROFILE,d['normal_profile'],install['install_root']);isolated_path(PROFILE,EVIDENCE,install['install_root'])
    snapshot=protected_snapshot(d);dump(EVIDENCE/'protected_reference.local.json',snapshot)
    historical=Path(old_plan['sessions']['Observation'])/'protected_after.local.json'
    old={r['path']:r for r in load(historical)['files']};new={r['path']:r for r in snapshot['files']}
    dump(EVIDENCE/'historical_protected_comparison.local.json',{'historical_reference':str(historical),
        'changed':[v for v in old.keys()&new.keys() if old[v]['sha256']!=new[v]['sha256']],
        'added':sorted(new.keys()-old.keys()),'removed':sorted(old.keys()-new.keys()),
        'policy':'Current reviewed reference only; historical drift retained without restoration or attribution'})
    frozen=old_plan['frozen_native_reference']+fingerprints([f for f in previous.rglob('*') if f.is_file()])
    frozen+=fingerprints([Path(old_plan[k]['destination']) for k in ('package','logger','contract')])
    code=[ROOT/'tools'/n for n in OWNED]+[ROOT/'tools'/n for n in (
        'p2_discover_runtime.ps1','p2_runtime.py','p21_runtime.py','p21_probe.py','p21b_runtime.py',
        'p31r0406_version.py','p31r0406_runtime.py','p31_storage_gate.py','p31_native_health.py')]
    code += [ROOT/'tests'/n for n in ('test_p35r2_runtime.py','test_p35r2_protocol.py','test_p35r2_lua.py')]+[QA]
    engine_root=EXE.parents[1]/'lua/ge'
    code += [engine_root/'ge_utils.lua',engine_root/'screenshot.lua']
    for row in load(QA).get('installed_code',[]):
        code.append(Path(row['path']))
    current=PROFILE/'current'
    p={'schema':'nsjt-p35r2-runtime/1','version':VERSION,'executable':str(EXE),'executable_sha256':EXE_SHA256,'cwd':str(EXE.parent),
        'python_executable':sys.executable,'profile':str(PROFILE),'effective_userpath':str(current),
        'argv':['-userpath',str(PROFILE),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener'],
        'package':{'path':str(BUILD/'not_so_japan_toge.zip'),'sha256':m['package_sha256'],'size_bytes':m['package_bytes'],'destination':str(current/'mods/not_so_japan_toge.zip')},
        'logger':{'path':str(LOGGER),'sha256':sha(LOGGER),'destination':str(current/'lua/ge/extensions/nsjtP35R2Integrated.lua')},
        'contract':{'path':str(CONTRACT),'sha256':sha(CONTRACT),'destination':str(current/'lua/ge/extensions/nsjtP35R2Integrated.contract.json')},
        'sessions':{k:str(EVIDENCE/('session_'+k.lower()+'01')) for k in PHASES},'discovery':str(discovery),
        'preparation_protected_snapshot':str(EVIDENCE/'protected_reference.local.json'),'allowed_identical_byte_ini':d['global_ini'],
        'sources_and_accepted':pins,'frozen_native_reference':frozen,'code':fingerprints(code),
        'preparation_pins':fingerprints([discovery,EVIDENCE/'protected_reference.local.json',BUILD/'manifest.json',CONTRACT,RECEIPT,
                                         BUILD/'registry.json',BUILD/'forest_manifest.json',BUILD/'source_disposition.json',FOREST_CONTRACT]),
        'authorization':{k:False for k in PHASES},'launch_budget':{k:0 for k in PHASES},'approval':None,
        'reviews':{'Bootstrap':{'verified':False,'log_sha256':None,'protected_snapshot':None,'protected_snapshot_sha256':None}},
        'scope':'Unchanged complete world; independent source/world, finite gameengine geometry and exact observed physics pattern; continuous stock-car crossing and associated four camera views',
        'original_zip_runtime_dependency':False,'status':'Prepared only; staging/start not authorized'}
    dump(EVIDENCE/'capacity_preparation.local.json',capacity(p));dump(EVIDENCE/'scope.local.json',immutable(p));dump(PLAN,p)
    return {'plan':str(PLAN),'profile_created':False,'staged_or_launched':False,'package_sha256':p['package']['sha256'],'logger_sha256':p['logger']['sha256'],'protected_files':len(snapshot['files'])}

def validate_approval(p,phase,required=False):
    if set(p['authorization'])!=set(PHASES) or set(p['launch_budget'])!=set(PHASES):raise ValueError('Unexpected launch phases')
    if any(type(v) is not bool for v in p['authorization'].values()) or any(type(v) is not int or v not in (0,1) for v in p['launch_budget'].values()):raise ValueError('Invalid authorization/budget values')
    if not p['authorization'][phase]:
        if required:raise ValueError('Exact renewed runtime approval required')
        if p['launch_budget'][phase]!=0:raise ValueError('Unapproved nonzero start budget')
        return
    record=p.get('approval')
    if not record or sha(record['path'])!=record['sha256']:raise ValueError('Missing/changed exact approval record')
    a=load(record['path'])
    if a.get('approved') is not True or a.get('scope_sha256')!=sha(EVIDENCE/'scope.local.json') or phase not in a.get('phases',[]) or p['launch_budget'][phase]!=1:
        raise ValueError('Approval does not cover exact one-start scope')

def scope(p):
    if immutable(p)!=load(EVIDENCE/'scope.local.json'):raise ValueError('Frozen integrated scope changed')
    expected={'schema':'nsjt-p35r2-runtime/1','version':VERSION,'executable':str(EXE),'executable_sha256':EXE_SHA256,'cwd':str(EXE.parent),'python_executable':sys.executable,
        'profile':str(PROFILE),'effective_userpath':str(PROFILE/'current'),'argv':['-userpath',str(PROFILE),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener'],
        'sessions':{k:str(EVIDENCE/('session_'+k.lower()+'01')) for k in PHASES},'original_zip_runtime_dependency':False}
    if any(p.get(k)!=v for k,v in expected.items()):raise ValueError('Unreviewed native context')
    for key in ('sources_and_accepted','frozen_native_reference','code','preparation_pins'):check_retention(p[key])
    if sha(EXE)!=EXE_SHA256:raise ValueError('Executable changed')
    validate_build()
    contract_builder.load_verified_receipt(RECEIPT)
    contract_builder.validate_contract(load(CONTRACT))
    for key,source,destination in (
        ('package',BUILD/'not_so_japan_toge.zip',PROFILE/'current/mods/not_so_japan_toge.zip'),
        ('logger',LOGGER,PROFILE/'current/lua/ge/extensions/nsjtP35R2Integrated.lua'),
        ('contract',CONTRACT,PROFILE/'current/lua/ge/extensions/nsjtP35R2Integrated.contract.json')):
        r=p[key]
        if r['path']!=str(source) or r['destination']!=str(destination) or sha(source)!=r['sha256']:raise ValueError('Unreviewed staging identity: '+key)
    for path in (PROFILE,PROFILE/'current',PROFILE/'current/mods',PROFILE/'current/lua',PROFILE/'current/screenshots',EVIDENCE,*[Path(x) for x in p['sessions'].values()]):assert_plain(path)

def preflight(plan,phase,approved=False):
    if Path(plan).resolve()!=PLAN or phase not in PHASES:raise ValueError('Unreviewed plan/phase')
    p=load(plan)
    if Path(p['sessions'][phase]).exists():raise ValueError('Consumed session; no retry')
    scope(p);validate_approval(p,phase,approved);capacity(p)
    reference=load(p['preparation_protected_snapshot'])
    if phase=='Bootstrap':
        if PROFILE.exists():raise ValueError('Fresh bootstrap profile already exists')
    else:
        prior_bootstrap(p)
        review=p['reviews']['Bootstrap'];expected_snapshot=Path(p['sessions']['Bootstrap'])/'protected_after.local.json'
        if review.get('protected_snapshot')!=str(expected_snapshot) or review.get('protected_snapshot_sha256')!=sha(expected_snapshot):
            raise ValueError('Exact reviewed bootstrap protected snapshot required')
        reference=load(expected_snapshot)
        mods=PROFILE/'current/mods'
        if not mods.is_dir() or {f.name for f in mods.iterdir()}!={'db.json'} or load(mods/'db.json').get('mods'):raise ValueError('Reviewed empty mods required')
        if (PROFILE/'current/lua').exists() or (PROFILE/'current/levels').exists():raise ValueError('Unexpected loose override')
    assert_protected(reference,protected_snapshot(load(p['discovery'])),p['allowed_identical_byte_ini'])
    return {'phase':phase,'status':'Read-only preflight passed','authorized':p['authorization'][phase],'launch_budget':p['launch_budget'][phase]}

def native_before(plan,phase):
    if Path(plan).resolve()!=PLAN or phase not in PHASES:raise ValueError('Unreviewed native evidence scope')
    p=load(plan);scope(p);s=Path(p['sessions'][phase])
    validate_discovery(load(s/'discovery_before.local.json'))
    reference=p['preparation_protected_snapshot'] if phase=='Bootstrap' else p['reviews']['Bootstrap']['protected_snapshot']
    assert_protected(load(reference),load(s/'protected_before.local.json'),p['allowed_identical_byte_ini'])
    return {'status':'Fresh native context verified before profile/staging writes'}

def evaluate_log(text,phase,effective_userpath):
    failures=[]
    for token in ('Virtual Filesystem: user path: '+effective_userpath+'\\ (Command line','build 312033','d3d12 render initialized','Steam not in use','SaveData cloud sync status: inactive','Command listener disabled'):
        if token not in text:failures.append('Missing native context: '+token)
    if phase=='Bootstrap':
        if re.search(r'Level load(?:ing|ed):',text):failures.append('Bootstrap loaded a level')
    else:
        failures += [r['line'] for r in scene_failures(text)]
        loaded=re.findall(r'Level loaded:\s*([^\r\n]+)',text)
        if not any('/levels/not_so_japan_toge/main.level.json' in v for v in loaded):failures.append('Unified mission load not established')
        if any('/levels/' in v and '/levels/not_so_japan_toge/main.level.json' not in v for v in loaded):failures.append('Another mission loaded')
    return failures

def diagnostic_failures(process_code,result):
    """A zero collector process exit cannot launder a failed diagnostic."""
    failures=[]
    if process_code!=0:failures.append('Diagnostic collector process failed')
    if result.get('collection_status')!='Complete':failures.append('Diagnostic collection not Complete')
    if result.get('diagnostic_verdict')!='PassedAutomatedEvidence':failures.append('Automated native evidence did not pass')
    failures += ['Diagnostic: '+str(v) for v in result.get('failures',[])]
    return failures

def collect(plan,phase):
    if Path(plan).resolve()!=PLAN or phase not in PHASES:raise ValueError('Unreviewed collection scope')
    p=load(plan);s=Path(p['sessions'][phase]);failures=[]
    # Native exit is independent and remains saved even if this collector fails.
    exit_record=load(s/'exit.local.json')
    if exit_record.get('ExitCode')!=0:failures.append('Native exit nonzero or unknown')
    scope(p)
    assert_protected(load(s/'protected_before.local.json'),load(s/'protected_after.local.json'),p['allowed_identical_byte_ini'])
    text=read_runtime_log(s/'runtime/beamng.log');failures+=evaluate_log(text,phase,p['effective_userpath'])
    mods=PROFILE/'current/mods';expected={'db.json'} if phase=='Bootstrap' else {'db.json','not_so_japan_toge.zip'}
    if not mods.is_dir() or {f.name for f in mods.iterdir()}!=expected:failures.append('Unexpected active mod directory set')
    database=load(mods/'db.json').get('mods',{})
    if phase=='Bootstrap' and database:failures.append('Bootstrap mod database not empty')
    if phase=='Integrated':
        if len(database)!=1:failures.append('Exactly one generated active package required')
        for key in ('package','logger','contract'):
            if sha(p[key]['destination'])!=p[key]['sha256']:failures.append('Staged hash changed: '+key)
        screenshots=s/'screenshots';screenshots.mkdir()
        image_manifest=[]
        for source in sorted((PROFILE/'current/screenshots').rglob('*')):
            if source.is_file() and source.suffix.lower() in ('.png','.jpg','.jpeg'):
                assert_plain(source)
                destination=screenshots/source.relative_to(PROFILE/'current/screenshots')
                destination.parent.mkdir(parents=True,exist_ok=True);assert_plain(destination)
                if destination.exists():raise ValueError('Frozen screenshot already exists')
                shutil.copyfile(source,destination)
                if sha(source)!=sha(destination):raise ValueError('Screenshot copy differs')
                image_manifest.append({'source':str(source),'path':str(destination),'sha256':sha(destination),
                    'bytes':destination.stat().st_size,'virtual_path':'/screenshots/'+source.relative_to(PROFILE/'current/screenshots').as_posix()})
        dump(s/'screenshots.local.json',image_manifest)
        out=s/'diagnostic_collection'
        command=[p['python_executable'],'-B',str(ROOT/'tools/p35r2_collect.py'),'collect','--log',str(s/'runtime/beamng.log'),
            '--exit',str(s/'exit.local.json'),'--contract',p['contract']['path'],'--evidence-receipt',str(RECEIPT),
            '--screenshot-manifest',str(s/'screenshots.local.json'),'--screenshot-root',str(screenshots),'--output',str(out)]
        result=subprocess.run(command,capture_output=True,text=True)
        dump(s/'diagnostic_collector_process.local.json',{'exit_code':result.returncode,'stdout':result.stdout,'stderr':result.stderr})
        diagnostic=load(out/'result.json') if (out/'result.json').is_file() else {}
        failures+=diagnostic_failures(result.returncode,diagnostic)
    result={'phase':phase,'test_failures':failures,'native_exit_code':exit_record.get('ExitCode'),'acceptance':'Unknown pending coordinator evidence and human driving/visual review'}
    dump(s/'collection.local.json',result);return result

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('command',choices=['prepare','preflight','native-before','collect','capacity']);a.add_argument('plan',nargs='?',default=str(PLAN));a.add_argument('phase',nargs='?',default='Bootstrap',choices=PHASES);a.add_argument('--require-approval',action='store_true');a.add_argument('--staged',action='store_true');n=a.parse_args()
    print(json.dumps(prepare() if n.command=='prepare' else preflight(n.plan,n.phase,n.require_approval) if n.command=='preflight' else native_before(n.plan,n.phase) if n.command=='native-before' else collect(n.plan,n.phase) if n.command=='collect' else capacity(load(n.plan),n.staged)))
