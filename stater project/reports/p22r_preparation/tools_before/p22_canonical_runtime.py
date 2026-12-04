"""Guarded preparation/evidence for the self-contained fixture; never launch/stage.

Only the separate human-operated native wrapper may mutate its new profile after
explicit authorization. Static identity/field checks never prove effective shading.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import zipfile

from p21_probe import dump, sha
from p21_runtime import load, fingerprints, assert_plain, check_retention
from p21b_runtime import prior_bootstrap, assert_protected
from p21_0405_runtime import VERSION, EXE_SHA256, validate_discovery, check_engine_records
from p2_runtime import protected_snapshot

PHASES = ('Bootstrap', 'Prototype')
REPO = Path(__file__).resolve().parents[1]
BUILD = REPO / 'build/p22_canonical/prototype02'
PREPARATION = REPO / 'reports/p22_canonical_preparation'
EXECUTABLE = Path(r'D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe')
LEVEL = 'japan_p22_canonical'


def target_profile():
    return Path.home() / 'BeamNG_P22' / 'canonical01'


def validate_shape(p, plan_path, phase):
    if phase not in PHASES:
        raise ValueError('Only Bootstrap/Prototype gates exist; no old experiment or full-stage retry')
    root = target_profile()
    if p['schema'] != 'p22-canonical-native-1':
        raise ValueError('Unexpected runtime plan schema')
    if p['profile'] != str(root) or p['effective_userpath'] != str(root / 'current'):
        raise ValueError('Only the fresh P2.2 canonical profile is permitted')
    if p['version'] != VERSION or p['executable_sha256'] != EXE_SHA256:
        raise ValueError('Unexpected version/build pin')
    if Path(p['executable']) != EXECUTABLE or Path(p['cwd']) != EXECUTABLE.parent:
        raise ValueError('Executable/Bin64 working directory differs from proven context')
    if p['argv'] != ['-userpath', str(root), '-nosteam', '-notelemetry', '-nosubmitcrashreport', '-nocmdlistener']:
        raise ValueError('Arguments differ from proven context')
    session = Path(p['sessions'][phase])
    if session.resolve() != Path(plan_path).resolve().parent / ('session_' + phase.lower() + '01'):
        raise ValueError('Session outside reviewed evidence root')
    for path in (root, root / 'current', session, Path(p['build'])):
        assert_plain(path)
    if session.exists():
        raise ValueError('Session exists; no retry or reuse')
    if phase == 'Bootstrap' and root.exists():
        raise ValueError('Fresh profile already exists')
    if set(p['authorization']) != set(PHASES) or set(p['launch_budget']) != set(PHASES):
        raise ValueError('Unexpected authorization gates')
    if any(type(v) is not bool for v in p['authorization'].values()):
        raise ValueError('Authorization must be explicit booleans')
    if any(type(v) is not int or v not in (0, 1) for v in p['launch_budget'].values()):
        raise ValueError('Invalid one-start budget')
    if p.get('source_packages') or p.get('original_source_zip_runtime_dependencies') != 0:
        raise ValueError('Original source ZIP runtime dependencies are forbidden')


def validate_package(record, build=BUILD):
    build = Path(build)
    package = build / 'japan_p22_canonical.zip'
    if record.get('variant') != 'canonical' or Path(record['path']).resolve() != package.resolve():
        raise ValueError('Only the reviewed self-contained canonical package is permitted')
    if sha(package) != record['sha256']:
        raise ValueError('Generated canonical ZIP changed')
    expected = {f.relative_to(build).as_posix(): sha(f)
                for f in (build / 'levels').rglob('*') if f.is_file()}
    with zipfile.ZipFile(package) as z:
        names = z.namelist()
        if len(names) != len(set(names)) or len(names) != len({n.casefold() for n in names}):
            raise ValueError('Duplicate ZIP entries')
        if any(not n.startswith('levels/' + LEVEL + '/') or '\\' in n or
               '..' in n.split('/') or n.startswith('/') for n in names):
            raise ValueError('Unexpected or unsafe packaged level path')
        actual = {n: hashlib.sha256(z.read(n)).hexdigest() for n in names}
    if not expected or actual != expected or record['entries'] != actual:
        raise ValueError('Package differs from verified generated level subtree')


def source_check(rows):
    if len(rows) != 13 or len({r['path'] for r in rows}) != 13:
        raise ValueError('Expected all thirteen original archive pins')
    check_retention(rows)
    for row in rows:
        info = Path(row['path']).stat()
        if info.st_size != row['size_bytes'] or info.st_mtime_ns != row['mtime_ns']:
            raise ValueError('Source archive metadata changed: ' + row['path'])
    return len(rows)


def preflight(plan_path, phase):
    p = load(plan_path)
    validate_shape(p, plan_path, phase)
    if sha(p['executable']) != EXE_SHA256:
        raise ValueError('Executable changed')
    if Path(p['build']).resolve() != BUILD.resolve():
        raise ValueError('Reviewed prototype build root changed')
    check_retention(p['retention']); check_retention(p['toolchain'])
    check_engine_records(p['engine_code']); source_check(p['source_archives'])
    from p22_import import verify
    result = verify(p['build'])
    if result['original_source_zip_runtime_dependencies'] != 0 or result['required_unresolved_references'] != 0:
        raise ValueError('Prototype must have complete self-contained dependency closure')
    validate_package(p['package'], p['build'])
    if phase == 'Prototype':
        prior_bootstrap(p)
        current = Path(p['effective_userpath']); mods = current / 'mods'
        assert_plain(mods)
        if {r.name for r in mods.iterdir()} != {'db.json'} or load(mods / 'db.json')['mods']:
            raise ValueError('Bootstrap mods must remain empty before prototype staging')
        if (current / 'levels').exists():
            raise ValueError('Unexpected loose level override')
    return {'phase': phase, 'status': 'Read-only preflight passed; no staging/launch',
            'approval': p['authorization'][phase], 'runtime_acceptance': 'Unknown'}


def prepare(discovery, output, build=BUILD, retention_root=PREPARATION):
    d = load(discovery); install = validate_discovery(d)
    if Path(install['executable']) != EXECUTABLE:
        raise ValueError('Installed executable path differs from reviewed native context')
    root = target_profile(); assert_plain(root)
    if root.exists():
        raise ValueError('Fresh isolated root already exists')
    out = Path(output).resolve(); build = Path(build).resolve(); retain_root = Path(retention_root)
    if out.exists():
        raise ValueError('Preparation exists; preserve history')
    if build != BUILD.resolve():
        raise ValueError('Only the reviewed prototype02 build is permitted')
    retention = load(retain_root / 'retention_before.local.json')
    engine = load(retain_root / 'engine_before.local.json')
    sources = load(retain_root / 'sources_before.local.json')
    check_retention(retention); check_engine_records(engine); source_check(sources)
    snapshot = protected_snapshot(d)
    assert_protected(load(retain_root / 'protected_before.local.json'), snapshot, d['global_ini'])
    from p22_import import verify
    verify(build)
    package = build / 'japan_p22_canonical.zip'
    with zipfile.ZipFile(package) as z:
        entries = {n: hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}
    pkg = {'variant': 'canonical', 'path': str(package), 'sha256': sha(package), 'entries': entries}
    validate_package(pkg, build)
    toolpaths = [p for folder in ('tools', 'tests', 'configs') for p in (REPO / folder).iterdir()
                 if p.is_file() and p.suffix in ('.py', '.ps1', '.json')]
    toolpaths += [f for f in build.rglob('*') if f.is_file()]
    if not (REPO / 'tools/p22_canonical_native.ps1').is_file():
        raise ValueError('Native wrapper missing')
    out.mkdir(parents=True)
    dump(out / 'protected.local.json', snapshot)
    p = {'schema': 'p22-canonical-native-1', 'status': 'Prepared; all authorization false; no staging/launch',
         'version': VERSION, 'profile': str(root), 'effective_userpath': str(root / 'current'),
         'executable': str(EXECUTABLE), 'executable_sha256': EXE_SHA256, 'cwd': str(EXECUTABLE.parent),
         'argv': ['-userpath', str(root), '-nosteam', '-notelemetry', '-nosubmitcrashreport', '-nocmdlistener'],
         'python_executable': sys.executable, 'build': str(build), 'package': pkg,
         'retention': retention, 'toolchain': fingerprints(toolpaths), 'engine_code': engine,
         'source_archives': sources, 'source_packages': {}, 'original_source_zip_runtime_dependencies': 0,
         'preparation_protected_snapshot': str(out / 'protected.local.json'),
         'allowed_identical_byte_ini': d['global_ini'],
         'sessions': {phase: str(out / ('session_' + phase.lower() + '01')) for phase in PHASES},
         'authorization': {phase: False for phase in PHASES}, 'launch_budget': {phase: 1 for phase in PHASES},
         'reviews': {'Bootstrap': {'verified': False, 'log_sha256': None, 'protected_snapshot': None}},
         'effective_binding_verdict': 'Unknown; registered definitions and mesh slots are not effective-rendering proof',
         'human_scope': 'F8 and Ctrl+P captures only; no F11, Material Editor, material focus, edits or saves',
         'rights': 'Unknown; private local experimentation only'}
    dump(out / 'plan.local.json', p)
    preflight(out / 'plan.local.json', 'Bootstrap')
    return {'status': p['status'], 'plan': str(out / 'plan.local.json'),
            'package_sha256': pkg['sha256'], 'retained_files': len(retention),
            'toolchain': len(p['toolchain']), 'engine_fingerprints': len(engine)}


def collect(plan_path, phase):
    p = load(plan_path)
    if phase not in PHASES:
        raise ValueError('Unknown phase')
    session = Path(p['sessions'][phase]); current = Path(p['effective_userpath'])
    result = {'phase': phase, 'errors': [],
              'runtime_acceptance': 'Unknown; human and effective binding evidence required; no automatic pass'}
    for label, fn in [('source_archives', lambda: source_check(p['source_archives'])),
                      ('retention', lambda: check_retention(p['retention'])),
                      ('toolchain', lambda: check_retention(p['toolchain'])),
                      ('engine', lambda: check_engine_records(p['engine_code']))]:
        try:
            value = fn(); result[label] = value if value is not None else True
        except Exception as error:
            result['errors'].append(label + ': ' + str(error))
    expected = {} if phase == 'Bootstrap' else {'japan_p22_canonical.zip': p['package']['sha256']}
    result['staged_packages'] = fingerprints(list((current / 'mods').glob('*.zip')))
    if {Path(r['path']).name: r['sha256'] for r in result['staged_packages']} != expected:
        result['errors'].append('Staged package set/hash differs; original ZIPs forbidden')
    try:
        mods = current / 'mods'; assert_plain(mods)
        if {x.name for x in mods.iterdir()} != {'db.json', *expected}:
            raise ValueError('Unexpected mod-directory files or subdirectories')
        database = load(mods / 'db.json')['mods']
        if phase == 'Bootstrap' and database:
            raise ValueError('Bootstrap active mod database must be empty')
        if phase == 'Prototype' and (set(database) != {LEVEL} or database[LEVEL]['active'] is not True):
            raise ValueError('Exactly the canonical fixture must be active')
        result['active_mod_database'] = database
    except Exception as error:
        result['errors'].append('active_mods: ' + str(error))
    captures = []
    for path in sorted((current / 'screenshots').rglob('*.png')):
        try:
            digest = sha(path); dest = session / 'screenshots' / (digest + '.png')
            dest.parent.mkdir(parents=True, exist_ok=True)
            if not dest.exists():
                with dest.open('xb') as stream:
                    stream.write(path.read_bytes())
            copied_hash = sha(dest)
            if copied_hash != digest:
                raise ValueError('Screenshot copy hash mismatch')
            captures.append({'source': str(path), 'copy': str(dest), 'sha256': digest, 'copy_sha256': copied_hash})
        except Exception as error:
            result['errors'].append(str(error))
    dump(session / 'screenshots.local.json', captures)
    dump(session / 'integrity_closure.local.json', result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    q = sub.add_parser('prepare')
    for arg in ('discovery', 'output'):
        q.add_argument('--' + arg, type=Path, required=True)
    q.add_argument('--build', type=Path, default=BUILD)
    q.add_argument('--retention-root', type=Path, default=PREPARATION)
    for name in ('preflight', 'collect'):
        q = sub.add_parser(name); q.add_argument('plan', type=Path); q.add_argument('phase', choices=PHASES)
    args = parser.parse_args()
    if args.command == 'prepare':
        result = prepare(args.discovery, args.output, args.build, args.retention_root)
    else:
        result = (preflight if args.command == 'preflight' else collect)(args.plan, args.phase)
    print(json.dumps(result, indent=2))
    if result.get('errors'):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
