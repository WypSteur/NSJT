"""Read-only runtime gates and evidence checks; never launch/stage the game."""
import argparse
import json
import re
from pathlib import Path
import sys
import zipfile

from p21_probe import LEVEL, PILOTS, sha, dump, verify
from p2_runtime import protected_snapshot


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def read_runtime_log(path):
    # Native logs can mix Windows code-page device strings with UTF-8. Match
    # p2_runtime's tolerant inspection; never rewrite the authoritative bytes.
    return Path(path).read_bytes().decode('utf-8-sig',errors='replace')


def assert_plain(path):
    """Reject existing symlink/junction ancestors, not just final profile aliasing."""
    p=Path(path).absolute()
    for ancestor in (p,*p.parents):
        if ancestor.exists() and ancestor.resolve()!=ancestor:
            raise ValueError('Path alias/reparse redirection: '+str(ancestor))


def fingerprints(paths):
    return [{'path':str(p.resolve()),'sha256':sha(p)} for p in sorted(set(paths)) if p.is_file()]


def check_retention(rows):
    if not all(Path(r['path']).is_file() and sha(r['path'])==r['sha256'] for r in rows):
        raise ValueError('Completed baseline/source retention mismatch')


def archive_check(plan):
    rows=load(plan['archive_baseline'])
    for r in rows:
        p=Path(plan['sources'])/r['archive']
        if sha(p)!=r['sha256']: raise ValueError('Original archive integrity mismatch: '+str(p))
    return len(rows)


def package(build,variant,destination):
    verify(build)
    root=Path(build)/variant
    if Path(destination).exists(): raise ValueError('Package exists; never overwrite')
    with zipfile.ZipFile(destination,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for p in sorted((root/'levels').rglob('*')):
            if p.is_file():
                entry=zipfile.ZipInfo(p.relative_to(root).as_posix(),date_time=(2020,1,1,0,0,0))
                entry.compress_type=zipfile.ZIP_DEFLATED
                z.writestr(entry,p.read_bytes())


def preflight(plan_path,phase):
    plan=load(plan_path)
    assert_plain(plan['profile'])
    assert_plain(plan['build'])
    expected=Path.home()/'BeamNG_P21'/'probe01'
    if Path(plan['profile'])!=expected or Path(plan['effective_userpath'])!=expected/'current':
        raise ValueError('Unexpected isolated profile')
    if sha(plan['executable'])!=plan['executable_sha256']: raise ValueError('Executable changed')
    if sha(plan['wrapper'])!=plan['wrapper_sha256']: raise ValueError('Reviewed wrapper changed')
    check_retention(plan['retention'])
    archive_check(plan)
    for pilot,(stage,pin,_) in PILOTS.items():
        source=plan['source_packages'][pilot]
        if Path(source['path'])!=Path(plan['sources'])/(stage+'.zip') or source['sha256']!=pin or sha(source['path'])!=pin:
            raise ValueError('Unexpected source package')
    verify(plan['build'])
    for v,p in plan['packages'].items():
        if sha(p['path'])!=p['sha256']: raise ValueError('Probe package changed')
        with zipfile.ZipFile(p['path']) as z:
            source=Path(plan['build'])/v
            expected_files={p.relative_to(source).as_posix():sha(p) for p in (source/'levels').rglob('*') if p.is_file()}
            actual={n:__import__('hashlib').sha256(z.read(n)).hexdigest() for n in z.namelist()}
            if actual!=expected_files: raise ValueError('Package does not match generated scene')
    root=Path(plan['profile']);current=Path(plan['effective_userpath'])
    session=Path(plan['sessions'][phase])
    if session.exists(): raise ValueError('Session exists; no retry/reuse')
    if phase=='Bootstrap':
        if root.exists(): raise ValueError('Bootstrap root already exists')
    else:
        gate=plan['reviews']['Bootstrap' if phase=='Control' else 'Control']
        if not gate['verified'] or not gate.get('log_sha256'):
            raise ValueError('Previous phase needs explicit evidence review')
        previous=Path(plan['sessions']['Bootstrap' if phase=='Control' else 'Control'])
        if sha(previous/'runtime/beamng.log')!=gate['log_sha256'] or sha(current/'beamng.log')!=gate['log_sha256']:
            raise ValueError('Reviewed previous log changed')
        closure=load(previous/'closure.local.json')
        if closure['ExitCode']!=0 or closure['Failure'] or closure['CollectionErrors']:
            raise ValueError('Previous native phase failed or evidence incomplete')
        log=read_runtime_log(previous/'runtime/beamng.log')
        paths=re.findall(r'Virtual Filesystem: user path: (.*?) \(Command line',log)
        if paths!=[str(current)+'\\'] or 'd3d12 render initialized' not in log:
            raise ValueError('Effective userpath/renderer not confirmed')
        if phase=='Pair' and not all(gate.get(k) is True for k in ('rendering','material_resolution','physical_contact','protected_integrity')):
            raise ValueError('Control runtime/human acceptance incomplete')
        if (current/'levels').exists(): raise ValueError('Unexpected level overrides')
        mods=current/'mods'
        assert_plain(mods)
        allowed={'db.json'} if phase=='Control' else {'db.json','gameproject_akina_day_dry.zip','japan_p21_probe_control.zip'}
        if {p.name for p in mods.iterdir()}!=allowed: raise ValueError('Unexpected mod file set')
        db=load(mods/'db.json')
        active=[v for v in db['mods'].values() if v.get('active')]
        if phase=='Control' and db['mods']: raise ValueError('Bootstrap mod database is not empty')
        if phase=='Pair':
            if len(active)!=2: raise ValueError('Control profile active package count differs')
            if sha(mods/'gameproject_akina_day_dry.zip')!=PILOTS['akina'][1] or sha(mods/'japan_p21_probe_control.zip')!=plan['packages']['control']['sha256']:
                raise ValueError('Staged control packages changed')
    return {'phase':phase,'status':'Read-only preflight passed; no staging/launch', 'archives':13}


def prepare(discovery,build,sources,output):
    """Create local review plan and metadata packages outside every runtime profile."""
    output=Path(output).resolve(); build=Path(build).resolve(); sources=Path(sources).resolve()
    if output.exists(): raise ValueError('Preparation directory exists; never overwrite')
    d=load(discovery)
    if d['running_beamng_processes']: raise ValueError('Game process already running')
    installs=[i for i in d['installs'] if i['file_version']=='0.40.4.0.296339']
    if len(installs)!=1: raise ValueError('Ambiguous/unexpected installed build')
    i=installs[0]
    profile=Path.home()/'BeamNG_P21'/'probe01'
    assert_plain(profile)
    if profile.exists(): raise ValueError('Proposed new profile already exists')
    repo=Path(__file__).resolve().parents[1]
    # Retain all completed report evidence and observed profile controls, never caches.
    paths=[]
    for stage,folder in [('akina','probe01'),('akagi','akagi01')]:
        paths += [p for p in (repo/'reports/p2'/stage).rglob('*') if p.is_file()]
        paths += [repo/('P2_'+stage.upper()+'_RUNTIME_BASELINE.md'),repo/('tools/p2_'+stage+'_native_baseline.ps1')]
        current=Path.home()/'BeamNG_P20R'/folder/'current'
        paths += [current/'beamng.log',current/'mods/db.json']
        paths += list((current/'mods').glob('*.zip'))
        paths += [p for p in (current/'settings').rglob('*') if p.is_file()]
    output.mkdir(parents=True)
    dump(output/'protected.local.json',protected_snapshot(d))
    packages={}
    for variant in ('control','pair'):
        path=output/('japan_p21_probe_'+variant+'.zip')
        package(build,variant,path)
        packages[variant]={'path':str(path),'sha256':sha(path)}
    wrapper=repo/'tools/p21_native_probe.ps1'
    plan=dict(status='Prepared; no staging or launch authorized',profile=str(profile),effective_userpath=str(profile/'current'),
              executable=i['executable'],executable_sha256=i['executable_sha256'],cwd=str(Path(i['executable']).parent),
              argv=['-userpath',str(profile),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener'],
              python_executable=sys.executable,wrapper=str(wrapper),wrapper_sha256=sha(wrapper),
              build=str(build),sources=str(sources),packages=packages,
              source_packages={p:dict(path=str(sources/(s+'.zip')),sha256=h) for p,(s,h,_) in PILOTS.items()},
              archive_baseline=str(repo/'docs/p0/archive_integrity_baseline.json'),retention=fingerprints(paths),
              preparation_protected_snapshot=str(output/'protected.local.json'),allowed_identical_byte_ini=d['global_ini'],
              sessions={p:str(output/('session_'+p.lower()+'01')) for p in ('Bootstrap','Control','Pair')},
              authorization={p:False for p in ('Bootstrap','Control','Pair')},
              reviews={p:dict(verified=False,log_sha256=None,protected_snapshot=None) for p in ('Bootstrap','Control')},
              launch_budget=dict(Bootstrap=1,Control=1,Pair=0),rights='Unknown; private local experimentation only')
    dump(output/'plan.local.json',plan)
    preflight(output/'plan.local.json','Bootstrap')
    return {'status':'Prepared; no profile/staging/launch', 'plan':str(output/'plan.local.json'), 'retained_files':len(plan['retention'])}


def collect(plan_path,phase):
    """Hash closure and captures, including failures; retain partial result explicitly."""
    plan=load(plan_path);session=Path(plan['sessions'][phase]);current=Path(plan['effective_userpath'])
    result={'phase':phase,'runtime_acceptance':'Unknown; needs log review and human observations','errors':[]}
    for label,fn in [('all_source_archives',lambda:archive_check(plan)),
                     ('completed_baselines',lambda:check_retention(plan['retention']))]:
        try: result[label]=fn() if label=='all_source_archives' else (fn() is None)
        except Exception as e: result['errors'].append(label+': '+str(e))
    screenshots=[]
    for p in sorted((current/'screenshots').rglob('*.png')):
        try:
            h=sha(p);out=session/'screenshots'/(h+p.suffix)
            out.parent.mkdir(parents=True,exist_ok=True)
            if not out.exists():
                with out.open('xb') as f: f.write(p.read_bytes())
            screenshots.append(dict(source=str(p),copy=str(out),sha256=h,copy_sha256=sha(out)))
        except Exception as e:result['errors'].append(str(e))
    dump(session/'screenshots.local.json',screenshots)
    result['staged_packages']=fingerprints(list((current/'mods').glob('*.zip')))
    expected={}
    if phase!='Bootstrap':
        for pilot in (['akina'] if phase=='Control' else ['akina','akagi']):
            p=plan['source_packages'][pilot];expected[Path(p['path']).name]=p['sha256']
        variant='control' if phase=='Control' else 'pair'
        expected['japan_p21_probe_'+variant+'.zip']=plan['packages'][variant]['sha256']
    actual={Path(r['path']).name:r['sha256'] for r in result['staged_packages']}
    if actual!=expected:result['errors'].append('Staged package set/hash mismatch')
    dump(session/'integrity_closure.local.json',result)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='command',required=True)
    for name in ('preflight','collect'):
        q=s.add_parser(name);q.add_argument('plan',type=Path);q.add_argument('phase',choices=['Bootstrap','Control','Pair'])
    q=s.add_parser('prepare');q.add_argument('--discovery',type=Path,required=True);q.add_argument('--build',type=Path,required=True);q.add_argument('--sources',type=Path,required=True);q.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    result=prepare(a.discovery,a.build,a.sources,a.output) if a.command=='prepare' else (preflight if a.command=='preflight' else collect)(a.plan,a.phase)
    print(json.dumps(result,indent=2))
    if result.get('errors'): raise SystemExit(1)


if __name__=='__main__': main()
