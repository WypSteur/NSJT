"""Separate 0.40.5 preparation/gates; no game start or user-profile mutation.

Never re-pin or reuse the completed 0.40.4 plan. Revalidate the corrected
Akina Control on 0.40.5 before adding Akagi; old results remain references.
"""
import argparse
from pathlib import Path
import json
import hashlib
import re
import sys
import zipfile

from p21_probe import PILOTS, sha, dump, verify
from p21_runtime import (load, assert_plain, fingerprints, check_retention,
                         archive_check, package, collect, read_runtime_log)
from p2_runtime import protected_snapshot

VERSION='0.40.5.0.302427'
EXE_SHA256='43f546374d820e7249d0307cb44767f1253922c3334b4c03f59585ca93a53aea'
PROFILE_NAME='probe0405_01'


def target_profile():
    return Path.home()/'BeamNG_P21'/PROFILE_NAME


def validate_discovery(discovery):
    if discovery['running_beamng_processes']:
        raise ValueError('BeamNG is running; leave external sessions alone and stop')
    matches=[i for i in discovery['installs'] if i['file_version']==VERSION]
    if len(matches)!=1 or matches[0]['executable_sha256']!=EXE_SHA256:
        raise ValueError('Expected exact reviewed0.40.5 build/hash')
    return matches[0]


def validate_control_evidence(path):
    r=load(path)
    if (r['exit_code']!=0 or not r['checks'] or not all(r['checks'].values())
        or r['human_observation']!='Yes—support, steering and braking worked'):
        raise ValueError('Prior Akina Control evidence is not accepted')
    return r


def check_engine_records(rows):
    """Installed files and an archive member are distinct provenance records."""
    for row in rows:
        if 'path' in row:
            if not Path(row['path']).is_file() or sha(row['path'])!=row['sha256']:
                raise ValueError('Reviewed installed file changed: '+row['path'])
        else:
            with zipfile.ZipFile(row['archive']) as z:
                payload=z.read(row['member'])
            if hashlib.sha256(payload).hexdigest()!=row['sha256']:
                raise ValueError('Reviewed installed archive member changed: '+row['member'])


def preflight(plan_path,phase):
    p=load(plan_path)
    root=target_profile();current=root/'current'
    if p['profile']!=str(root) or p['effective_userpath']!=str(current) or p['version']!=VERSION:
        raise ValueError('Unexpected0.40.5 plan/profile')
    for path in [root,Path(p['build']),Path(p['sessions'][phase])]:assert_plain(path)
    if Path(p['sessions'][phase]).resolve()!=Path(plan_path).resolve().parent/('session_'+phase.lower()+'01'):
        raise ValueError('Session is outside the reviewed evidence directory')
    if sha(p['executable'])!=EXE_SHA256 or p['executable_sha256']!=EXE_SHA256:
        raise ValueError('Reviewed0.40.5 executable changed')
    check_retention(p['toolchain']);check_retention(p['retention']);check_engine_records(p['engine_code']);archive_check(p)
    validate_control_evidence(p['prior_control_review'])
    verify(p['build'])
    for pilot,(stage,pin,_) in PILOTS.items():
        source=p['source_packages'][pilot]
        if Path(source['path'])!=Path(p['sources'])/(stage+'.zip') or source['sha256']!=pin or sha(source['path'])!=pin:
            raise ValueError('Unexpected original package')
    for variant,zipped in p['packages'].items():
        if sha(zipped['path'])!=zipped['sha256']:raise ValueError('Generated probe package changed')
        source=Path(p['build'])/variant
        expected={f.relative_to(source).as_posix():sha(f) for f in (source/'levels').rglob('*') if f.is_file()}
        with zipfile.ZipFile(zipped['path']) as z:
            if len(z.namelist())!=len(set(z.namelist())):raise ValueError('Duplicate packaged entries')
            actual={n:__import__('hashlib').sha256(z.read(n)).hexdigest() for n in z.namelist()}
        if expected!=actual:raise ValueError('Probe package does not match reviewed build')
    if Path(p['sessions'][phase]).exists():raise ValueError('Session exists; no retry or reuse')
    if phase=='Bootstrap':
        if root.exists():raise ValueError('New bootstrap profile already exists')
    elif phase in ('Control','Pair'):
        prior='Bootstrap' if phase=='Control' else 'Control'
        gate=p['reviews'][prior];previous=Path(p['sessions'][prior])
        if not gate['verified'] or not gate['log_sha256']:raise ValueError('Prior phase evidence review required')
        if sha(previous/'runtime/beamng.log')!=gate['log_sha256'] or sha(current/'beamng.log')!=gate['log_sha256']:
            raise ValueError('Reviewed previous log changed')
        closure=load(previous/'closure.local.json')
        if closure['ExitCode']!=0 or closure['Failure'] or closure['CollectionErrors']:
            raise ValueError('Previous phase failed or evidence incomplete')
        log=read_runtime_log(previous/'runtime/beamng.log')
        if (re.findall(r'Virtual Filesystem: user path: (.*?) \(Command line',log)!=[str(current)+'\\']
            or 'd3d12 render initialized' not in log or 'build 302427' not in log):
            raise ValueError('Prior isolation/version/renderer contract failed')
        if phase=='Control' and '|GELua.levelLoading|' in log:raise ValueError('Bootstrap loaded a level')
        if phase=='Pair':
            required=('rendering','material_resolution','physical_contact','protected_integrity','spawn_alignment')
            if not all(gate.get(k) is True for k in required):raise ValueError('Corrected0.40.5 Control acceptance incomplete')
            if [v.strip() for v in re.findall(r'Level loaded: (.*)',log)]!=['/levels/japan_p21_probe/main.level.json']:
                raise ValueError('Control did not load exactly the probe level')
        assert_plain(current/'mods')
        expected_mods={'db.json'} if phase=='Control' else {'db.json','gameproject_akina_day_dry.zip','japan_p21_probe_control.zip'}
        if (current/'levels').exists() or {x.name for x in (current/'mods').iterdir()}!=expected_mods:
            raise ValueError('Profile contains unexpected mods/overrides')
        mods=load(current/'mods/db.json')['mods']
        if phase=='Control' and mods!={}:raise ValueError('Bootstrap mod database not empty')
        if phase=='Pair':
            if set(mods)!={'gameproject_akina_day_dry','japan_p21_probe_control'} or not all(x['active'] is True for x in mods.values()):
                raise ValueError('Unexpected Control active-mod state')
            if (sha(current/'mods/gameproject_akina_day_dry.zip')!=PILOTS['akina'][1]
                or sha(current/'mods/japan_p21_probe_control.zip')!=p['packages']['control']['sha256']):
                raise ValueError('Staged Control bytes changed')
    else:raise ValueError('Unsupported phase')
    return dict(phase=phase,status='Read-only0.40.5 preflight passed; no staging/launch',prior_control='0.40.4 cross-version reference',archives=13)


def prepare(discovery,build,sources,output):
    d=load(discovery);install=validate_discovery(d)
    root=target_profile();assert_plain(root)
    if root.exists():raise ValueError('Fresh0.40.5 profile already exists')
    out=Path(output).resolve();build=Path(build).resolve();sources=Path(sources).resolve()
    if out.exists():raise ValueError('Preparation output exists; never overwrite')
    repo=Path(__file__).resolve().parents[1]
    old=load(repo/'reports/p21/runtime/plan.local.json')
    check_retention(old['retention']);archive_check(old)
    review=repo/'reports/p21/control_review/verification.local.json'
    validate_control_evidence(review);verify(build)
    paths=[Path(r['path']) for r in old['retention']]
    # Preserve original P2.1 records/profile too. Living implementation/next-action
    # documents are intentionally not fingerprinted as immutable session evidence.
    for folder in ('runtime','control_review','bootstrap_review'):
        paths += [f for f in (repo/'reports/p21'/folder).rglob('*') if f.is_file()]
    old_current=Path(old['effective_userpath'])
    paths += [old_current/'beamng.log',old_current/'mods/db.json',repo/'P2_1_CONTROL_RESULT.md']
    paths += list((old_current/'mods').glob('*.zip'))
    paths += [f for f in (old_current/'settings').rglob('*') if f.is_file()]
    wrapper=repo/'tools/p21_0405_native_probe.ps1'
    toolpaths=[wrapper,Path(__file__),repo/'tools/p21_runtime.py',repo/'tools/p21_probe.py',
               repo/'tools/p2_runtime.py',repo/'tools/p2_discover_runtime.ps1']
    engine_code=load(repo/'reports/p21/0405_preparation/code_fingerprints.local.json')
    if isinstance(engine_code,dict):engine_code=engine_code['files']
    check_engine_records(engine_code)
    out.mkdir(parents=True)
    dump(out/'protected.local.json',protected_snapshot(d))
    packages={}
    for variant in ('control','pair'):
        zipped=out/('japan_p21_probe_'+variant+'.zip');package(build,variant,zipped)
        packages[variant]=dict(path=str(zipped),sha256=sha(zipped))
    p=dict(schema='p21-runtime0405-1',status='Prepared; no staging/launch approval',version=VERSION,
           profile=str(root),effective_userpath=str(root/'current'),executable=install['executable'],
           executable_sha256=EXE_SHA256,cwd=str(Path(install['executable']).parent),
           argv=['-userpath',str(root),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener'],
           python_executable=sys.executable,wrapper=str(wrapper),wrapper_sha256=sha(wrapper),toolchain=fingerprints(toolpaths),
           build=str(build),sources=str(sources),packages=packages,engine_code=engine_code,
           source_packages={pilot:dict(path=str(sources/(stage+'.zip')),sha256=pin) for pilot,(stage,pin,_) in PILOTS.items()},
           prior_control_review=str(review),prior_control_version='0.40.4.0.296339',
           archive_baseline=old['archive_baseline'],retention=fingerprints(paths),
           preparation_protected_snapshot=str(out/'protected.local.json'),allowed_identical_byte_ini=d['global_ini'],
           sessions={phase:str(out/('session_'+phase.lower()+'01')) for phase in ('Bootstrap','Control','Pair')},
           authorization=dict(Bootstrap=False,Control=False,Pair=False),launch_budget=dict(Bootstrap=1,Control=1,Pair=1),
           reviews={phase:dict(verified=False,log_sha256=None,protected_snapshot=None) for phase in ('Bootstrap','Control')},
           human_pair_reposition='Proposed F8/free-camera and F7 solely as test-fixture placement; requires explicit Pair approval',
           rights='Unknown; private local technical experimentation only')
    dump(out/'plan.local.json',p)
    preflight(out/'plan.local.json','Bootstrap')
    return dict(status='Prepared outside profiles; no staging/launch',plan=str(out/'plan.local.json'),retained_files=len(p['retention']),packages={v:x['sha256'] for v,x in packages.items()})


def collect_updated(plan_path,phase):
    result=collect(plan_path,phase);p=load(plan_path)
    for name,fn in [('engine_fingerprints',lambda:check_engine_records(p['engine_code'])),
                    ('toolchain_fingerprints',lambda:check_retention(p['toolchain']))]:
        try:fn();result[name]=True
        except Exception as error:result[name]=False;result['errors'].append(name+': '+str(error))
    dump(Path(p['sessions'][phase])/'integrity_closure.local.json',result)
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    for name in ('preflight','collect'):
        q=sub.add_parser(name);q.add_argument('plan',type=Path);q.add_argument('phase',choices=['Bootstrap','Control','Pair'])
    q=sub.add_parser('prepare')
    for arg in ('discovery','build','sources','output'):q.add_argument('--'+arg,type=Path,required=True)
    a=parser.parse_args()
    if a.command=='prepare':result=prepare(a.discovery,a.build,a.sources,a.output)
    elif a.command=='preflight':result=preflight(a.plan,a.phase)
    else:result=collect_updated(a.plan,a.phase)
    print(json.dumps(result,indent=2))
    if result.get('errors'):raise SystemExit(1)


if __name__=='__main__':main()
