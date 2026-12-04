"""Prepare/check new material-fixture sessions; never launch or stage a game.

Only generated evidence/plans are written. Native staging/launch is a separate,
human-operated, explicitly authorized PowerShell step. No full-stage launch gate.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import zipfile

from p21_probe import dump, sha
from p21_runtime import (archive_check, assert_plain, check_retention, fingerprints,
                         load, read_runtime_log)
from p21_0405_runtime import VERSION, EXE_SHA256, check_engine_records, validate_discovery
from p2_runtime import protected_snapshot

PHASES = ('Bootstrap', 'Characterize')


def target_profile():
    return Path.home() / 'BeamNG_P21B' / 'conflict01'


def assert_protected(first, second, allowed_ini):
    a = {r['path']: r for r in first['files']}
    b = {r['path']: r for r in second['files']}
    if set(a) != set(b) or first.get('registry_userpath_override') != second.get('registry_userpath_override'):
        raise ValueError('Protected set/registry changed')
    for key in a:
        if a[key]['sha256'] != b[key]['sha256'] or a[key]['size_bytes'] != b[key]['size_bytes']:
            raise ValueError('Protected contents changed: ' + key)
        if a[key]['mtime_ns'] != b[key]['mtime_ns'] and key != allowed_ini:
            raise ValueError('Unexpected protected timestamp: ' + key)


def prior_bootstrap(plan):
    """Actual empty-session evidence and explicit review are both required."""
    gate = plan['reviews']['Bootstrap']
    if not gate.get('verified') or not gate.get('log_sha256'):
        raise ValueError('Bootstrap coordinator evidence review required')
    session = Path(plan['sessions']['Bootstrap'])
    closure = load(session / 'closure.local.json')
    if closure['ExitCode'] != 0 or closure['Failure'] or closure['CollectionErrors']:
        raise ValueError('Bootstrap did not close cleanly')
    current = Path(plan['effective_userpath'])
    if sha(session / 'runtime/beamng.log') != gate['log_sha256'] or sha(current / 'beamng.log') != gate['log_sha256']:
        raise ValueError('Reviewed bootstrap log changed')
    log = read_runtime_log(session / 'runtime/beamng.log')
    expected = 'Virtual Filesystem: user path: ' + str(current) + '\\ (Command line'
    if expected not in log or 'build 302427' not in log or 'd3d12 render initialized' not in log:
        raise ValueError('Bootstrap isolation/version/renderer not established')
    if 'Level loaded:' in log or 'Level loading:' in log:
        raise ValueError('Bootstrap unexpectedly loaded a level')
    if not all(s in log for s in ('Steam not in use', 'SaveData cloud sync status: inactive', 'Command listener disabled')):
        raise ValueError('Bootstrap suppression context not established')
    return gate


def validate_shape(p, plan_path, phase):
    if phase not in PHASES:
        raise ValueError('No full-stage, skin or follow-up launch gate exists here')
    root = target_profile(); current = root / 'current'
    if p['profile'] != str(root) or p['effective_userpath'] != str(current):
        raise ValueError('Only the fresh P2.1B profile is permitted')
    if p['version'] != VERSION or p['executable_sha256'] != EXE_SHA256:
        raise ValueError('Unexpected installed build pin')
    if p['argv'] != ['-userpath', str(root), '-nosteam', '-notelemetry', '-nosubmitcrashreport', '-nocmdlistener']:
        raise ValueError('Launch arguments differ from proven native context')
    if Path(p['cwd']) != Path(p['executable']).parent or Path(p['cwd']).name != 'Bin64':
        raise ValueError('Expected executable Bin64 working directory')
    session = Path(p['sessions'][phase])
    expected = Path(plan_path).resolve().parent / ('session_' + phase.lower() + '01')
    if session.resolve() != expected:
        raise ValueError('Unexpected session path')
    for path in (root, current, session): assert_plain(path)
    if session.exists():
        raise ValueError('Session exists; no retry/reuse')
    if phase == 'Bootstrap' and root.exists():
        raise ValueError('Fresh isolated root already exists')


def validate_package(record, build=None):
    if record.get('variant', 'order_ab') != 'order_ab':
        raise ValueError('Only the first order_ab characterization is permitted')
    if sha(record['path']) != record['sha256']:
        raise ValueError('Generated material fixture changed')
    with zipfile.ZipFile(record['path']) as z:
        names = z.namelist()
        if len(names) != len(set(names)) or any(not n.startswith('levels/japan_p21b_material/') for n in names):
            raise ValueError('Unexpected/duplicate level entries')
        if any(n.lower().endswith(('.dae', '.dds', '.ter', '.cdae')) for n in names):
            raise ValueError('Source/binary asset unexpectedly embedded')
        actual = {n: hashlib.sha256(z.read(n)).hexdigest() for n in names}
    if actual != record['entries']:
        raise ValueError('Fixture entries differ from reviewed package')
    if build is not None:
        source = Path(build) / 'order_ab'
        expected = {f.relative_to(source).as_posix(): sha(f) for f in (source / 'levels').rglob('*') if f.is_file()}
        if not expected or expected != actual:
            raise ValueError('Fixture is not exactly the reviewed order_ab build')


def preflight(plan_path, phase):
    p = load(plan_path); validate_shape(p, plan_path, phase)
    if sha(p['executable']) != EXE_SHA256: raise ValueError('Executable changed')
    check_retention(p['toolchain']); check_retention(p['retention'])
    check_engine_records(p['engine_code']); archive_check(p)
    from p21b_material import verify
    verify(p['build'])
    validate_package(p['package'], p['build'])
    if phase == 'Characterize':
        prior_bootstrap(p)
        mods = Path(p['effective_userpath']) / 'mods'
        assert_plain(mods)
        if {f.name for f in mods.iterdir()} != {'db.json'} or load(mods / 'db.json')['mods']:
            raise ValueError('Bootstrap profile mods are not empty')
        if (Path(p['effective_userpath']) / 'levels').exists():
            raise ValueError('Unexpected loose level override')
    return {'phase': phase, 'status': 'Read-only preflight passed; no staging/launch', 'approval': p['authorization'][phase]}


def prepare(discovery, build, package, output):
    d = load(discovery); install = validate_discovery(d)
    root = target_profile(); assert_plain(root)
    if root.exists(): raise ValueError('Fresh profile already exists')
    out = Path(output).resolve()
    if out.exists(): raise ValueError('Preparation output exists; preserve history')
    repo = Path(__file__).resolve().parents[1]
    old = load(repo / 'reports/p21/runtime0405/plan.local.json')
    pair = load(repo / 'reports/p21/0405_pair_review/verification.local.json')
    if pair['exit_code'] != 0 or not all(pair['checks'].values()) or pair['human_observation'] != 'Both worked; game closed':
        raise ValueError('Accepted Pair evidence is incomplete')
    check_retention(old['retention']); check_retention(old['toolchain'])
    check_engine_records(old['engine_code']); archive_check(old)
    # Private generated metadata only, no source extraction or packaging here.
    package = Path(package).resolve(); build = Path(build).resolve()
    if not package.is_relative_to(build): raise ValueError('Fixture must be in the reviewed build tree')
    from p21b_material import verify
    verify(build)
    with zipfile.ZipFile(package) as z:
        entries = {n: hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}
    retain = [Path(r['path']) for r in old['retention']]
    retain += [f for f in (repo / 'reports/p21').rglob('*') if f.is_file() and '__pycache__' not in f.parts]
    retain += [repo / 'P2_1_PAIR_RESULT.md']
    current = Path(old['effective_userpath'])
    retain += [current / 'beamng.log', current / 'mods/db.json']
    retain += list((current / 'mods').glob('*.zip'))
    retain += [f for folder in ('settings', 'screenshots') for f in (current / folder).rglob('*') if f.is_file()]
    tools = [repo / 'tools' / f for f in ('p21b_runtime.py', 'p21b_native_material.ps1', 'p21b_material.py',
              'p1_geometry.py', 'p1_endpoints.py', 'p21_probe.py', 'p21_runtime.py', 'p21_0405_runtime.py',
              'p2_runtime.py', 'p2_discover_runtime.ps1')]
    tools.append(repo / 'configs/p21b_material.json')
    if any(not path.is_file() for path in tools): raise ValueError('Required toolchain file missing')
    out.mkdir(parents=True)
    dump(out / 'protected.local.json', protected_snapshot(d))
    p = {'schema': 'p21b-native-preparation-1', 'status': 'Prepared; no approval, staging or launch',
         'version': VERSION, 'profile': str(root), 'effective_userpath': str(root / 'current'),
         'executable': install['executable'], 'executable_sha256': EXE_SHA256,
         'cwd': str(Path(install['executable']).parent),
         'argv': ['-userpath', str(root), '-nosteam', '-notelemetry', '-nosubmitcrashreport', '-nocmdlistener'],
         'python_executable': sys.executable, 'build': str(build),
         'package': {'variant': 'order_ab', 'path': str(package), 'sha256': sha(package), 'entries': entries},
         'toolchain': fingerprints(tools), 'retention': fingerprints(retain), 'engine_code': old['engine_code'],
         'sources': old['sources'], 'archive_baseline': old['archive_baseline'], 'source_packages': old['source_packages'],
         'preparation_protected_snapshot': str(out / 'protected.local.json'), 'allowed_identical_byte_ini': d['global_ini'],
         'sessions': {phase: str(out / ('session_' + phase.lower() + '01')) for phase in PHASES},
         'authorization': {phase: False for phase in PHASES}, 'launch_budget': {phase: 1 for phase in PHASES},
         'reviews': {'Bootstrap': {'verified': False, 'log_sha256': None, 'protected_snapshot': None}},
         'rights': 'Unknown; private local technical use only; no source binary redistribution'}
    dump(out / 'plan.local.json', p)
    preflight(out / 'plan.local.json', 'Bootstrap')
    return {'status': p['status'], 'plan': str(out / 'plan.local.json'), 'retained_files': len(p['retention'])}


def collect(plan_path, phase):
    p = load(plan_path); session = Path(p['sessions'][phase]); current = Path(p['effective_userpath'])
    result = {'phase': phase, 'errors': [], 'runtime_acceptance': 'Unknown; coordinator review and human observations required'}
    for name, fn in [('source_archives', lambda: archive_check(p)), ('retention', lambda: check_retention(p['retention'])),
                     ('toolchain', lambda: check_retention(p['toolchain'])), ('engine', lambda: check_engine_records(p['engine_code']))]:
        try: result[name] = fn() if name == 'source_archives' else (fn() is None)
        except Exception as e: result['errors'].append(name + ': ' + str(e))
    expected = {}
    if phase == 'Characterize':
        expected = {Path(v['path']).name: v['sha256'] for v in p['source_packages'].values()}
        expected['japan_p21b_material.zip'] = p['package']['sha256']
    result['staged_packages'] = fingerprints(list((current / 'mods').glob('*.zip')))
    if {Path(r['path']).name: r['sha256'] for r in result['staged_packages']} != expected:
        result['errors'].append('Staged package set/hash differs')
    screenshots = []
    for path in sorted((current / 'screenshots').rglob('*.png')):
        try:
            digest = sha(path); dest = session / 'screenshots' / (digest + '.png')
            dest.parent.mkdir(exist_ok=True, parents=True)
            if not dest.exists():
                with dest.open('xb') as f: f.write(path.read_bytes())
            screenshots.append({'source': str(path), 'copy': str(dest), 'sha256': digest, 'copy_sha256': sha(dest)})
        except Exception as e: result['errors'].append(str(e))
    dump(session / 'screenshots.local.json', screenshots)
    dump(session / 'integrity_closure.local.json', result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__); sub = parser.add_subparsers(dest='command', required=True)
    q = sub.add_parser('prepare')
    for arg in ('discovery', 'build', 'package', 'output'): q.add_argument('--' + arg, type=Path, required=True)
    for name in ('preflight', 'collect'):
        q = sub.add_parser(name); q.add_argument('plan', type=Path); q.add_argument('phase', choices=PHASES)
    a = parser.parse_args()
    r = prepare(a.discovery, a.build, a.package, a.output) if a.command == 'prepare' else (preflight if a.command == 'preflight' else collect)(a.plan, a.phase)
    print(json.dumps(r, indent=2))
    if r.get('errors'): raise SystemExit(1)


if __name__ == '__main__': main()
