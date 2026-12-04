"""Guarded preparation/evidence for canonical roads; never launch/stage.

Only the separate human-operated native wrapper may mutate its new profile after
explicit authorization. Static preservation never proves physical equivalence.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import zipfile

from p21_probe import dump, sha
from p21_runtime import load, fingerprints, assert_plain, check_retention
from p21b_runtime import prior_bootstrap as checked_bootstrap_log, assert_protected
from p21_0405_runtime import VERSION, EXE_SHA256, validate_discovery, check_engine_records
from p2_runtime import protected_snapshot

PHASES = ('Bootstrap', 'Control', 'Pair')
PINS = {'Control': '6e90b4d5e17022ae3f1e68bf792369bccc3de6e426259bd56c7ffcafba2bb980',
        'Pair': '0072f835053fdb9c92b3eeaf57750b140c352ca81c56e6c5f227b72f735ba12a'}
REPO = Path(__file__).resolve().parents[1]
BUILD = REPO / 'build/p23_roads/release01'
PREPARATION = REPO / 'reports/p23_preparation'
EVIDENCE = REPO / 'reports/p23_runtime01'
EXECUTABLE = Path(r'D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe')
LEVEL = 'japan_p23_roads'


def target_profile():
    return Path.home() / 'BeamNG_P23' / 'roads01'


def validate_shape(p, plan_path, phase):
    if phase not in PHASES:
        raise ValueError('Only Bootstrap/Control/Pair gates exist; no full-stage retry')
    root = target_profile()
    if p['schema'] != 'p23-native-1':
        raise ValueError('Unexpected runtime plan schema')
    if Path(plan_path).resolve() != EVIDENCE.resolve() / 'plan.local.json':
        raise ValueError('Only the fresh P2.3 runtime evidence root is permitted')
    if Path(p['build']).resolve() != BUILD.resolve():
        raise ValueError('Only the prepared release01 canonical road control/pair build is permitted')
    if p['profile'] != str(root) or p['effective_userpath'] != str(root / 'current'):
        raise ValueError('Only the fresh P2.3 canonical road profile is permitted')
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
    if set(p['sessions']) != set(PHASES) or set(p['packages']) != {'Control', 'Pair'}:
        raise ValueError('Unexpected sessions or road variants')
    if set(p['authorization']) != set(PHASES) or set(p['launch_budget']) != set(PHASES):
        raise ValueError('Unexpected authorization gates')
    if any(type(v) is not bool for v in p['authorization'].values()):
        raise ValueError('Authorization must be explicit booleans')
    if any(type(v) is not int or v not in (0, 1) for v in p['launch_budget'].values()):
        raise ValueError('Invalid one-start budget')
    if p.get('source_packages') or p.get('original_source_zip_runtime_dependencies') != 0:
        raise ValueError('Original source ZIP runtime dependencies are forbidden')


def validate_package(record, build=BUILD, phase='Control'):
    if phase not in PINS:
        raise ValueError('Only Control and Pair packages exist')
    build = Path(build) / phase.lower()
    package = build / 'japan_p23_roads.zip'
    if record.get('variant') != phase.lower() or Path(record['path']).resolve() != package.resolve():
        raise ValueError('Only the reviewed self-contained road variant is permitted')
    if record.get('sha256') != PINS[phase] or sha(package) != PINS[phase]:
        raise ValueError('Pinned road ZIP changed')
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


def validate_stock_vehicle(record):
    required = {'model', 'configuration', 'archive', 'member', 'sha256', 'archive_sha256'}
    if set(record) != required or not all(isinstance(v, str) and v for v in record.values()):
        raise ValueError('Exact installed stock vehicle configuration pin required')
    if record['model'] != 'vivace' or record['configuration'] != 'vehicles/vivace/ardente_S_410Q_DCT.pc':
        raise ValueError('Use the stock Vivace configuration from accepted P2.1 baseline')
    archive = Path(record['archive'])
    installed = EXECUTABLE.parent.parent / 'content/vehicles'
    if archive.parent.resolve() != installed.resolve() or not record['member'].startswith('vehicles/' + record['model'] + '/'):
        raise ValueError('Stock vehicle must originate from installed vehicle archive')
    if record['member'] != record['configuration']:
        raise ValueError('Stock vehicle configuration/member mismatch')
    if sha(archive) != record['archive_sha256']:
        raise ValueError('Installed stock vehicle archive changed')
    with zipfile.ZipFile(archive) as z:
        if hashlib.sha256(z.read(record['member'])).hexdigest() != record['sha256']:
            raise ValueError('Installed stock vehicle configuration changed')


def prior_control(plan):
    gate = plan['reviews']['Control']
    if not gate.get('verified') or not gate.get('log_sha256') or not gate.get('protected_snapshot'):
        raise ValueError('Control coordinator evidence review required')
    acceptance = gate.get('human_acceptance', {})
    if set(acceptance) != {'support', 'rolling', 'steering', 'braking'} or not all(v is True for v in acceptance.values()):
        raise ValueError('Control human support/rolling/steering/braking acceptance required')
    vehicle = gate.get('vehicle_evidence', {})
    expected = plan['stock_vehicle']
    if any(vehicle.get(k) != expected[k] for k in ('model', 'configuration')) or vehicle.get('source') != 'installed-stock':
        raise ValueError('Reviewed actual stock vehicle evidence required')
    evidence = Path(vehicle.get('evidence_path', ''))
    session = Path(plan['sessions']['Control'])
    if not evidence.is_file() or not evidence.resolve().is_relative_to(session.resolve()) or sha(evidence) != vehicle.get('evidence_sha256'):
        raise ValueError('Actual vehicle evidence absent, changed or outside session')
    closure = load(session / 'closure.local.json')
    if closure['ExitCode'] != 0 or closure['Failure'] or closure['CollectionErrors']:
        raise ValueError('Control did not close cleanly')
    if load(session / 'integrity_closure.local.json')['errors']:
        raise ValueError('Control integrity collection failed')
    current = Path(plan['effective_userpath'])
    frozen = session / 'runtime/beamng.log'
    if sha(frozen) != gate['log_sha256'] or sha(current / 'beamng.log') != gate['log_sha256']:
        raise ValueError('Reviewed Control log changed')
    from p21_runtime import read_runtime_log
    log = read_runtime_log(frozen)
    if expected['configuration'] not in log:
        raise ValueError('Reviewed Control log lacks the actual stock vehicle configuration')
    expected_path = 'Virtual Filesystem: user path: ' + str(current) + '\\ (Command line'
    if expected_path not in log or 'build 302427' not in log or 'd3d12 render initialized' not in log:
        raise ValueError('Control isolation/version/renderer not established')
    if 'Level loaded: /levels/' + LEVEL not in log:
        raise ValueError('Canonical Control level load not established')
    if not all(v in log for v in ('Steam not in use', 'SaveData cloud sync status: inactive', 'Command listener disabled')):
        raise ValueError('Control suppression context not established')
    protected = Path(gate['protected_snapshot'])
    if protected.resolve() != (session / 'protected_after.local.json').resolve():
        raise ValueError('Control protected snapshot outside completed session')
    assert_protected(load(session / 'protected_before.local.json'), load(protected), plan['allowed_identical_byte_ini'])
    return gate


def prior_bootstrap(plan):
    gate = checked_bootstrap_log(plan)
    session = Path(plan['sessions']['Bootstrap'])
    if load(session / 'integrity_closure.local.json')['errors']:
        raise ValueError('Bootstrap integrity collection failed')
    protected = Path(gate.get('protected_snapshot') or '')
    if protected.resolve() != (session / 'protected_after.local.json').resolve():
        raise ValueError('Bootstrap protected snapshot outside completed session')
    assert_protected(load(session / 'protected_before.local.json'), load(protected), plan['allowed_identical_byte_ini'])
    return gate


def assert_mods(plan, phase):
    current = Path(plan['effective_userpath']); mods = current / 'mods'
    assert_plain(mods)
    expected = {} if phase == 'Bootstrap' else {'japan_p23_roads.zip': PINS[phase]}
    if {r.name for r in mods.iterdir()} != {'db.json', *expected}:
        raise ValueError('Unexpected active mods; exactly the reviewed variant is required')
    actual = {f.name: sha(f) for f in mods.glob('*.zip')}
    if actual != expected:
        raise ValueError('Active road variant hash differs')
    database = load(mods / 'db.json')['mods']
    if phase == 'Bootstrap' and database:
        raise ValueError('Bootstrap mods must be empty')
    if phase != 'Bootstrap' and (set(database) != {LEVEL} or database[LEVEL]['active'] is not True):
        raise ValueError('Exactly the canonical road fixture must be active')
    if (current / 'levels').exists():
        raise ValueError('Unexpected loose level override')
    return database


def archived_control(plan):
    return Path(plan['sessions']['Pair']) / 'archived_control/japan_p23_roads.zip'


def assert_pair_swap_ready(plan):
    """Read-only prerequisite for the wrapper's preserve-then-copy variant swap."""
    assert_mods(plan, 'Control')
    destination = archived_control(plan)
    assert_plain(destination)
    if destination.exists() or destination.parent.exists():
        raise ValueError('Control archive destination exists; no overwrite/retry')


def capture_baseline(plan_path, phase):
    if phase not in ('Control', 'Pair'):
        raise ValueError('Only road sessions require a capture delta baseline')
    p = load(plan_path); session = Path(p['sessions'][phase])
    if not session.is_dir():
        raise ValueError('Consumed session marker required before capture baseline')
    out = session / 'screenshots_before.local.json'
    if out.exists():
        raise ValueError('Screenshot baseline already exists; no overwrite')
    rows = fingerprints((Path(p['effective_userpath']) / 'screenshots').rglob('*.png'))
    with out.open('x', encoding='utf-8') as f:
        json.dump(rows, f, indent=2)
    return {'screenshots_before': len(rows)}

def source_check(rows):
    if len(rows) != 13 or len({r['path'] for r in rows}) != 13:
        raise ValueError('Expected all thirteen original archive pins')
    check_retention(rows)
    for row in rows:
        info = Path(row['path']).stat()
        if info.st_size != row['size_bytes'] or info.st_mtime_ns != row['mtime_ns']:
            raise ValueError('Source archive metadata changed: ' + row['path'])
    return len(rows)


def toolchain_paths(build=BUILD):
    """Pin the current source, not the archived failed converter implementation."""
    paths = [p for folder in ('tools', 'tests', 'configs') for p in (REPO / folder).rglob('*')
             if p.is_file() and '__pycache__' not in p.parts and p.suffix in ('.py', '.ps1', '.json')]
    return paths + [p for p in Path(build).rglob('*') if p.is_file()] + [PREPARATION / name for name in ('retention_before.local.json', 'engine_before.local.json', 'sources_before.local.json', 'protected_before.local.json', 'stock_vehicle.local.json')]


def check_toolchain(rows, build=BUILD):
    expected = {str(p.resolve()) for p in toolchain_paths(build)}
    if len(rows) != len(expected) or {r['path'] for r in rows} != expected:
        raise ValueError('Current tool/config/test/build pin set changed or was truncated')
    check_retention(rows)


def check_history_engine(retention, engine):
    """Exact frozen provenance row sets, not a stale phase-specific count."""
    def rowset(rows):
        encoded = [json.dumps(row, sort_keys=True, separators=(',', ':')) for row in rows]
        if len(encoded) != len(set(encoded)):
            raise ValueError('Duplicate frozen provenance rows')
        identities = [row.get('path') or (row.get('archive'), row.get('member')) for row in rows]
        if len(identities) != len(set(identities)):
            raise ValueError('Duplicate frozen provenance identities')
        return set(encoded)
    expected_retention = load(PREPARATION / 'retention_before.local.json')
    expected_engine = load(PREPARATION / 'engine_before.local.json')
    if not expected_retention or not expected_engine:
        raise ValueError('Empty frozen provenance baseline')
    if rowset(retention) != rowset(expected_retention) or rowset(engine) != rowset(expected_engine):
        raise ValueError('Frozen retained-history/installed provenance set changed or truncated')
    check_retention(retention)
    check_engine_records(engine)


def preflight(plan_path, phase):
    p = load(plan_path)
    validate_shape(p, plan_path, phase)
    if sha(p['executable']) != EXE_SHA256:
        raise ValueError('Executable changed')
    if Path(p['build']).resolve() != BUILD.resolve():
        raise ValueError('Reviewed prototype build root changed')
    check_history_engine(p['retention'], p['engine_code'])
    check_toolchain(p['toolchain'], p['build']); source_check(p['source_archives'])
    validate_stock_vehicle(p['stock_vehicle'])
    from p23_roads import verify
    result = verify(p['build'])
    for candidate in ('Control', 'Pair'):
        validate_package(p['packages'][candidate], p['build'], candidate)
        if result[candidate.lower()]['package_sha256'] != PINS[candidate]:
            raise ValueError('Static road verification differs from fixed package pin')
    if phase == 'Control':
        prior_bootstrap(p)
        assert_mods(p, 'Bootstrap')
    if phase == 'Pair':
        prior_control(p)
        assert_pair_swap_ready(p)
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
    if out != EVIDENCE.resolve() or retain_root.resolve() != PREPARATION.resolve():
        raise ValueError('Only the new P2.3 evidence and preparation roots are permitted')
    if out.exists():
        raise ValueError('Preparation exists; preserve history')
    if build != BUILD.resolve():
        raise ValueError('Only the reviewed release01 build is permitted')
    retention = load(retain_root / 'retention_before.local.json')
    engine = load(retain_root / 'engine_before.local.json')
    sources = load(retain_root / 'sources_before.local.json')
    check_history_engine(retention, engine); source_check(sources)
    snapshot = protected_snapshot(d)
    if len(snapshot['files']) != 35:
        raise ValueError('Expected all 35 protected-profile/install configuration files')
    assert_protected(load(retain_root / 'protected_before.local.json'), snapshot, d['global_ini'])
    from p23_roads import verify
    verify(build)
    packages = {}
    for phase in ('Control', 'Pair'):
        package = build / phase.lower() / 'japan_p23_roads.zip'
        with zipfile.ZipFile(package) as z:
            entries = {n: hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}
        pkg = {'variant': phase.lower(), 'path': str(package), 'sha256': sha(package), 'entries': entries}
        validate_package(pkg, build, phase); packages[phase] = pkg
    stock_vehicle = load(retain_root / 'stock_vehicle.local.json')
    validate_stock_vehicle(stock_vehicle)
    toolpaths = toolchain_paths(build)
    if not (REPO / 'tools/p23_native.ps1').is_file():
        raise ValueError('Native wrapper missing')
    out.mkdir(parents=True)
    dump(out / 'protected.local.json', snapshot)
    p = {'schema': 'p23-native-1', 'status': 'Prepared; all authorization false; no staging/launch',
         'version': VERSION, 'profile': str(root), 'effective_userpath': str(root / 'current'),
         'executable': str(EXECUTABLE), 'executable_sha256': EXE_SHA256, 'cwd': str(EXECUTABLE.parent),
         'argv': ['-userpath', str(root), '-nosteam', '-notelemetry', '-nosubmitcrashreport', '-nocmdlistener'],
         'python_executable': sys.executable, 'build': str(build), 'packages': packages, 'stock_vehicle': stock_vehicle,
         'retention': retention, 'toolchain': fingerprints(toolpaths), 'engine_code': engine,
         'source_archives': sources, 'source_packages': {}, 'original_source_zip_runtime_dependencies': 0,
         'preparation_protected_snapshot': str(out / 'protected.local.json'),
         'allowed_identical_byte_ini': d['global_ini'],
         'sessions': {phase: str(out / ('session_' + phase.lower() + '01')) for phase in PHASES},
         'authorization': {phase: False for phase in PHASES}, 'launch_budget': {phase: 1 for phase in PHASES},
         'reviews': {'Bootstrap': {'verified': False, 'log_sha256': None, 'protected_snapshot': None},
                     'Control': {'verified': False, 'log_sha256': None, 'protected_snapshot': None,
                                 'human_acceptance': {}, 'vehicle_evidence': {}}},
         'collision_and_ground_behavior': 'Unknown; static preservation is not native physical equivalence',
         'effective_binding_verdict': 'Unknown; registered definitions and mesh slots are not effective-rendering proof',
         'human_scope': 'Control: stationary support, gentle rolling/steering/braking with recorded stock configuration; Ctrl+P. Pair: same checks on both disconnected patches; F8/F7 diagnostic placement on Akagi only if approved. No F11/Material Editor, original ZIPs, full stages, connectors or source changes',
         'rights': 'Unknown; private local experimentation only'}
    dump(out / 'plan.local.json', p)
    preflight(out / 'plan.local.json', 'Bootstrap')
    return {'status': p['status'], 'plan': str(out / 'plan.local.json'),
            'package_sha256': {k: v['sha256'] for k, v in packages.items()}, 'retained_files': len(retention),
            'toolchain': len(p['toolchain']), 'engine_fingerprints': len(engine)}


def collect(plan_path, phase):
    p = load(plan_path)
    if phase not in PHASES:
        raise ValueError('Unknown phase')
    session = Path(p['sessions'][phase]); current = Path(p['effective_userpath'])
    result = {'phase': phase, 'errors': [],
              'runtime_acceptance': 'Unknown; human and effective binding evidence required; no automatic pass'}
    for label, fn in [('source_archives', lambda: source_check(p['source_archives'])),
                      ('retention_and_engine', lambda: check_history_engine(p['retention'], p['engine_code'])),
                      ('toolchain', lambda: check_toolchain(p['toolchain'], p['build']))]:
        try:
            value = fn(); result[label] = value if value is not None else True
        except Exception as error:
            result['errors'].append(label + ': ' + str(error))
    result['staged_packages'] = fingerprints(list((current / 'mods').glob('*.zip')))
    try:
        result['active_mod_database'] = assert_mods(p, phase)
        if phase == 'Pair' and (not archived_control(p).is_file() or sha(archived_control(p)) != PINS['Control']):
            raise ValueError('Completed Control ZIP archive missing or changed')
    except Exception as error:
        result['errors'].append('active_mods: ' + str(error))
    before = {}
    if phase != 'Bootstrap':
        try:
            baseline = load(session / 'screenshots_before.local.json')
            before = {r['path']: r['sha256'] for r in baseline}
            if len(before) != len(baseline):
                raise ValueError('Duplicate screenshot baseline paths')
        except Exception as error:
            result['errors'].append('screenshot_baseline: ' + str(error))
            dump(session / 'screenshots.local.json', [])
            dump(session / 'integrity_closure.local.json', result)
            return result
    captures = []
    for path in sorted((current / 'screenshots').rglob('*.png')):
        try:
            digest = sha(path)
            if before.get(str(path.resolve())) == digest:
                continue
            dest = session / 'screenshots' / (digest + '.png')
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
    for name in ('preflight', 'collect', 'capture-baseline'):
        q = sub.add_parser(name); q.add_argument('plan', type=Path); q.add_argument('phase', choices=PHASES)
    args = parser.parse_args()
    if args.command == 'prepare':
        result = prepare(args.discovery, args.output, args.build, args.retention_root)
    else:
        result = {'preflight': preflight, 'collect': collect, 'capture-baseline': capture_baseline}[args.command](args.plan, args.phase)
    print(json.dumps(result, indent=2))
    if result.get('errors'):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
