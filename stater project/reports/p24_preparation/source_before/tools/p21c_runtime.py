"""New P2.1C gates/evidence only; never launch or stage a game from Python.

Reuse the byte-identical prepared source-equivalent skin package. An effective
binding verdict requires independent renderer-facing evidence, not these guards.
"""
import argparse
import hashlib
from pathlib import Path
import sys
import zipfile
import json

from p21_probe import dump, sha
from p21_runtime import (load, fingerprints, assert_plain, check_retention, archive_check)
from p21b_runtime import prior_bootstrap, assert_protected
from p21_0405_runtime import VERSION, EXE_SHA256, validate_discovery, check_engine_records
from p2_runtime import protected_snapshot

PHASES = ('Bootstrap', 'Skin')
SKIN_SHA = '7c3f27745c1af7d3f5e568f87dbe242dea1bcee25f7da76ac126d4254dd10ed0'
REPO = Path(__file__).resolve().parents[1]
BUILD = REPO / 'build/p21b/release02'


def target_profile():
    return Path.home() / 'BeamNG_P21C' / 'skin01'


def validate_shape(p, plan_path, phase):
    if phase not in PHASES: raise ValueError('Only new Bootstrap/Skin gates exist; no completed characterization or full-stage retry')
    root = target_profile()
    if p['profile'] != str(root) or p['effective_userpath'] != str(root / 'current'):
        raise ValueError('Only the fresh P2.1C profile is permitted')
    if p['version'] != VERSION or p['executable_sha256'] != EXE_SHA256:
        raise ValueError('Unexpected version/build pin')
    if p['argv'] != ['-userpath', str(root), '-nosteam', '-notelemetry', '-nosubmitcrashreport', '-nocmdlistener']:
        raise ValueError('Arguments differ from proven context')
    if Path(p['cwd']) != Path(p['executable']).parent or Path(p['cwd']).name != 'Bin64':
        raise ValueError('Expected pinned Bin64 working directory')
    session = Path(p['sessions'][phase])
    if session.resolve() != Path(plan_path).resolve().parent / ('session_' + phase.lower() + '01'):
        raise ValueError('Session outside reviewed evidence root')
    for path in (root, root/'current', session): assert_plain(path)
    if session.exists(): raise ValueError('Session exists; no retry or reuse')
    if phase == 'Bootstrap' and root.exists(): raise ValueError('Fresh profile already exists')


def validate_package(record, build=BUILD):
    if record['variant'] != 'skin' or record['sha256'] != SKIN_SHA or sha(record['path']) != SKIN_SHA:
        raise ValueError('Only byte-identical prepared skin package is permitted')
    source = Path(build) / 'skin'
    expected = {f.relative_to(source).as_posix(): sha(f) for f in (source/'levels').rglob('*') if f.is_file()}
    with zipfile.ZipFile(record['path']) as z:
        if len(z.namelist()) != len(set(z.namelist())): raise ValueError('Duplicate ZIP entries')
        actual = {n: hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}
    if not expected or expected != actual or record['entries'] != actual:
        raise ValueError('Skin package differs from the prepared source-equivalent subtree')
    if any(not n.startswith('levels/japan_p21b_material/') or n.lower().endswith(('.dae','.dds','.ter','.cdae')) for n in actual):
        raise ValueError('Unexpected embedded source asset or level')


def preflight(plan_path, phase):
    p = load(plan_path); validate_shape(p, plan_path, phase)
    if sha(p['executable']) != EXE_SHA256: raise ValueError('Executable changed')
    if Path(p['build']).resolve() != BUILD.resolve(): raise ValueError('Prepared build root changed')
    check_retention(p['retention']); check_retention(p['toolchain']); check_engine_records(p['engine_code']); archive_check(p)
    from p21b_material import verify
    verify(p['build']); validate_package(p['package'], p['build'])
    if phase == 'Skin':
        prior_bootstrap(p)
        current = Path(p['effective_userpath']); mods = current/'mods'; assert_plain(mods)
        if {r.name for r in mods.iterdir()} != {'db.json'} or load(mods/'db.json')['mods']:
            raise ValueError('New bootstrap mods must remain empty')
        if (current/'levels').exists(): raise ValueError('Unexpected loose level override')
    return {'phase':phase,'status':'Read-only preflight passed; no staging/launch','approval':p['authorization'][phase]}


def prepare(discovery, output, inspection):
    d = load(discovery); install = validate_discovery(d)
    root = target_profile(); assert_plain(root)
    if root.exists(): raise ValueError('Fresh isolated root already exists')
    out = Path(output).resolve()
    if out.exists(): raise ValueError('Preparation exists; preserve history')
    old = load(REPO/'reports/p21b_runtime01/plan.local.json')
    result = load(REPO/'reports/p21b_characterize_review/verification.local.json')
    if result['exit_code'] != 0 or not all(result['checks'].values()):
        raise ValueError('Prior characterization evidence is incomplete')
    check_retention(old['retention']);check_retention(old['toolchain']);check_engine_records(old['engine_code']);archive_check(old)
    from p21b_material import verify
    verify(BUILD)
    package = BUILD/'japan_p21b_material_skin.zip'
    with zipfile.ZipFile(package) as z:
        entries={n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}
    pkg={'variant':'skin','path':str(package),'sha256':SKIN_SHA,'entries':entries}
    validate_package(pkg)
    retain=[Path(r['path']) for r in old['retention']]
    for folder in ('p21b_runtime01','p21b_bootstrap_review','p21b_characterize_review','p21b_preparation','p21b_p22_qa'):
        retain += [f for f in (REPO/'reports'/folder).rglob('*') if f.is_file() and '__pycache__' not in f.parts]
    prior_current=Path(old['effective_userpath'])
    # Preserve the entire completed P2.1B profile, not only its logs/mod settings.
    retain += [f for f in prior_current.rglob('*') if f.is_file()]
    retain += [REPO/'P2_1B_CHARACTERIZATION_RESULT.md', REPO/'P2_1B_RUNTIME_PREPARATION.md']
    retain += [f for f in BUILD.rglob('*') if f.is_file()]
    toolpaths=[Path(r['path']) for r in old['toolchain']]
    toolpaths += [Path(__file__),REPO/'tools/p21c_native_skin.ps1',REPO/'configs/p21c_visual_checks.json']
    if not all(f.is_file() for f in toolpaths): raise ValueError('Required tool/config missing')
    inspected=load(inspection)
    extra=inspected.get('files',inspected.get('records',[]))
    if not extra:raise ValueError('Installed inspection provenance is empty')
    engine_index={}
    for row in old['engine_code']+extra:
        key=('path',row['path']) if 'path' in row else ('member',row['archive'],row['member'])
        if key in engine_index and engine_index[key]['sha256']!=row['sha256']:
            raise ValueError('Conflicting installed fingerprint observations')
        engine_index[key]=row
    engine=list(engine_index.values())
    check_engine_records(engine)
    out.mkdir(parents=True)
    dump(out/'protected.local.json',protected_snapshot(d))
    p={'schema':'p21c-native-1','status':'Prepared; all authorization false; no staging/launch',
       'version':VERSION,'profile':str(root),'effective_userpath':str(root/'current'),
       'executable':install['executable'],'executable_sha256':EXE_SHA256,'cwd':str(Path(install['executable']).parent),
       'argv':['-userpath',str(root),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener'],
       'python_executable':sys.executable,'build':str(BUILD),'package':pkg,
       'retention':fingerprints(retain),'toolchain':fingerprints(toolpaths),'engine_code':engine,
       'sources':old['sources'],'source_packages':old['source_packages'],'archive_baseline':old['archive_baseline'],
       'preparation_protected_snapshot':str(out/'protected.local.json'),'allowed_identical_byte_ini':d['global_ini'],
       'sessions':{phase:str(out/('session_'+phase.lower()+'01')) for phase in PHASES},
       'authorization':{phase:False for phase in PHASES},'launch_budget':{phase:1 for phase in PHASES},
       'reviews':{'Bootstrap':{'verified':False,'log_sha256':None,'protected_snapshot':None}},
       'effective_binding_verdict':'Unknown; must corroborate source-equivalent fields with exclusive renderer-facing focus evidence',
       'editor_scope':'Human read-only material selection/highlight/isolate; restore Off; no Save, Apply, material/LOD/scene changes',
       'rights':'Unknown; private local experimentation only'}
    dump(out/'plan.local.json',p);preflight(out/'plan.local.json','Bootstrap')
    return {'status':p['status'],'plan':str(out/'plan.local.json'),'retained_files':len(p['retention']),'toolchain':len(p['toolchain']),'engine_fingerprints':len(engine)}


def collect(plan_path, phase):
    p=load(plan_path);s=Path(p['sessions'][phase]);current=Path(p['effective_userpath'])
    result={'phase':phase,'errors':[],'runtime_acceptance':'Unknown; effective binding evidence required, no automatic pass from raw targets'}
    for label,fn in [('source_archives',lambda:archive_check(p)),('retention',lambda:check_retention(p['retention'])),
                     ('toolchain',lambda:check_retention(p['toolchain'])),('engine',lambda:check_engine_records(p['engine_code']))]:
        try: result[label]=fn() if label=='source_archives' else (fn() is None)
        except Exception as e: result['errors'].append(label+': '+str(e))
    expected={}
    if phase=='Skin':
        expected={Path(v['path']).name:v['sha256'] for v in p['source_packages'].values()}
        expected['japan_p21b_material.zip']=SKIN_SHA
    result['staged_packages']=fingerprints(list((current/'mods').glob('*.zip')))
    if {Path(r['path']).name:r['sha256'] for r in result['staged_packages']}!=expected:
        result['errors'].append('Staged package set/hash differs')
    captures=[]
    for path in sorted((current/'screenshots').rglob('*.png')):
        try:
            h=sha(path);dest=s/'screenshots'/(h+'.png');dest.parent.mkdir(parents=True,exist_ok=True)
            if not dest.exists():
                with dest.open('xb') as f:f.write(path.read_bytes())
            captures.append({'source':str(path),'copy':str(dest),'sha256':h,'copy_sha256':sha(dest)})
        except Exception as e:result['errors'].append(str(e))
    dump(s/'screenshots.local.json',captures);dump(s/'integrity_closure.local.json',result)
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    q=sub.add_parser('prepare')
    for arg in ('discovery','output','inspection'):q.add_argument('--'+arg,type=Path,required=True)
    for name in ('preflight','collect'):
        q=sub.add_parser(name);q.add_argument('plan',type=Path);q.add_argument('phase',choices=PHASES)
    a=parser.parse_args();r=prepare(a.discovery,a.output,a.inspection) if a.command=='prepare' else (preflight if a.command=='preflight' else collect)(a.plan,a.phase)
    print(json.dumps(r,indent=2))
    if r.get('errors'):raise SystemExit(1)


if __name__=='__main__':main()
