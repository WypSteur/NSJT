"""Bounded Forest serialization witness. Offline only; never stage or launch.

The reference has its exact original nine rotation numbers. Two labelled
diagnostic copies encode competing row/column hypotheses. Neither is accepted
as the production convention until native source-reference readback resolves it.
"""
import argparse
import copy
import hashlib
import io
import json
import math
from pathlib import Path
import re
import uuid
import zipfile

import numpy as np
from p32_placement import validate as validate_placement

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(r'D:\NotSoJapanToge_Geodata')
BASE = 'levels/not_so_japan_toge/'
ACCEPTED = ROOT/'build/p31_lod_fix/release01'
ACCEPTED_SHA = '77fd6c91836803652e8bdb70140bb14896c12e0c1f79af3785c39beeac1d5de3'
DIAGNOSTIC = DATA/'p35i/release01'
SOURCES = {'akina': ('gameproject_akina_day_dry', '77c4c49f70443f873c80d9c72af1a91ca44df4eca89817fd18d6e6d4d27d4b4e'),
           'akagi': ('gameproject_akagi', '8573b3f93ac05dd3aab333a59218518917544c6f3f0ec4fbcf1661bd207ff63f')}
SOURCE_ROOT = Path(r'D:\Initial D The Arcade Map Ports')
REPORTS = {'akina': ROOT/'build/p24r_akina/release03/manifests/forest_terrain.json',
           'akagi': ROOT/'build/p25_combined/release03/manifests/forest_terrain.json'}
SELECT = {'akina': ['sm_akina_day_dry_tree_000_', 'sm_akina_dry_bunaa_001_', 'sm_akina_dry_bush_crowd_00_'],
          'akagi': ['sm_akagi_dry_treea01_00_', 'sm_akagi_dry_busha_00_', 'sm_akagi_dry_bushc_00_']}


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()+b'\n'


def digest(value):
    return hashlib.sha256(value).hexdigest()


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def yaw(degrees):
    angle = math.radians(degrees); c, s = math.cos(angle), math.sin(angle)
    return np.array([[c, -s, 0.], [s, c, 0.], [0., 0., 1.]])


def candidate_record(source, canonical_type, placement, convention):
    """Explicit diagnostic hypothesis, NOT a validated Forest transform API."""
    if convention not in {'column', 'row'}:
        raise ValueError('Unverified convention must be an explicit labelled hypothesis')
    validate_placement(placement)
    matrix = np.asarray(source['rotationMatrix'], float)
    if matrix.shape != (9,) or not np.isfinite(matrix).all():
        raise ValueError('Exactly nine finite source rotation values required')
    pos = np.asarray(source['pos'], float)
    if pos.shape != (3,) or not np.isfinite(pos).all() or placement.get('scale') != 1:
        raise ValueError('Finite source position and rigid scale one required')
    R = yaw(placement['yaw_degrees']); S = matrix.reshape(3, 3)
    source_anchor = np.array([*placement['source_anchor_xy_m'], 0.])
    result = copy.deepcopy(source)
    result['type'] = canonical_type
    result['pos'] = (R @ (pos-source_anchor)+placement['translation_xyz_m']).tolist()
    result['rotationMatrix'] = (S @ R.T if convention == 'column' else R @ S).ravel().tolist()
    return result


def source_witnesses():
    placements = json.loads((DATA/'p33/engineering03/haruna_akagi_3_7500_3301/placements.json').read_text())
    witnesses = []
    for stage, (name, expected) in SOURCES.items():
        archive = SOURCE_ROOT/(name+'.zip')
        if sha(archive) != expected:
            raise ValueError('Original source archive changed')
        report = json.loads(REPORTS[stage].read_text())
        with zipfile.ZipFile(archive) as source:
            for prefix in SELECT[stage]:
                files = [r for r in report['forest_files'] if Path(r['source_member']).name.startswith(prefix)]
                if len(files) != 1:
                    raise ValueError('Ambiguous source forest selection')
                f = files[0]; payload = source.read(f['source_member'])
                for line, raw in enumerate(payload.splitlines(), 1):
                    if not raw.strip():
                        continue
                    row = json.loads(raw); S = np.array(row['rotationMatrix']).reshape(3, 3)
                    if np.max(abs(S-S.T)) > .5 and np.linalg.norm(row['pos']) > 1:
                        break
                else:
                    raise ValueError('No discriminating actual source instance')
                canonical = Path(f['canonical_member']).name.removesuffix('.forest4.json')
                witnesses.append({'id': stage+'_'+str(len(witnesses)+1), 'stage': stage,
                                  'archive_sha256': expected, 'source_member': f['source_member'],
                                  'source_member_sha256': digest(payload), 'source_line': line,
                                  'source_row_sha256': digest(raw), 'source': row,
                                  'canonical_type': canonical, 'canonical_member': f['canonical_member'],
                                  'placement': placements[stage]})
    return witnesses


def closure(registry, ids):
    index = {r['canonical_id']: r for r in registry['resources']}; result = set()
    pending = list(ids)
    while pending:
        key = pending.pop()
        if key in result:
            continue
        if key not in index:
            raise ValueError('Unresolved canonical dependency: '+key)
        result.add(key); pending.extend(index[key].get('dependencies', {}).values())
    return [index[k] for k in sorted(result)]


def object_record(cls, name, **fields):
    return dict({'class': cls, 'name': name, 'persistentId': str(uuid.uuid5(uuid.NAMESPACE_URL, 'nsjt-p35r-forest/'+name))}, **fields)


def package_bytes():
    if sha(ACCEPTED/'not_so_japan_toge.zip') != ACCEPTED_SHA:
        raise ValueError('Accepted baseline changed')
    witnesses = source_witnesses()
    inputs = {str(p): sha(p) for p in [ACCEPTED/'not_so_japan_toge.zip', ACCEPTED/'registry.json',
              DIAGNOSTIC/'not_so_japan_toge.zip', DIAGNOSTIC/'registry.json',
              DATA/'p33/engineering03/haruna_akagi_3_7500_3301/placements.json', *REPORTS.values(),
              ROOT/'tools/p35r_forest.py', ROOT/'tools/p35r_forest_logger.lua']}
    inputs.update({str(SOURCE_ROOT/(name+'.zip')): expected for name, expected in SOURCES.values()})
    registry = json.loads((DIAGNOSTIC/'registry.json').read_text())
    rows = {}; manifest = {'schema': 'nsjt-p35r-forest-witness/1', 'runtime_status': 'Unknown; not authorized',
                           'mission': '/levels/not_so_japan_toge/main.level.json', 'witnesses': [],
                           'total_forest_items': 18, 'source_zip_runtime_dependencies': [], 'inputs': inputs,
                           'source_equivalence': 'Reference numbers preserved; canonical type alias only. Candidate copies are labelled diagnostics.'}
    with zipfile.ZipFile(ACCEPTED/'not_so_japan_toge.zip') as base, zipfile.ZipFile(DIAGNOSTIC/'not_so_japan_toge.zip') as diagnostics:
        definitions = json.loads(base.read(BASE+'art/forest/managedItemData.json'))
        wanted = set(); managed = {}
        for witness in witnesses:
            canonical = witness['canonical_type']; managed[canonical] = definitions[canonical]
            resource = next(r for r in registry['resources'] if r['runtime_name'] == canonical)
            wanted.add(resource['canonical_id'])
            source = witness['source']; reference = copy.deepcopy(source); reference['type'] = canonical
            variants = [('reference', reference)]
            for convention in ['column', 'row']:
                placement = copy.deepcopy(witness['placement'])
                if convention == 'row':
                    # Labelled diagnostic separation only; no original placement is changed.
                    placement['translation_xyz_m'][0] += 100.
                variants.append((convention+'_candidate', candidate_record(source, canonical, placement, convention)))
            rows[witness['canonical_member']] = b''.join(encode(v) for _, v in variants)
            entry = copy.deepcopy(witness); entry['variants'] = []
            for label, record in variants:
                entry['variants'].append({'id': witness['id']+'_'+label, 'role': label, 'record': record})
            manifest['witnesses'].append(entry)
        scenes = []
        for member in base.namelist():
            if member.endswith('/items.level.json'):
                scenes.extend(json.loads(v) for v in base.read(member).splitlines() if v.strip())
        # Preserve already accepted world illumination; no original controllers.
        environment = []
        for original in scenes:
            if original['class'] in {'LevelInfo', 'ScatterSky', 'TimeOfDay'}:
                copied = copy.deepcopy(original); copied['__parent'] = 'MissionGroup'
                environment.append(copied)
                for value in copied.values():
                    if isinstance(value, str):
                        for r in registry['resources']:
                            if value == r['runtime_name'] or value == '/'+BASE+r['output_path']:
                                wanted.add(r['canonical_id'])
        # Separate, labelled support pad is only for the stationary spawned car;
        # there are no source road surfaces in this observation-only fixture.
        all_diag = []
        for member in diagnostics.namelist():
            if member.endswith('/items.level.json'):
                all_diag.extend(json.loads(v) for v in diagnostics.read(member).splitlines() if v.strip())
        pad = copy.deepcopy(next(r for r in all_diag if r.get('name') == 'p35i_positive_control'))
        pad.update(object_record('TSStatic', 'p35r_stationary_witness_pad', __parent='MissionGroup'))
        # Diagnostic-only placement scale: 12x12m footprint accommodates the
        # default vehicle while the human enters the read-only command. This
        # is not an original-stage scale change or a road-support substitute.
        pad['scale'] = [6, 6, 1]
        resource = next(r for r in registry['resources'] if '/'+BASE+r['output_path'] == pad['shapeName'])
        wanted.add(resource['canonical_id'])
        # Reuse an accepted selector-image payload to avoid empty/broken UI
        # references. It illustrates the source region, not this witness layout.
        selector_image = json.loads(base.read(BASE+'info.json'))['previews'][0]
        wanted.add(next(r['canonical_id'] for r in registry['resources'] if r['output_path'] == selector_image))
        resources = closure(registry, wanted)
        for r in resources:
            path = BASE+r['output_path']
            if path in base.namelist(): rows[path] = base.read(path)
            else: rows[path] = diagnostics.read(path)
        rows[BASE+'art/forest/managedItemData.json'] = encode(managed)
        scene = [object_record('Forest', 'theForest', __parent='MissionGroup'), pad,
                 object_record('SimGroup', 'PlayerDropPoints', __parent='MissionGroup'), *environment]
        rows[BASE+'main/items.level.json'] = encode(object_record('SimGroup', 'MissionGroup'))
        rows[BASE+'main/MissionGroup/items.level.json'] = b''.join(encode(r) for r in scene)
        spawn = object_record('SpawnSphere', 'p35r_forest_witness_spawn', __parent='PlayerDropPoints',
                              dataBlock='SpawnSphereMarker', position=[10000, -10000, 100.2], radius=1, autoplaceOnSpawn='0')
        rows[BASE+'main/MissionGroup/PlayerDropPoints/items.level.json'] = encode(spawn)
        info = {'title': 'NSJT P3.5R Forest Rotation Witness — NOT DRIVABLE', 'authors': 'Not so Japan Toge; private source provenance retained',
                'description': 'Read-only forest basis witness. Stay on the isolated pad; no driving test.',
                'defaultSpawnPointName': spawn['name'], 'spawnPoints': [{'objectname': spawn['name'], 'translationId': 'Observation pad', 'preview': selector_image}],
                'previews': [selector_image]}
        rows[BASE+'info.json'] = encode(info)
        # Source-equivalent definitions and payloads, not a material discriminator.
        manifest['resources'] = [{'id': r['canonical_id'], 'resource_type': r['resource_type'], 'member': BASE+r['output_path'],
                                  'sha256': digest(rows[BASE+r['output_path']])} for r in resources]
        # Existing accepted material dialect keeps .png author references with
        # an exact canonical-stem cooked DDS payload. Record this explicitly.
        manifest['cooked_texture_aliases'] = {}
        typed_textures = {BASE+r['output_path'] for r in resources if r['resource_type'] == 'texture'}
        for path, payload in rows.items():
            if not path.endswith(('.json', '.dae')): continue
            for reference in re.findall(r'/levels/not_so_japan_toge/[^\s"<>]+', payload.decode()):
                key = reference.lstrip('/')
                if key not in rows and key.endswith('.png') and key[:-4]+'.dds' in typed_textures:
                    manifest['cooked_texture_aliases'][reference] = '/'+key[:-4]+'.dds'
        manifest['scene_classes'] = [r['class'] for r in scene]+['SpawnSphere']
        contract = copy.deepcopy(manifest)
        rows['lua/ge/extensions/nsjtP35rForest.contract.json'] = encode(contract)
        rows['lua/ge/extensions/nsjtP35rForest.lua'] = (ROOT/'tools/p35r_forest_logger.lua').read_bytes()
        manifest['members'] = {n: digest(p) for n, p in sorted(rows.items())}
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as output:
            for name in sorted(rows):
                entry = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)); entry.compress_type = zipfile.ZIP_DEFLATED
                entry.external_attr = 0o100644 << 16; output.writestr(entry, rows[name], compresslevel=9)
        if any(sha(path) != expected for path, expected in inputs.items()):
            raise ValueError('Input changed during fixture construction')
        payload = stream.getvalue(); manifest['package_sha256'] = digest(payload); manifest['package_bytes'] = len(payload)
        return payload, manifest


def build(destination):
    destination = Path(destination)
    if destination.exists():
        raise ValueError('Fresh output required; preserve earlier builds')
    payload, manifest = package_bytes(); destination.mkdir(parents=True)
    (destination/'nsjt_p35r_forest.zip').write_bytes(payload)
    (destination/'manifest.json').write_bytes(encode(manifest))
    return manifest


def classify(contract, observations):
    """Evaluate native reference and candidate bases, never emitted expectations alone."""
    indexed = {}; failures = []; comparisons = []
    for row in observations:
        if row['id'] in indexed: raise ValueError('Duplicate native observation')
        indexed[row['id']] = row
    expected_ids = {v['id'] for w in contract['witnesses'] for v in w['variants']}
    if set(indexed) != expected_ids:
        failures.append('Native observation identity set differs from the exact witness contract')
    for e in contract['witnesses']:
        observed = {}
        for variant in e['variants']:
            row = indexed.get(variant['id']); expected = variant['record']
            if not row or not row.get('found') or row.get('matches') != 1:
                failures.append(variant['id']+': missing or ambiguous native identity'); continue
            scale = row.get('scale')
            if row.get('canonical_type') != e['canonical_type'] or type(scale) not in (int, float) or not math.isfinite(scale) or abs(scale-expected['scale']) > 2e-5:
                failures.append(variant['id']+': type/scale mismatch'); continue
            if not np.allclose(row['position'], expected['pos'], rtol=0, atol=.002):
                failures.append(variant['id']+': position mismatch'); continue
            columns = np.asarray(row['columns'], float)
            if columns.shape != (3, 3) or not np.isfinite(columns).all():
                failures.append(variant['id']+': invalid native basis'); continue
            observed[variant['role']] = columns.T
        if 'reference' not in observed:
            continue
        S = np.array(e['source']['rotationMatrix']).reshape(3, 3); native = observed['reference']
        matches = []
        for convention, basis in [('row', S), ('column', S.T)]:
            for scale_mode, multiplier in [('unscaled', 1.), ('item_scale_in_basis', e['source']['scale'])]:
                if np.allclose(native, basis*multiplier, rtol=0, atol=2e-5):
                    matches.append((convention, scale_mode))
        conventions = {c for c, _ in matches}
        if len(conventions) != 1:
            failures.append(e['id']+': source basis convention Unknown'); continue
        convention = next(iter(conventions)); intended = yaw(e['placement']['yaw_degrees']) @ native
        correct_role = convention+'_candidate'; wrong_role = ('row' if convention == 'column' else 'column')+'_candidate'
        correct = correct_role in observed and np.allclose(observed[correct_role], intended, rtol=0, atol=2e-5)
        wrong_rejected = wrong_role in observed and not np.allclose(observed[wrong_role], intended, rtol=0, atol=2e-5)
        if not correct or not wrong_rejected: failures.append(e['id']+': candidate composition not discriminated')
        comparisons.append({'id': e['id'], 'convention': convention, 'scale_modes_matching': sorted({m for _, m in matches}),
                            'correct_candidate_passed': bool(correct), 'wrong_candidate_rejected': bool(wrong_rejected),
                            'native_reference_basis': native.tolist()})
    conventions = {r['convention'] for r in comparisons}
    passed = not failures and len(comparisons) == len(contract['witnesses']) and len(conventions) == 1
    return {'status': 'Passed' if passed else 'Unknown', 'convention': next(iter(conventions)) if passed else None,
            'comparisons': comparisons, 'failures': failures, 'driving_acceptance': 'Not tested'}


def collect(contract_path, log_path):
    contract = json.loads(Path(contract_path).read_text()); observations = []; complete = []; stopped = False
    for line in Path(log_path).read_text(errors='replace').splitlines():
        m = re.search(r'P35R_FOREST_OBSERVATION\|\s*(\{.*\})', line)
        if m: observations.append(json.loads(m.group(1)))
        m = re.search(r'P35R_FOREST_CAPTURE_COMPLETE\|\s*(\{.*\})', line)
        if m: complete.append(json.loads(m.group(1)))
        if 'P35R_FOREST_STOP|' in line: stopped = True
    result = classify(contract, observations)
    if stopped or len(complete) != 1 or complete[0].get('captured') != contract['total_forest_items'] or complete[0].get('total_items') != contract['total_forest_items'] or complete[0].get('mission') != contract['mission']:
        result['status'] = 'Unknown'; result['convention'] = None; result['failures'].append('Incomplete/extra capture or Forest item count')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); sub = parser.add_subparsers(dest='command', required=True)
    b = sub.add_parser('build'); b.add_argument('output'); c = sub.add_parser('collect'); c.add_argument('contract'); c.add_argument('log'); c.add_argument('output')
    args = parser.parse_args()
    if args.command == 'build':
        m = build(args.output); print(json.dumps({'sha256': m['package_sha256'], 'bytes': m['package_bytes'], 'witnesses': len(m['witnesses'])}))
    else:
        result = collect(args.contract, args.log)
        destination = Path(args.output)
        if destination.exists(): raise ValueError('Fresh collection output required')
        destination.write_bytes(encode(result)); print(json.dumps(result)); raise SystemExit(0 if result['status'] == 'Passed' else 1)
