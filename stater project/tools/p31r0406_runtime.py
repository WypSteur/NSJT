"""P3.1R corrected-LOD fresh-profile preparation and evidence gates; never stage or launch.

Preparation itself is blocked until the exact connector build and independent
QA are ready. The separate native PowerShell wrapper is human operated only.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile
from p21_probe import dump, sha
from p21_runtime import load, fingerprints, check_retention, assert_plain, read_runtime_log
from p31r0406_version import VERSION, EXE_SHA256, validate_discovery, check_engine_records, prior_bootstrap, migrate_engine_scope
from p21b_runtime import assert_protected
from p2_runtime import protected_snapshot, isolated_path
from p24r_selector_runtime import source_check, classify_mission_load
from p31_native_health import scene_failures

ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/'build/p31_lod_fix/release01'
PREP=ROOT/'reports/p31r0406_preparation01'
EVIDENCE=ROOT/'reports/p31r0406_runtime01'
PLAN=EVIDENCE/'plan.local.json'
LOGGER=ROOT/'tools/nsjtP31r406Connector.lua'
EXE=Path(r'D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe')
PHASES=('Bootstrap','Crossing')
FROZEN=('discovery.local.json','protected_reference.local.json','historical_protected_comparison.local.json',
        'sources_before.local.json','engine_before.local.json','retention_before.local.json',
        'toolchain_before.local.json','connector_contract.local.json','installed_version_migration.local.json')

def target_profile(): return Path.home()/'BeamNG_P31R/connector0406_01'

def discovery_shell():
    """Choose a capable read-only discovery host, independently of game launch.

    Prefer the available PowerShell 7 host used by the current tool context.
    An installed legacy host is usable only if its Get-FileHash command is
    actually available; inherited module paths can differ between hosts.
    """
    failures=[]
    for name in ('pwsh','powershell'):
        shell=shutil.which(name)
        if not shell: continue
        probe=subprocess.run([shell,'-NoProfile','-NonInteractive','-Command','Get-Command Get-FileHash -ErrorAction Stop | Out-Null'],capture_output=True,text=True)
        if probe.returncode==0: return shell
        failures.append({'shell':shell,'exit_code':probe.returncode,'stderr':probe.stderr})
    raise ValueError('No capable read-only PowerShell discovery host: '+json.dumps(failures))

def validate_build():
    result_path=BUILD/'repair_result.local.json'
    r=load(result_path)
    expected_package='77fd6c91836803652e8bdb70140bb14896c12e0c1f79af3785c39beeac1d5de3'
    if r.get('package_sha256')!=expected_package or r.get('package_bytes')!=578086629:
        raise ValueError('Unreviewed corrected connector package')
    p=BUILD/'not_so_japan_toge.zip'
    for path,key in [(p,'package_sha256'),(BUILD/'manifest.json','manifest_sha256'),(BUILD/'registry.json','registry_sha256')]:
        if sha(path)!=r.get(key):raise ValueError('Repaired build pin changed: '+key)
    qa_path=ROOT/'reports/p31_visibility_qa01/independent_repair_qa.local.json'
    if sha(qa_path)!='5a70f53e8745fd6dfa07ffb20393df1da2a3335acea7a866446c2c610a75dc08':
        raise ValueError('Independent repaired-package review changed')
    qa=load(qa_path)
    if qa.get('verdict')!='Passed static identity-only repair QA; native behavior Unknown' or qa.get('repaired_package_sha256')!=expected_package:
        raise ValueError('Exact repaired-package independent review required')
    m=load(BUILD/'manifest.json');expected={v['path']:v for v in m['files']}
    if len(expected)!=len(m['files']) or len(expected)!=2030:raise ValueError('Repaired member scope changed')
    with zipfile.ZipFile(p) as z:
        if len(z.namelist())!=len(set(z.namelist())) or set(z.namelist())!=set(expected):raise ValueError('Repaired package membership mismatch')
        for name,v in expected.items():
            h=hashlib.sha256();size=0
            with z.open(name) as stream:
                for b in iter(lambda:stream.read(1024*1024),b''):h.update(b);size+=len(b)
            if h.hexdigest()!=v['sha256'] or size!=v['size_bytes']:raise ValueError('Repaired member changed: '+name)
    if r.get('changed_package_members')!=2 or r.get('unchanged_package_members')!=2028 or r.get('source_zip_runtime_dependencies')!=[]:
        raise ValueError('Repaired source-preservation scope changed')
    return dict(r,package_path=str(p))


def contract():
    rows=[]
    # Scene bytes did not change; read the actual repaired ZIP, not stale overlay metadata.
    with zipfile.ZipFile(BUILD/'not_so_japan_toge.zip') as z:
        for name in z.namelist():
            if name.endswith('/items.level.json'):
                rows.extend(json.loads(line) for line in z.read(name).decode('utf-8').splitlines() if line.strip())
    instances=[v for v in rows if v.get('class')=='TSStatic' and v.get('name','').startswith('p30_')]
    if len(instances)!=2 or not any(v['name'].endswith('_deck') for v in instances): raise ValueError('Exact connector object scope required')
    return {'mission':'/levels/not_so_japan_toge/main.level.json','instances':instances,
        'materials':['NSJT_P30_ASPHALT_V1','NSJT_P30_EARTH_V1','NSJT_P30_CONCRETE_V1'],
        'parking_spawn':'p24_akina_27288423006793eedb93','diagnostic_placement_scope':[],
        'vehicle':'stock Cherrier Ardente S 410Q Frisson (DCT)','native_contact':'Unknown'}

def write_logger(c):
    # Keep the reviewed helper separate from production world Lua.
    from p24_controller import lua_value
    text=LOGGER.read_text(encoding='utf-8')
    marker='local expected = {} -- P31R_CONTRACT'
    if marker not in text: raise ValueError('Unpinned logger template expected')
    LOGGER.write_text(text.replace(marker,'local expected = '+lua_value(c)+' -- P31R_CONTRACT'),encoding='utf-8',newline='\n')

def prepare():
    if EVIDENCE.exists() or PREP.exists() or target_profile().exists(): raise ValueError('Fresh preparation/profile only; preserve earlier evidence')
    b=validate_build()
    # Read-only installed discovery; no game, user-data or protected-file writes.
    shell=discovery_shell()
    PREP.mkdir(parents=True)
    subprocess.run([shell,'-NoProfile','-File',str(ROOT/'tools/p2_discover_runtime.ps1'),'-OutputPath',str(PREP/'discovery.local.json')],check=True)
    d=load(PREP/'discovery.local.json');install=validate_discovery(d)
    if Path(install['executable'])!=EXE: raise ValueError('Unexpected executable')
    isolated_path(target_profile(),d['normal_profile'],install['install_root'])
    old=load(ROOT/'reports/p31_runtime01/plan.local.json')
    snapshot=protected_snapshot(d);dump(PREP/'protected_reference.local.json',snapshot)
    historical=load(old['preparation_protected_snapshot']);oldfiles={v['path']:v for v in historical['files']};newfiles={v['path']:v for v in snapshot['files']}
    dump(PREP/'historical_protected_comparison.local.json',{'status':'Observed current baseline; historical drift retained, no restoration or attribution',
        'historical_reference':old['preparation_protected_snapshot'],'added':sorted(newfiles.keys()-oldfiles.keys()),
        'missing':sorted(oldfiles.keys()-newfiles.keys()),'changed':[p for p in sorted(oldfiles.keys()&newfiles.keys()) if oldfiles[p]!=newfiles[p]]})
    source_check(old['source_archives']);dump(PREP/'sources_before.local.json',old['source_archives'])
    engine,migration=migrate_engine_scope(old['engine_code']);dump(PREP/'engine_before.local.json',engine)
    dump(PREP/'installed_version_migration.local.json',migration)
    # Historical reports and all completed profile payloads remain pinned. A
    # missing historical item must be reviewed; never silently trim retention.
    retention=old['retention'];check_retention(retention)
    extra=[p for p in (ROOT/'reports').rglob('*') if p.is_file() and not p.is_relative_to(PREP) and not p.is_relative_to(EVIDENCE)]
    # Capture the completed P25R profile too: it did not yet exist when its
    # inherited preparation retained the earlier profiles. These are hashes,
    # not another materialized copy of mods/caches.
    for profile_root in sorted(Path.home().glob('BeamNG_P*')):
        if profile_root.is_dir() and profile_root!=target_profile().parent:
            extra.extend(p for p in profile_root.rglob('*') if p.is_file())
    retention=list({r['path']:r for r in retention+fingerprints(extra)}.values())
    dump(PREP/'retention_before.local.json',retention)
    c=contract();write_logger(c);dump(PREP/'connector_contract.local.json',c)
    paths=[ROOT/'tools'/n for n in ('p31r0406_runtime.py','p31r0406_native.ps1','p31r0406_version.py','p31_native_health.py','p31_lod_repair.py','nsjtP31r406Connector.lua','p2_runtime.py','p2_discover_runtime.ps1','p21_runtime.py','p21_0405_runtime.py','p21b_runtime.py','p24r_selector_runtime.py')]
    paths+=[BUILD/n for n in ('repair_result.local.json','manifest.json','registry.json')]
    paths+=[ROOT/'reports/p31_visibility_qa01/independent_repair_qa.local.json']
    paths+=list((ROOT/'tests').glob('test_p31*.py'))
    toolchain=fingerprints(paths);dump(PREP/'toolchain_before.local.json',toolchain)
    current=target_profile()/'current'
    p={'schema':'nsjt-p31r0406-runtime-1','status':'Prepared, unapproved; no profile/staging/start',
       'version':VERSION,'executable':str(EXE),'executable_sha256':EXE_SHA256,'cwd':str(EXE.parent),
       'profile':str(target_profile()),'effective_userpath':str(current),'python_executable':sys.executable,
       'argv':['-userpath',str(target_profile()),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener'],
       'package':{'path':b['package_path'],'destination':str(current/'mods/not_so_japan_toge.zip'),'sha256':b['package_sha256'],'size_bytes':b['package_bytes']},
       'logger':{'path':str(LOGGER),'sha256':sha(LOGGER),'destination':str(current/'lua/ge/extensions/nsjtP31r406Connector.lua')},
       'preparation_protected_snapshot':str(PREP/'protected_reference.local.json'),'allowed_identical_byte_ini':d['global_ini'],
       'source_archives':old['source_archives'],'engine_code':engine,'retention':retention,'toolchain':toolchain,
       'preparation_records':fingerprints([PREP/n for n in FROZEN]),'authorization':{k:False for k in PHASES},'launch_budget':{k:0 for k in PHASES},
       'sessions':{k:str(EVIDENCE/('session_'+k.lower()+'01')) for k in PHASES},'reviews':{'Bootstrap':{'verified':False,'log_sha256':None,'protected_snapshot':None}},
       'approval_record':None,'approval_record_sha256':None,'original_zip_runtime_dependency':False,'diagnostic_placement_scope':[]}
    dump(PLAN,p)
    return {'plan':str(PLAN),'approved':False,'profile_created':False,'staged_or_launched':False,'package_sha256':b['package_sha256'],'logger_sha256':p['logger']['sha256']}

def verify_scope(p):
    if len(p.get('preparation_records',[]))!=len(FROZEN) or {r['path'] for r in p['preparation_records']}!={str(PREP/n) for n in FROZEN}: raise ValueError('Frozen preparation scope changed')
    check_retention(p['preparation_records'])
    for key,name in [('source_archives','sources_before.local.json'),('engine_code','engine_before.local.json'),('retention','retention_before.local.json'),('toolchain','toolchain_before.local.json')]:
        if not p.get(key) or p[key]!=load(PREP/name): raise ValueError('Integrity scope changed: '+key)
    if len(p['source_archives'])!=13: raise ValueError('Thirteen immutable source archive pins required')
    source_check(p['source_archives']);check_engine_records(p['engine_code']);check_retention(p['retention']);check_retention(p['toolchain'])

def verify_approval(p,phase):
    if not p['authorization'][phase]: return
    path=Path(p.get('approval_record') or '')
    if not path.is_file() or sha(path)!=p.get('approval_record_sha256'): raise ValueError('New exact approval record required')
    a=load(path)
    expected={'schema':'nsjt-p31r0406-approval-1','approved':True,'phases':list(PHASES),'profile':str(target_profile()),
       'package_sha256':p['package']['sha256'],'diagnostic_sha256':p['logger']['sha256'],'diagnostic_placement_scope':[],
       'continuous_crossing_without_teleport':True,'protected_snapshot_sha256':sha(p['preparation_protected_snapshot']),'version':VERSION,'executable_sha256':EXE_SHA256}
    if any(a.get(k)!=v for k,v in expected.items()) or p['launch_budget'][phase]!=1: raise ValueError('Approval does not cover exact connector scope')

def preflight(plan_path,phase):
    if Path(plan_path).resolve()!=PLAN or phase not in PHASES: raise ValueError('Unexpected native gate')
    p=load(plan_path);root=target_profile();current=root/'current'
    exact={'schema':'nsjt-p31r0406-runtime-1','profile':str(root),'effective_userpath':str(current),'version':VERSION,'executable':str(EXE),'cwd':str(EXE.parent),
       'executable_sha256':EXE_SHA256,'python_executable':sys.executable,'argv':['-userpath',str(root),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener'],
       'sessions':{k:str(EVIDENCE/('session_'+k.lower()+'01')) for k in PHASES},'original_zip_runtime_dependency':False,'diagnostic_placement_scope':[],
       'preparation_protected_snapshot':str(PREP/'protected_reference.local.json'),'allowed_identical_byte_ini':load(PREP/'discovery.local.json')['global_ini']}
    if any(p.get(k)!=v for k,v in exact.items()): raise ValueError('Unreviewed profile/context/scope')
    if p['package']['path']!=str(BUILD/'not_so_japan_toge.zip') or p['package']['destination']!=str(current/'mods/not_so_japan_toge.zip') or p['logger']['path']!=str(LOGGER) or p['logger']['destination']!=str(current/'lua/ge/extensions/nsjtP31r406Connector.lua'): raise ValueError('Unreviewed staging path')
    if any(set(p[k])!=set(PHASES) for k in ('authorization','launch_budget')) or any(type(v) is not bool for v in p['authorization'].values()) or any(type(v) is not int or v not in (0,1) for v in p['launch_budget'].values()): raise ValueError('Invalid authorization/budget')
    verify_scope(p);b=validate_build()
    if b['package_sha256']!=p['package']['sha256'] or b['package_bytes']!=p['package']['size_bytes'] or sha(LOGGER)!=p['logger']['sha256'] or sha(EXE)!=EXE_SHA256: raise ValueError('Pinned package/helper/executable changed')
    verify_approval(p,phase)
    for path in (root,current,Path(p['sessions'][phase]),EXE,LOGGER,BUILD): assert_plain(path)
    if Path(p['sessions'][phase]).exists(): raise ValueError('Consumed session; no retry')
    reference=load(p['preparation_protected_snapshot'])
    if phase=='Bootstrap':
        if root.exists(): raise ValueError('Fresh profile only')
    else:
        prior_bootstrap(p);reference=load(p['reviews']['Bootstrap']['protected_snapshot'])
        mods=current/'mods';assert_plain(mods)
        if not mods.is_dir() or {f.name for f in mods.iterdir()}!={'db.json'} or load(mods/'db.json')['mods']: raise ValueError('Reviewed empty bootstrap mod set required')
        if (current/'levels').exists() or (current/'lua').exists(): raise ValueError('Unexpected loose override')
    assert_protected(reference,protected_snapshot(load(PREP/'discovery.local.json')),p['allowed_identical_byte_ini'])
    return {'status':'Read-only preflight Passed','phase':phase,'authorized':p['authorization'][phase],'launch_budget':p['launch_budget'][phase],'staged_or_launched':False}

def collect(plan_path,phase):
    if Path(plan_path).resolve()!=PLAN or phase not in PHASES: raise ValueError('Unexpected evidence scope')
    p=load(plan_path);verify_scope(p);s=Path(p['sessions'][phase]);failures=[]
    assert_protected(load(s/'protected_before.local.json'),load(s/'protected_after.local.json'),p['allowed_identical_byte_ini'])
    text=read_runtime_log(s/'runtime/beamng.log')
    if 'Virtual Filesystem: user path: '+p['effective_userpath']+'\\ (Command line' not in text or 'build 312033' not in text or 'd3d12 render initialized' not in text: failures.append('Isolation/build/renderer mismatch')
    if any(v not in text for v in ('Steam not in use','SaveData cloud sync status: inactive','Command listener disabled')): failures.append('Suppression context mismatch')
    observations=[json.loads(line.split('P31R_OBSERVATION|',1)[1]) for line in text.splitlines() if 'P31R_OBSERVATION|' in line]
    if phase=='Bootstrap':
        if re.search(r'Level load(?:ing|ed):',text): failures.append('Bootstrap loaded a level')
        mods=Path(p['effective_userpath'])/'mods'
        if not mods.is_dir() or {f.name for f in mods.iterdir()}!={'db.json'} or load(mods/'db.json').get('mods'):
            failures.append('Bootstrap mod database not empty')
    else:
        failures+=classify_mission_load(text)['mission_failures']
        if 'P31R_STOP|' in text or 'P31R_START_PASSED' not in text or 'P31R_CAPTURE_COMPLETE' not in text: failures.append('Required diagnostic start/final evidence incomplete')
        failures += [v['kind']+': '+v['line'] for v in scene_failures(text)]
        mods=Path(p['effective_userpath'])/'mods'
        if {f.name for f in mods.iterdir()}!={'db.json','not_so_japan_toge.zip'} or sha(p['package']['destination'])!=p['package']['sha256']: failures.append('Active package set/hash changed')
        if sha(p['logger']['destination'])!=p['logger']['sha256']: failures.append('Staged helper changed')
    images=[];source=Path(p['effective_userpath'])/'screenshots'
    for f in sorted(source.rglob('*')) if source.exists() else []:
        if f.is_file():
            assert_plain(f);dest=s/'screenshots'/f.relative_to(source);dest.parent.mkdir(parents=True,exist_ok=True)
            if dest.exists() and sha(dest)!=sha(f): raise ValueError('Preserve differing collected screenshot')
            if not dest.exists(): shutil.copyfile(f,dest)
            images.append({'path':str(dest),'source':str(f),'sha256':sha(dest),'size_bytes':dest.stat().st_size})
    dump(s/'observations.local.json',observations);dump(s/'screenshots.local.json',images)
    dump(s/'integrity_closure.local.json',{'test_failures':failures,'source_archives_verified':len(p['source_archives']),'retained_files_verified':len(p['retention']),
       'protected_bytes_verified':True,'continuous_crossing':'Unknown pending human report; markers do not prove driving',
       'optional_views':'Unknown where absent; optional camera labels/photos are not a fragile completion protocol',
       'native_exact_physical_equivalence':'Unknown','shell_exclusion_native_result':'Unknown pending screenshot review'})
    return {'phase':phase,'test_failures':failures,'observations':len(observations),'screenshot_files':len(images)}

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('command',choices=['prepare','preflight','collect']);ap.add_argument('plan',nargs='?',default=str(PLAN));ap.add_argument('phase',nargs='?',choices=PHASES,default='Bootstrap');a=ap.parse_args()
    print(json.dumps(prepare() if a.command=='prepare' else preflight(a.plan,a.phase) if a.command=='preflight' else collect(a.plan,a.phase)))
