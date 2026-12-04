"""P25R visual observation preparation/verification. NEVER stages or launches.

The separate native wrapper requires a new exact approval and coordinator
review between two human-operated starts. Completed P25 state is immutable.
"""
import argparse
import json
from pathlib import Path
import re
import shutil
import sys
from p21_probe import dump, sha
from p21_runtime import load, fingerprints, check_retention, assert_plain, read_runtime_log
from p21_0405_runtime import VERSION, EXE_SHA256, validate_discovery, check_engine_records
from p21b_runtime import assert_protected, prior_bootstrap
from p2_runtime import protected_snapshot
from p24_controller import lua_value
from p24r_selector_runtime import source_check, classify_mission_load
import p25r_scene as scene

ROOT=Path(__file__).resolve().parents[1]
PREP=ROOT/'reports/p25r_preparation01'
EVIDENCE=ROOT/'reports/p25r_runtime01'
PLAN=EVIDENCE/'plan.local.json'
BUILD=ROOT/'build/p25r_combined/release01'
QA=ROOT/'reports/p25r_independent_qa/combined_review.local.json'
CIRCLES=ROOT/'reports/p25r_circles/final01/evidence.local.json'
LOGGER=ROOT/'tools/nsjtP25rVisual.lua'
EXE=Path(r'D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe')
PHASES=('Bootstrap','Observation')
FROZEN=('discovery.local.json','protected_reference.local.json','sources_before.local.json',
        'engine_before.local.json','retention_before.local.json','toolchain_before.local.json','visual_contracts.local.json')

def target_profile(): return Path.home()/'BeamNG_P25R/visual01'

def validate_build():
    """Accepted payloads unchanged; only the supported zero-byte child is added."""
    original=scene.verify_input()
    m=load(BUILD/'manifest.json');pkg=load(BUILD/'package.local.json')
    expected={r['path']:r for r in original['files']}
    actual={r['path']:r for r in m['files']}
    if len(actual)!=len(m['files']) or set(actual)!=set(expected)|{scene.ADDED}:
        raise ValueError('Unreviewed revised payload set')
    if any(actual[k]!=v for k,v in expected.items()): raise ValueError('Accepted payload metadata changed')
    if any(m[k]!=original[k] for k in original if k!='files'): raise ValueError('Source/placement/architecture manifest regression')
    if actual[scene.ADDED]!={'path':scene.ADDED,'size_bytes':0,'sha256':sha(BUILD/'engineering_tree'/scene.ADDED)}:
        raise ValueError('Empty-child payload changed')
    tree=BUILD/'engineering_tree'
    if {p.relative_to(tree).as_posix() for p in tree.rglob('*') if p.is_file()}!=set(actual):
        raise ValueError('Unmanifested revised payload')
    for name,r in actual.items():
        f=tree/name
        if sha(f)!=r['sha256'] or f.stat().st_size!=r['size_bytes']: raise ValueError('Revised payload changed: '+name)
    closure=scene.folder_closure(scene.scene_files(tree))
    if closure['missing_child_files'] or closure['scene_records']!=2437: raise ValueError('Scene folder/reference closure incomplete')
    if sha(BUILD/'registry.json')!=scene.REGISTRY_SHA or sha(BUILD/pkg['path'])!=pkg['sha256']:
        raise ValueError('Registry/package pin mismatch')
    if pkg['manifest_sha256']!=sha(BUILD/'manifest.json'): raise ValueError('Manifest pin mismatch')
    q=load(QA)
    if Path(q['build']).resolve()!=BUILD or q['failures'] or not q['checks'] or not all(v is True for v in q['checks'].values()) or q['passed']!=q['total']:
        raise ValueError('Independent revised-build QA required')
    if q['package_sha256']!=pkg['sha256']: raise ValueError('Independent QA package mismatch')
    return pkg

def write_logger():
    d=load(CIRCLES)
    if d['reference_package_sha256']!=scene.PACKAGE_SHA: raise ValueError('Unreviewed visual candidate provenance')
    names=[r['generated_name'] for r in d['candidates']]
    if len(names)!=11 or len(set(names))!=11: raise ValueError('Exact bounded visual candidate scope required')
    c={'candidates':names,'cloudGroup':scene.GROUP}
    template=(ROOT/'tools/p25r_visual_template.lua').read_text(encoding='utf-8')
    if template.count('__EXPECTED__')!=2: raise ValueError('Unexpected template marker count')
    # The first occurrence is explanatory comment; replace only its assignment.
    text=template.replace('local expected = __EXPECTED__','local expected = '+lua_value(c))
    if LOGGER.exists() and LOGGER.read_bytes()!=text.encode(): raise ValueError('Preserve differing helper')
    if not LOGGER.exists(): LOGGER.write_bytes(text.encode())
    dump(PREP/'visual_contracts.local.json',c)

def prepare():
    if EVIDENCE.exists() or target_profile().exists(): raise ValueError('Fresh preparation/profile only')
    pkg=validate_build();d=load(PREP/'discovery.local.json');validate_discovery(d)
    old=load(ROOT/'reports/p25_runtime02/plan.local.json')
    protected=protected_snapshot(d)
    assert_protected(load(Path(old['sessions']['Candidate'])/'protected_after.local.json'),protected,d['global_ini'])
    dump(PREP/'protected_reference.local.json',protected)
    source_check(old['source_archives']);dump(PREP/'sources_before.local.json',old['source_archives'])
    install=Path(d['installs'][0]['install_root'])
    engine=list(old['engine_code'])+fingerprints([install/name for name in (
        'lua/ge/extensions/core/camera.lua','lua/ge/extensions/core/metrics.lua','lua/ge/extensions/editor/mainMenu.lua',
        'lua/ge/extensions/freeroam/bigMapMode.lua','lua/ge/extensions/editor/objectTool.lua',
        'lua/ge/extensions/editor/ezObjectSelect/selectionQuery.lua','lua/ge/screenshot.lua','settings/inputmaps/keyboard.json','lua/ge/extensions/core/input/actions/general.json',
        'content/levels/template.zip')])
    check_engine_records(engine);dump(PREP/'engine_before.local.json',engine)
    retain={r['path']:r for r in old['retention']+old['toolchain']+old['preparation_records']}
    for name in ('completed_profile_retention.local.json','completed_sessions_retention.local.json'):
        for r in load(ROOT/'reports/p25_candidate_review'/name)['files']: retain[r['path']]=r
    paths=[p for folder in [scene.ACCEPTED,ROOT/'reports/p25_candidate_review',ROOT/'reports/p25_candidate_qa'] for p in folder.rglob('*') if p.is_file()]
    paths += [ROOT/'P2_5_RUNTIME_RESULT.md',ROOT/'P2_5_BOOTSTRAP_RESULT.md']
    for r in fingerprints(paths):retain.setdefault(r['path'],r)
    retention=sorted(retain.values(),key=lambda r:r['path']);check_retention(retention)
    dump(PREP/'retention_before.local.json',retention)
    write_logger()
    paths=[p for pattern in ('p25r*','nsjtP25r*') for p in (ROOT/'tools').glob(pattern) if p.is_file()]
    paths += list((ROOT/'tests').glob('test_p25r*.py'))
    paths += [BUILD/'manifest.json',BUILD/'registry.json',BUILD/'package.local.json',QA,CIRCLES]
    paths += [ROOT/'tools'/n for n in ('p2_runtime.py','p2_discover_runtime.ps1','p21_runtime.py','p21_0405_runtime.py','p21b_runtime.py','p24_controller.py','p24r_selector_runtime.py')]
    toolchain=fingerprints(paths);dump(PREP/'toolchain_before.local.json',toolchain)
    current=target_profile()/'current'
    plan={'schema':'nsjt-p25r-runtime-1','status':'Prepared; unapproved; no staging/launch',
        'version':VERSION,'executable':str(EXE),'executable_sha256':EXE_SHA256,'cwd':str(EXE.parent),
        'profile':str(target_profile()),'effective_userpath':str(current),
        'argv':['-userpath',str(target_profile()),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener'],
        'python_executable':sys.executable,'package':{'path':str(BUILD/pkg['path']),'destination':str(current/'mods/not_so_japan_toge.zip'),'sha256':pkg['sha256'],'size_bytes':pkg['size_bytes']},
        'logger':{'path':str(LOGGER),'sha256':sha(LOGGER),'destination':str(current/'lua/ge/extensions/nsjtP25rVisual.lua')},
        'preparation_protected_snapshot':str(PREP/'protected_reference.local.json'),
        'allowed_identical_byte_ini':d['global_ini'],'source_archives':old['source_archives'],'engine_code':engine,'retention':retention,'toolchain':toolchain,
        'preparation_records':fingerprints([PREP/n for n in FROZEN]),
        'authorization':{k:False for k in PHASES},'launch_budget':{k:0 for k in PHASES},
        'sessions':{k:str(EVIDENCE/('session_'+k.lower()+'01')) for k in PHASES},
        'reviews':{'Bootstrap':{'verified':False,'log_sha256':None,'protected_snapshot':None}},
        'approval_record':None,'approval_record_sha256':None,'original_zip_runtime_dependency':False,
        'diagnostic_placement_scope':[],'visual_only':True}
    dump(PLAN,plan)
    return {'plan':str(PLAN),'approved':False,'staged_or_launched':False,'retained_files':len(retention),'package_sha256':pkg['sha256'],'logger_sha256':plan['logger']['sha256']}

def verify_scope(p):
    rows=p.get('preparation_records',[])
    if len(rows)!=len(FROZEN) or {r['path'] for r in rows}!={str(PREP/n) for n in FROZEN}: raise ValueError('Frozen preparation scope required')
    check_retention(rows)
    for k,n in [('source_archives','sources_before.local.json'),('engine_code','engine_before.local.json'),('retention','retention_before.local.json'),('toolchain','toolchain_before.local.json')]:
        if not p.get(k) or p[k]!=load(PREP/n): raise ValueError('Integrity scope changed: '+k)
    if len(p['source_archives'])!=13:raise ValueError('Thirteen original source pins required')
    source_check(p['source_archives']);check_engine_records(p['engine_code']);check_retention(p['retention']);check_retention(p['toolchain'])

def verify_approval(p,phase):
    if not p['authorization'][phase]:return
    record=Path(p.get('approval_record') or '')
    if not record.is_file() or sha(record)!=p.get('approval_record_sha256'): raise ValueError('New explicit approval record required')
    a=load(record)
    if a.get('schema')!='nsjt-p25r-approval-1' or a.get('approved') is not True or a.get('phases')!=list(PHASES) or a.get('profile')!=str(target_profile()) or a.get('package_sha256')!=p['package']['sha256'] or a.get('diagnostic_sha256')!=p['logger']['sha256'] or a.get('diagnostic_placement_scope')!=[] or p['launch_budget'][phase]!=1:
        raise ValueError('Approval does not cover this exact scope')

def preflight(plan_path,phase):
    if Path(plan_path).resolve()!=PLAN or phase not in PHASES: raise ValueError('Unexpected native gate')
    p=load(plan_path);root=target_profile();current=root/'current'
    exact={'schema':'nsjt-p25r-runtime-1','profile':str(root),'effective_userpath':str(current),'version':VERSION,
        'executable':str(EXE),'cwd':str(EXE.parent),'executable_sha256':EXE_SHA256,'python_executable':sys.executable,
        'argv':['-userpath',str(root),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener'],
        'sessions':{k:str(EVIDENCE/('session_'+k.lower()+'01')) for k in PHASES},
        'original_zip_runtime_dependency':False,'diagnostic_placement_scope':[],'visual_only':True,
        'preparation_protected_snapshot':str(PREP/'protected_reference.local.json'),
        'allowed_identical_byte_ini':load(PREP/'discovery.local.json')['global_ini']}
    if any(p.get(k)!=v for k,v in exact.items()): raise ValueError('Unreviewed profile/context/scope')
    if p['package']['path']!=str(BUILD/'not_so_japan_toge.zip') or p['package']['destination']!=str(current/'mods/not_so_japan_toge.zip'):
        raise ValueError('Unreviewed package path')
    if p['logger']['path']!=str(LOGGER) or p['logger']['destination']!=str(current/'lua/ge/extensions/nsjtP25rVisual.lua'):
        raise ValueError('Unreviewed helper path')
    if any(set(p[k])!=set(PHASES) for k in ('authorization','launch_budget')) or any(type(v) is not bool for v in p['authorization'].values()) or any(type(v) is not int or v not in (0,1) for v in p['launch_budget'].values()):
        raise ValueError('Invalid launch authorization/budget')
    verify_scope(p);pkg=validate_build()
    if p['package']['sha256']!=pkg['sha256'] or p['package']['size_bytes']!=pkg['size_bytes'] or sha(LOGGER)!=p['logger']['sha256'] or sha(EXE)!=EXE_SHA256:
        raise ValueError('Pinned package/helper/executable changed')
    verify_approval(p,phase)
    for f in [root,current,Path(p['sessions'][phase]),EXE,LOGGER,Path(p['package']['path'])]:assert_plain(f)
    if Path(p['sessions'][phase]).exists():raise ValueError('Consumed session; no retry')
    ref=load(p['preparation_protected_snapshot'])
    if phase=='Bootstrap':
        if root.exists():raise ValueError('Fresh profile only')
    else:
        prior_bootstrap(p);ref=load(p['reviews']['Bootstrap']['protected_snapshot'])
        mods=current/'mods';assert_plain(mods)
        if not mods.is_dir() or {f.name for f in mods.iterdir()}!={'db.json'} or load(mods/'db.json')['mods']:
            raise ValueError('Reviewed empty bootstrap mods required')
        if (current/'levels').exists() or (current/'lua').exists():raise ValueError('Unexpected loose override')
    assert_protected(ref,protected_snapshot(load(PREP/'discovery.local.json')),p['allowed_identical_byte_ini'])
    return {'status':'Read-only preflight Passed','phase':phase,'authorized':p['authorization'][phase],'launch_budget':p['launch_budget'][phase],'staged_or_launched':False}

def collect(plan_path,phase):
    if Path(plan_path).resolve()!=PLAN or phase not in PHASES:raise ValueError('Unexpected evidence scope')
    p=load(plan_path);verify_scope(p);s=Path(p['sessions'][phase]);failures=[]
    assert_protected(load(s/'protected_before.local.json'),load(s/'protected_after.local.json'),p['allowed_identical_byte_ini'])
    text=read_runtime_log(s/'runtime/beamng.log')
    if 'Virtual Filesystem: user path: '+p['effective_userpath']+'\\ (Command line' not in text or 'build 302427' not in text or 'd3d12 render initialized' not in text:
        failures.append('Isolation/build/renderer mismatch')
    observations=[json.loads(l.split('P25R_OBSERVATION|',1)[1]) for l in text.splitlines() if 'P25R_OBSERVATION|' in l]
    if phase=='Bootstrap':
        if re.search(r'Level load(?:ing|ed):',text):failures.append('Bootstrap loaded a level')
    else:
        failures+=classify_mission_load(text)['mission_failures']
        if 'P25R_STOP|' in text or 'P25R_PRECHECK_PASSED' not in text or 'P25R_CAPTURE_COMPLETE' not in text:failures.append('Diagnostic assertions/capture incomplete')
        labels=[r['label'] for r in observations]
        if not labels or labels[0]!='precheck' or labels[-1]!='final' or len(labels)!=len(set(labels)):
            failures.append('Unexpected diagnostic sequence')
        if re.search(r'Unable to deserialize file .*items\.level\.json|NoMesh|unable to load shape|failed.*(?:COLLADA|XML)',text,re.I):
            failures.append('Native scene/import failure; preserve without retry')
        mods=Path(p['effective_userpath'])/'mods'
        if {f.name for f in mods.iterdir()}!={'db.json','not_so_japan_toge.zip'} or sha(p['package']['destination'])!=p['package']['sha256']:
            failures.append('Active package set/hash changed')
        if sha(p['logger']['destination'])!=p['logger']['sha256']:failures.append('Staged helper changed')
    # Screenshots are produced by ordinary local capture controls, never by this logger.
    images=[];source=Path(p['effective_userpath'])/'screenshots'
    for f in sorted(source.rglob('*')) if source.exists() else []:
        if f.is_file():
            assert_plain(f);dest=s/'screenshots'/f.relative_to(source);dest.parent.mkdir(parents=True,exist_ok=True)
            if dest.exists() and sha(dest)!=sha(f):raise ValueError('Preserve differing collected screenshot')
            if not dest.exists():shutil.copyfile(f,dest)
            images.append({'path':str(dest),'source':str(f),'sha256':sha(dest),'size_bytes':dest.stat().st_size})
    dump(s/'observations.local.json',observations);dump(s/'screenshots.local.json',images)
    dump(s/'integrity_closure.local.json',{'test_failures':failures,'source_archives_verified':len(p['source_archives']),
        'retained_files_verified':len(p['retention']),'protected_bytes_verified':True,
        'visual_acceptance':'Unknown until image/view/human review; missing screenshots are not a visual pass',
        'scene_packaging_native_acceptance':'Unknown until preserved log review','native_numerical_physical_equivalence':'Unknown'})
    return {'phase':phase,'test_failures':failures,'observations':len(observations),'screenshot_files':len(images)}

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('command',choices=['prepare','preflight','collect']);a.add_argument('plan',nargs='?',default=str(PLAN));a.add_argument('phase',nargs='?',choices=PHASES,default='Bootstrap');n=a.parse_args()
    print(json.dumps(prepare() if n.command=='prepare' else (preflight(n.plan,n.phase) if n.command=='preflight' else collect(n.plan,n.phase))))
