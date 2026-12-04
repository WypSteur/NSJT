"""Measured Forest JSON contract, anchored to the frozen 0.40.6 witness.

Reads originals/native evidence; writes only explicit fresh offline outputs.
No launch, editor mutation, staging or native-profile writes occur here.
"""
import argparse
import copy
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import re
import zipfile

import numpy as np
from p32_placement import validate as validate_placement

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(r'D:\NotSoJapanToge_Geodata')
OUTPUT = DATA/'p35r/forest_verified02'
CONTRACT_PATH = OUTPUT/'verified_contract.json'
SESSION = Path(r'D:\NotSoJapanToge_RuntimeEvidence\p35r_forest02\session_witness01')
BASE = 'levels/not_so_japan_toge/'
SCHEMA = 'nsjt-p35r-forest-native-contract/1'
VERSION = 'native-column-triplets-unscaled-basis-0.40.6/1'
ENGINE = Path(r'D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe')
SOURCE_ROOT = Path(r'D:\Initial D The Arcade Map Ports')
SOURCES = {'akina': SOURCE_ROOT/'gameproject_akina_day_dry.zip', 'akagi': SOURCE_ROOT/'gameproject_akagi.zip'}
REPORTS = {'akina': ROOT/'build/p24r_akina/release03/manifests/forest_terrain.json',
           'akagi': ROOT/'build/p25_combined/release03/manifests/forest_terrain.json'}
FIXTURE = DATA/'p35r/forest05/nsjt_p35r_forest.zip'
PLACEMENTS = DATA/'p33/engineering03/haruna_akagi_3_7500_3301/placements.json'
# These are actual frozen observations, not caller-supplied 'Passed' claims.
ANCHORS = {
    FIXTURE: '8a175a97c226eedc30cd1a301ddac22334ab83556458c2fab51c2f15a2ec6e9c',
    SESSION/'runtime/beamng.log': '9dd16f3c65b869021579aff857da33de836edb1028898a28dc0ede5abd92cf4e',
    SESSION/'exit.local.json': 'f2c7a0c3fc72808d0506d5b76496d2c2879a2dc525a6ede7476e5b56f4bd0651',
    SESSION/'closure.local.json': '90934c7f4c44ed25b294ec4480a419f0aeb6bb9dc32ebe81545ce22a9283103c',
    SESSION/'staging.local.json': '4a71b613c6152cc68df0c4a6dbea74caf2d89f8fae7db7bda8bfcb6ef41fa8eb',
    SESSION/'launch.local.json': '95e65f03633bf0aae8e3263ea511a476cf403b539288f019e832a2d96bc7537c',
    ENGINE: 'e3d05c05332676aa0b90c869b61002e9ab0aaee020a93611715ae7871a4c929a',
    SOURCES['akina']: '77c4c49f70443f873c80d9c72af1a91ca44df4eca89817fd18d6e6d4d27d4b4e',
    SOURCES['akagi']: '8573b3f93ac05dd3aab333a59218518917544c6f3f0ec4fbcf1661bd207ff63f',
    REPORTS['akina']: 'e81f226bffc6d4a77f1603e5ee4309fe8d77d3f0092810aa88808884a7f49788',
    REPORTS['akagi']: 'c3611e87137c666a28a314cfd83d303ce84fe222453c975f988780472556d98d',
    PLACEMENTS: '4835309d293a870dc3e357afc3601124d628d9529e2d6dd7e1907f7148a6002e',
}
_RECEIPT_TOKEN = object()


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def payload(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()+b'\n'


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def check_anchors():
    for path, expected in ANCHORS.items():
        if sha(path) != expected: raise ValueError('Native Forest evidence anchor changed: '+str(path))


def _yaw(degrees):
    angle = float(degrees)*math.pi/180.; c = math.cos(angle); s = math.sin(angle)
    return np.array([[c, -s, 0.], [s, c, 0.], [0., 0., 1.]])


def _vector(value, count, label):
    array = np.asarray(value, dtype=float)
    if array.shape != (count,) or not np.isfinite(array).all(): raise ValueError('Invalid '+label)
    return array


def _close(a, b, tolerance, label):
    aa = np.asarray(a, dtype=float); bb = np.asarray(b, dtype=float)
    if aa.shape != bb.shape or not np.isfinite(aa).all() or not np.isfinite(bb).all() or np.max(np.abs(aa-bb), initial=0) > tolerance:
        raise ValueError('Native Forest mismatch: '+label)
    return float(np.max(np.abs(aa-bb), initial=0))


def _native_rows(text):
    observations = []; completions = []
    for line in text.splitlines():
        if 'P35R_FOREST_STOP|' in line: raise ValueError('Native witness contains STOP')
        marker = re.search(r'P35R_FOREST_OBSERVATION\|\s*(\{.*\})', line)
        if marker: observations.append(json.loads(marker.group(1)))
        marker = re.search(r'P35R_FOREST_CAPTURE_COMPLETE\|\s*(\{.*\})', line)
        if marker: completions.append(json.loads(marker.group(1)))
    if len(completions) != 1 or completions[0].get('captured') != 18 or completions[0].get('total_items') != 18 or completions[0].get('mission') != '/'+BASE+'main.level.json':
        raise ValueError('Incomplete native Forest witness')
    if len(observations) != 18 or len({r['id'] for r in observations}) != 18:
        raise ValueError('Native Forest identities missing/duplicated')
    return observations


def evidence_review():
    """Independent original-source/native comparison; no frozen collector import."""
    check_anchors()
    if read(SESSION/'exit.local.json').get('ExitCode') != 0: raise ValueError('Native witness did not exit normally')
    closure = read(SESSION/'closure.local.json')
    if closure.get('ExitCode') != 0 or closure.get('TestFailures') or closure.get('CollectionErrors') or closure.get('Failure') is not None:
        raise ValueError('Witness scope did not close successfully')
    native = _native_rows((SESSION/'runtime/beamng.log').read_text(errors='replace'))
    index = {r['id']: r for r in native}; placements = read(PLACEMENTS)
    with zipfile.ZipFile(FIXTURE) as fixture:
        contract = json.loads(fixture.read('lua/ge/extensions/nsjtP35rForest.contract.json'))
        managed = json.loads(fixture.read(BASE+'art/forest/managedItemData.json'))
        if contract.get('total_forest_items') != 18 or len(contract.get('witnesses', [])) != 6 or len(managed) != 6:
            raise ValueError('Unexpected pinned witness structure')
        mapping = {}; source_classes = {}; summaries = []; comparisons = []
        for stage, report_path in REPORTS.items():
            with zipfile.ZipFile(SOURCES[stage]) as archive:
                member = next(n for n in archive.namelist() if n.endswith('/art/forest/managedItemData.json'))
                actual_types = json.loads(archive.read(member))
            for definition in read(report_path)['forest_definitions']:
                source_name = definition['source_key']; canonical = definition['canonical_name']
                if source_name in mapping and mapping[source_name] != canonical: raise ValueError('Ambiguous source Forest type alias')
                consumer_class = actual_types[source_name].get('class')
                if consumer_class != 'TSForestItemData': raise ValueError('Unsupported original Forest consumer class')
                mapping[source_name] = canonical; source_classes[source_name] = consumer_class
        if len(mapping) != 35: raise ValueError('Complete canonical Forest alias coverage changed')
        expected_ids = []
        for w in contract['witnesses']:
            stage = w['stage']; placement = placements[stage]
            if w['placement'] != placement or w['archive_sha256'] != ANCHORS[SOURCES[stage]]:
                raise ValueError('Witness provenance/placement differs from independently pinned source')
            with zipfile.ZipFile(SOURCES[stage]) as original:
                raw_member = original.read(w['source_member']); raw = raw_member.splitlines()[w['source_line']-1]; source = json.loads(raw)
                if hashlib.sha256(raw).hexdigest() != w['source_row_sha256'] or hashlib.sha256(raw_member).hexdigest() != w['source_member_sha256'] or source != w['source']:
                    raise ValueError('Source-qualified original Forest row differs')
                definitions_member = next(n for n in original.namelist() if n.endswith('/art/forest/managedItemData.json'))
                original_definitions = json.loads(original.read(definitions_member))
                original_definition = original_definitions[source['type']]
            canonical = mapping[source['type']]
            if canonical != w['canonical_type'] or managed[canonical].get('class') != 'TSForestItemData':
                raise ValueError('Witness canonical Forest consumer differs')
            # Existing canonicalization changes identities/shape references only.
            for field, value in original_definition.items():
                if field not in {'name', 'internalName', 'shapeFile'} and managed[canonical].get(field) != value:
                    raise ValueError('Canonical Forest nonidentity definition differs: '+field)
            S = _vector(source['rotationMatrix'], 9, 'original Forest rotation').reshape(3, 3)
            position = _vector(source['pos'], 3, 'original Forest position'); R = _yaw(placement['yaw_degrees'])
            anchor = np.array([*placement['source_anchor_xy_m'], 0.]); placed = R @ (position-anchor)+placement['translation_xyz_m']
            expected = {
                'reference': (position, S, S.T),
                'column_candidate': (placed, S @ R.T, R @ S.T),
                'row_candidate': (placed+np.array([100., 0., 0.]), R @ S, S.T @ R.T),
            }
            variants = {v['role']: v for v in w['variants']}
            if set(variants) != set(expected): raise ValueError('Unexpected diagnostic variants')
            packaged_rows = [json.loads(row) for row in fixture.read(w['canonical_member']).splitlines() if row.strip()]
            if len(packaged_rows) != 3: raise ValueError('Unexpected Forest file instance count')
            native_ids = set(); native_scales = []; errors = []
            for role, (expected_position, expected_serialized, expected_basis) in expected.items():
                identity = w['id']+'_'+role; expected_ids.append(identity); observation = index.get(identity)
                v = variants[role]
                if not observation or v['id'] != identity or observation.get('found') is not True or observation.get('matches') != 1:
                    raise ValueError('Missing or ambiguous native Forest item')
                record = v['record']
                if record not in packaged_rows: raise ValueError('Contract differs from actual packaged Forest row')
                _close(record['pos'], expected_position, 1e-11, 'packaged source-derived position')
                _close(record['rotationMatrix'], expected_serialized.ravel(), 1e-14, 'packaged source-derived rotation')
                for field, value in source.items():
                    if field not in {'pos', 'rotationMatrix', 'type'} and record.get(field) != value:
                        raise ValueError('Source instance metadata changed: '+field)
                if record['type'] != canonical or observation.get('canonical_type') != canonical or observation.get('shapeFile') != managed[canonical]['shapeFile']:
                    raise ValueError('Native Forest type/shape identity differs')
                if type(observation.get('scale')) not in (int, float) or not math.isfinite(observation['scale']):
                    raise ValueError('Invalid native Forest scale')
                scale_error = abs(observation['scale']-source['scale'])
                if scale_error > 2e-5: raise ValueError('Native Forest scale differs')
                native_basis = np.array(observation['columns'], dtype=float).T
                basis_error = _close(native_basis, expected_basis, 2e-5, 'source-derived native basis')
                position_error = _close(observation['position'], expected_position, .002, 'native position')
                native_ids.add(observation['native_data_id']); native_scales.append(observation['scale'])
                errors.append(basis_error)
                comparisons.append({'id': identity, 'role': role, 'canonical_type': canonical, 'native_data_id': observation['native_data_id'],
                                    'shape': observation['shapeFile'], 'position_error_max_m': position_error,
                                    'basis_error_max': basis_error, 'scale_error': scale_error,
                                    'key': observation['key'], 'uid': observation['uid']})
            if len(native_ids) != 1: raise ValueError('Per-witness native data-block identity differs')
            native_reference = np.array(index[w['id']+'_reference']['columns']).T
            if np.max(abs(native_reference-S)) < .1: raise ValueError('Source witness does not discriminate row ordering')
            intended = R @ native_reference
            good = np.array(index[w['id']+'_column_candidate']['columns']).T
            bad = np.array(index[w['id']+'_row_candidate']['columns']).T
            _close(good, intended, 2e-5, 'effective rigid orientation from actual native reference')
            wrong_distance = float(np.max(abs(bad-intended)))
            if wrong_distance < .001: raise ValueError('Wrong multiplication convention not discriminated')
            if source['scale'] != 1 and np.max(abs(native_reference-S.T*source['scale'])) < .001:
                raise ValueError('Authored scale unexpectedly embedded in native basis')
            summaries.append({'id': w['id'], 'stage': stage, 'source_member': w['source_member'], 'source_line': w['source_line'],
                              'source_row_sha256': w['source_row_sha256'], 'canonical_type': canonical,
                              'scale': source['scale'], 'native_basis_scale': 'unscaled', 'convention': 'column',
                              'wrong_candidate_basis_distance_max': wrong_distance, 'basis_error_max': max(errors)})
        if [r['id'] for r in native] != expected_ids: raise ValueError('Native Forest observation identity/order changed')
    check_anchors()
    return {'schema': SCHEMA, 'contract_version': VERSION, 'status': 'Verified native numeric orientation only',
            'engine_version': '0.40.6.0.312033', 'convention': 'column', 'basis_scale': 'unscaled',
            'source_consumers': sorted(set(source_classes.values())), 'source_consumer_classes': source_classes,
            'anchors': {str(p): value for p, value in ANCHORS.items()},
            'source_type_aliases': mapping, 'witnesses': summaries, 'observations': comparisons,
            'driving_contact_visual_acceptance': 'Not tested by this witness',
            'verification_tool_sha256': sha(__file__)}


@dataclass(frozen=True)
class VerifiedForestContract:
    """Opaque receipt issued only after actual evidence is recomputed."""
    path: str
    sha256: str
    contract_version: str
    engine_sha256: str
    source_type_aliases: tuple
    _token: object


def load_verified_contract(path=CONTRACT_PATH):
    """Reject caller-authored Passed flags: recompute exact pinned native proof."""
    actual = read(path); expected = evidence_review()
    if actual != expected: raise ValueError('Forest contract does not equal the independently recomputed native evidence')
    return VerifiedForestContract(str(Path(path)), sha(path), VERSION, ANCHORS[ENGINE],
                                  tuple(sorted(expected['source_type_aliases'].items())), _RECEIPT_TOKEN)


def transform_record(source, canonical_type, placement, verified_contract):
    """Measured column-triplet Forest transform, preserving all other metadata."""
    if not isinstance(verified_contract, VerifiedForestContract) or verified_contract._token is not _RECEIPT_TOKEN or verified_contract.contract_version != VERSION:
        raise ValueError('A freshly verified native Forest contract receipt is required')
    validate_placement(placement)
    if dict(verified_contract.source_type_aliases).get(source.get('type')) != canonical_type:
        raise ValueError('Source Forest type does not match the accepted canonical alias')
    position = _vector(source.get('pos'), 3, 'Forest position')
    S = _vector(source.get('rotationMatrix'), 9, 'Forest rotation').reshape(3, 3)
    if type(source.get('scale')) not in (int, float) or not math.isfinite(source['scale']) or source['scale'] <= 0:
        raise ValueError('Invalid authored Forest uniform scale')
    R = _yaw(placement['yaw_degrees']); anchor = np.array([*placement['source_anchor_xy_m'], 0.])
    result = copy.deepcopy(source); result['type'] = canonical_type
    result['pos'] = (R @ (position-anchor)+placement['translation_xyz_m']).tolist()
    result['rotationMatrix'] = (S @ R.T).ravel().tolist()
    return result


def prepare(destination=OUTPUT):
    destination = Path(destination)
    if destination.exists(): raise ValueError('Fresh verified Forest output required')
    report = evidence_review(); destination.mkdir(parents=True)
    (destination/'verified_contract.json').write_bytes(payload(report))
    (destination/'NOT_RUNTIME_ACCEPTANCE.txt').write_text('Native Forest numeric orientation verified only. No complete-world drive/contact acceptance. No staging or launch authorized.\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('output', nargs='?', default=str(OUTPUT)); args = parser.parse_args()
    report = prepare(args.output)
    print(json.dumps({'status': report['status'], 'convention': report['convention'], 'witnesses': len(report['witnesses']), 'observations': len(report['observations'])}))
