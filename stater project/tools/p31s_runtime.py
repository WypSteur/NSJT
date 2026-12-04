"""P3.1S archive-aware, D-profile preparation and evidence gates; never stage or launch.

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
from p31r0406_version import VERSION, EXE_SHA256, validate_discovery, check_engine_records, prior_bootstrap
from p21b_runtime import assert_protected
from p2_runtime import protected_snapshot, isolated_path
from p24r_selector_runtime import source_check, classify_mission_load
from p31_native_health import scene_failures
from p31s_retention import inspect_resolution, verify_retention
from p31_storage_gate import check_capacity, POLICY
from p31r0406_runtime import validate_build, contract, discovery_shell

ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/'build/p31_lod_fix/release01'
PREP=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p31s_preparation01')
EVIDENCE=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p31s_runtime01')
PLAN=EVIDENCE/'plan.local.json'
LOGGER=ROOT/'tools/nsjtP31r406Connector.lua'
EXE=Path(r'D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe')
PHASES=('Bootstrap','Crossing')
FROZEN=('discovery.local.json','protected_reference.local.json','historical_protected_comparison.local.json',
        'sources_before.local.json','engine_before.local.json','retention_before.local.json',
        'toolchain_before.local.json','connector_contract.local.json','archive_resolution.local.json')
ARCHIVE_RESOLUTION=Path(r'D:\NotSoJapanToge_Archives\cleanup_20261119_01\retention_resolution.local.json')
QA=ROOT/'reports/p31s_qa01/independent_qa.local.json'
QA_REQUIRED={str(ROOT/'tools'/n) for n in ('p31s_runtime.py','p31s_native.ps1','p31s_retention.py','p31_storage_gate.py')}
QA_REQUIRED|={str(ROOT/'tests'/n) for n in ('test_p31s_runtime.py','test_p31s_retention.py')}


def target_profile(): return Path(r'D:\NotSoJapanToge_Runtime\connector01')


def archive_check(rows, descriptor):
    return verify_retention(rows, descriptor['path'], descriptor['sha256'], evidence_pins=descriptor['evidence_pins'])


def capacity(p, staged=False):
    if p['profile']!=str(target_profile()) or p.get('storage_policy')!=POLICY:
        raise ValueError('Unreviewed storage policy/profile')
    free={d:shutil.disk_usage(d+'\\').free for d in ('C:','D:')}
    result=check_capacity(free,'D:',p['package']['size_bytes'],staged=staged)
    if not result['passed']: raise ValueError('Storage reserve failed: '+json.dumps(result))
    return result


def phase_available(p, phase):
    # Reject a consumed scope BEFORE expensive integrity checks. Never rearm it.
    if phase not in PHASES: raise ValueError('Unexpected phase')
    expected=str(EVIDENCE/('session_'+phase.lower()+'01'))
    if p.get('sessions',{}).get(phase)!=expected: raise ValueError('Unexpected session path')
    if Path(expected).exists(): raise ValueError('Consumed session; use a separately reviewed new scope, no retry')


def validate_qa(qa):
    rows=qa.get('reviewed_toolchain',[])
    if qa.get('verdict')!='Passed' or not rows or not QA_REQUIRED.issubset({r.get('path') for r in rows}):
        raise ValueError('Independent successor QA must cover the exact required code/test scope')
    if len({r['path'] for r in rows})!=len(rows): raise ValueError('Duplicate independent QA record')
    for row in rows:
        if sha(row['path'])!=row['sha256']: raise ValueError('Reviewed successor code changed: '+row['path'])


def prepare():
    if EVIDENCE.exists() or PREP.exists() or target_profile().exists():
        raise ValueError('Fresh preparation/profile only; preserve previous evidence')
    assert_plain(target_profile());assert_plain(PREP);assert_plain(EVIDENCE)
    if not QA.is_file(): raise ValueError('Independent successor QA required before preparation')
    qa=load(QA)
    validate_qa(qa)
    b=validate_build();old=load(ROOT/'reports/p31r0406_runtime01/plan.local.json')
    if old['authorization']!={k:False for k in PHASES} or old['launch_budget']!={k:0 for k in PHASES}:
        raise ValueError('Historical scope must remain consumed')
    descriptor=inspect_resolution(ARCHIVE_RESOLUTION)
    archive_check(old['retention'],descriptor);check_retention(old['toolchain'])
    check_engine_records(old['engine_code']);source_check(old['source_archives'])
    headroom=capacity({'profile':str(target_profile()),'storage_policy':POLICY,'package':{'size_bytes':b['package_bytes']}})
    PREP.mkdir(parents=True)
    subprocess.run([discovery_shell(),'-NoProfile','-File',str(ROOT/'tools/p2_discover_runtime.ps1'),'-OutputPath',str(PREP/'discovery.local.json')],check=True)
    d=load(PREP/'discovery.local.json');install=validate_discovery(d)
    if Path(install['executable'])!=EXE: raise ValueError('Unexpected executable')
    isolated_path(target_profile(),d['normal_profile'],install['install_root'])
    isolated_path(target_profile(),str(ARCHIVE_RESOLUTION.parent),install['install_root'])
    snapshot=protected_snapshot(d);dump(PREP/'protected_reference.local.json',snapshot)
    historical=load(ROOT/'reports/p31r0406_runtime01/session_crossing01/protected_after.local.json')
    oldfiles={v['path']:v for v in historical['files']};newfiles={v['path']:v for v in snapshot['files']}
    dump(PREP/'historical_protected_comparison.local.json',{'status':'Observed current baseline; historical drift retained without attribution or restoration',
        'historical_reference':str(ROOT/'reports/p31r0406_runtime01/session_crossing01/protected_after.local.json'),
        'added':sorted(newfiles.keys()-oldfiles.keys()),'missing':sorted(oldfiles.keys()-newfiles.keys()),
        'changed':[p for p in sorted(oldfiles.keys()&newfiles.keys()) if oldfiles[p]!=newfiles[p]]})
    extra=[p for p in (ROOT/'reports').rglob('*') if p.is_file() and not p.is_relative_to(QA.parent)]
    for folder in sorted(Path.home().glob('BeamNG_P*')):
        if folder.is_dir(): extra.extend(p for p in folder.rglob('*') if p.is_file())
    # Inherited pins win: never replace old identities with current contents.
    inherited={r['path']:r for r in old['retention']}
    for row in fingerprints(extra):
        if row['path'] in inherited and row!=inherited[row['path']]: raise ValueError('Inherited retention changed')
        inherited.setdefault(row['path'],row)
    retention=list(inherited.values());retention_result=archive_check(retention,descriptor)
    paths=[ROOT/'tools'/n for n in ('p31s_runtime.py','p31s_native.ps1','p31s_retention.py','p31_storage_gate.py',
        'p31r0406_runtime.py','p31r0406_version.py','p31_native_health.py','nsjtP31r406Connector.lua',
        'p2_runtime.py','p2_discover_runtime.ps1','p21_probe.py','p1_geometry.py','p1_endpoints.py',
        'p21_runtime.py','p21_0405_runtime.py','p21b_runtime.py','p24r_selector_runtime.py')]
    paths += [BUILD/n for n in ('repair_result.local.json','manifest.json','registry.json')]
    paths += [QA, ROOT/'reports/p31_visibility_qa01/independent_repair_qa.local.json']
    paths += sorted((ROOT/'tests').glob('test_p31*.py'))
    toolchain=fingerprints(paths)
    for name,value in [('sources_before.local.json',old['source_archives']),('engine_before.local.json',old['engine_code']),
        ('retention_before.local.json',retention),('toolchain_before.local.json',toolchain),
        ('connector_contract.local.json',contract()),('archive_resolution.local.json',descriptor)]:dump(PREP/name,value)
    current=target_profile()/'current'
    p={'schema':'nsjt-p31s-runtime-1','status':'Prepared, UNAPPROVED; no profile/staging/start',
       'version':VERSION,'executable':str(EXE),'executable_sha256':EXE_SHA256,'cwd':str(EXE.parent),
       'profile':str(target_profile()),'effective_userpath':str(current),'python_executable':sys.executable,
       'argv':['-userpath',str(target_profile()),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener'],
       'package':{'path':b['package_path'],'destination':str(current/'mods/not_so_japan_toge.zip'),'sha256':b['package_sha256'],'size_bytes':b['package_bytes']},
       'logger':{'path':str(LOGGER),'sha256':sha(LOGGER),'destination':str(current/'lua/ge/extensions/nsjtP31r406Connector.lua')},
       'preparation_protected_snapshot':str(PREP/'protected_reference.local.json'),'allowed_identical_byte_ini':d['global_ini'],
       'source_archives':old['source_archives'],'engine_code':old['engine_code'],'retention':retention,'toolchain':toolchain,
       'archive_resolution':descriptor,'storage_policy':dict(POLICY),
       'preparation_records':fingerprints([PREP/n for n in FROZEN]),'authorization':{k:False for k in PHASES},'launch_budget':{k:0 for k in PHASES},
       'sessions':{k:str(EVIDENCE/('session_'+k.lower()+'01')) for k in PHASES},'reviews':{'Bootstrap':{'verified':False,'log_sha256':None,'protected_snapshot':None}},
       'approval_record':None,'approval_record_sha256':None,'original_zip_runtime_dependency':False,'diagnostic_placement_scope':[]}
    dump(PLAN,p);dump(PREP/'preparation_result.local.json',{'status':'Prepared without runtime mutation','archive_retention':retention_result,'capacity':headroom,'profile_created':False,'staged_or_launched':False})
    return {'plan':str(PLAN),'approved':False,'profile_created':False,'staged_or_launched':False,'package_sha256':b['package_sha256'],'logger_sha256':p['logger']['sha256']}


def verify_scope(p):
    if len(p.get('preparation_records',[]))!=len(FROZEN) or {r['path'] for r in p['preparation_records']}!={str(PREP/n) for n in FROZEN}: raise ValueError('Frozen preparation scope changed')
    check_retention(p['preparation_records'])
    for key,name in [('source_archives','sources_before.local.json'),('engine_code','engine_before.local.json'),('retention','retention_before.local.json'),('toolchain','toolchain_before.local.json'),('archive_resolution','archive_resolution.local.json')]:
        if not p.get(key) or p[key]!=load(PREP/name): raise ValueError('Integrity scope changed: '+key)
    if len(p['source_archives'])!=13: raise ValueError('Thirteen immutable source archive pins required')
    source_check(p['source_archives']);check_engine_records(p['engine_code']);archive_check(p['retention'],p['archive_resolution']);check_retention(p['toolchain'])

def verify_approval(p,phase):
    if not p['authorization'][phase]: return
    path=Path(p.get('approval_record') or '')
    if not path.is_file() or sha(path)!=p.get('approval_record_sha256'): raise ValueError('New exact approval record required')
    a=load(path)
    expected={'schema':'nsjt-p31s-approval-1','approved':True,'phases':list(PHASES),'profile':str(target_profile()),
       'package_sha256':p['package']['sha256'],'diagnostic_sha256':p['logger']['sha256'],'diagnostic_placement_scope':[],
       'continuous_crossing_without_teleport':True,'protected_snapshot_sha256':sha(p['preparation_protected_snapshot']),'version':VERSION,'executable_sha256':EXE_SHA256,'archive_resolution_sha256':p['archive_resolution']['sha256'],'storage_policy':dict(POLICY)}
    if any(a.get(k)!=v for k,v in expected.items()) or p['launch_budget'][phase]!=1: raise ValueError('Approval does not cover exact connector scope')

def preflight(plan_path,phase):
    if Path(plan_path).resolve()!=PLAN or phase not in PHASES: raise ValueError('Unexpected native gate')
    p=load(plan_path);phase_available(p,phase);root=target_profile();current=root/'current'
    exact={'schema':'nsjt-p31s-runtime-1','profile':str(root),'effective_userpath':str(current),'version':VERSION,'executable':str(EXE),'cwd':str(EXE.parent),
       'executable_sha256':EXE_SHA256,'python_executable':sys.executable,'argv':['-userpath',str(root),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener'],
       'sessions':{k:str(EVIDENCE/('session_'+k.lower()+'01')) for k in PHASES},'original_zip_runtime_dependency':False,'diagnostic_placement_scope':[],
       'preparation_protected_snapshot':str(PREP/'protected_reference.local.json'),'allowed_identical_byte_ini':load(PREP/'discovery.local.json')['global_ini'],'storage_policy':dict(POLICY)}
    if any(p.get(k)!=v for k,v in exact.items()): raise ValueError('Unreviewed profile/context/scope')
    if p['package']['path']!=str(BUILD/'not_so_japan_toge.zip') or p['package']['destination']!=str(current/'mods/not_so_japan_toge.zip') or p['logger']['path']!=str(LOGGER) or p['logger']['destination']!=str(current/'lua/ge/extensions/nsjtP31r406Connector.lua'): raise ValueError('Unreviewed staging path')
    if any(set(p[k])!=set(PHASES) for k in ('authorization','launch_budget')) or any(type(v) is not bool for v in p['authorization'].values()) or any(type(v) is not int or v not in (0,1) for v in p['launch_budget'].values()): raise ValueError('Invalid authorization/budget')
    capacity(p);verify_scope(p);b=validate_build()
    if b['package_sha256']!=p['package']['sha256'] or b['package_bytes']!=p['package']['size_bytes'] or sha(LOGGER)!=p['logger']['sha256'] or sha(EXE)!=EXE_SHA256: raise ValueError('Pinned package/helper/executable changed')
    verify_approval(p,phase)
    for path in (root,current,Path(p['sessions'][phase]),EXE,LOGGER,BUILD,PREP,EVIDENCE): assert_plain(path)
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
        if re.search(r'Unable to write (?:final data|cached COLLADA shape)',text,re.I): failures.append('Native shape-cache write failure')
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
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('command',choices=['prepare','preflight','collect','capacity','capacity-staged']);ap.add_argument('plan',nargs='?',default=str(PLAN));ap.add_argument('phase',nargs='?',choices=PHASES,default='Bootstrap');a=ap.parse_args()
    print(json.dumps(prepare() if a.command=='prepare' else preflight(a.plan,a.phase) if a.command=='preflight' else collect(a.plan,a.phase) if a.command=='collect' else capacity(load(a.plan),staged=a.command=='capacity-staged')))
