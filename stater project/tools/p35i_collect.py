"""Versioned integrated-world evidence protocol. Offline only; never launches/stages.

No ray distance is promoted to object identity or wheel-contact acceptance.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys

from p31_native_health import scene_failures

SCHEMA = 'nsjt-p35-integrated-contract/1'
PRODUCER = 'GELua.nsjtP35Integrated.P35I'
MISSION = '/levels/not_so_japan_toge/main.level.json'


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def finite(v):
    return type(v) in (int, float) and math.isfinite(v)


def vector(v, n=3):
    return isinstance(v, list) and len(v) == n and all(finite(x) for x in v)


def close(a, b, tolerance):
    return vector(a, len(b)) and max(abs(x-y) for x, y in zip(a, b)) <= tolerance


def quaternion_forward(q):
    x,y,z,w=q
    return [2*(x*y-z*w),1-2*(x*x+z*z),2*(y*z+x*w)]


def validate_contract(c):
    if c.get('schema') != SCHEMA or c.get('mission') != MISSION:
        raise ValueError('Exact versioned integrated mission required')
    for key in ('objects', 'materials', 'forest_types', 'views', 'probes', 'checkpoints'):
        if not isinstance(c.get(key), list) or not c[key]:
            raise ValueError('Nonempty '+key+' required')
        if any(not isinstance(r, dict) or not isinstance(r.get('id'), str) for r in c[key]):
            raise ValueError('Named rows required: '+key)
        if len({r['id'] for r in c[key]}) != len(c[key]):
            raise ValueError('Duplicate '+key)
    if len(c['forest_types']) != 35 or c.get('static_forest_placements') != 69337:
        raise ValueError('Full forest source accounting required')
    if len(c['views']) != 4 or {v.get('stage') for v in c['views']} != {'akina', 'akagi'}:
        raise ValueError('Four finite-plane views required')
    for v in c['views']:
        if not vector(v.get('position_m')) or not vector(v.get('forward')) or abs(sum(x*x for x in v['forward'])-1) > 1e-6:
            raise ValueError('Finite normalized camera pose required')
        if (not finite(v.get('min_fov_deg')) or not finite(v.get('max_fov_deg'))
            or not 0<v['min_fov_deg']<=v['max_fov_deg']<180 or v.get('stable_readback_frames')!=3):
            raise ValueError('Bounded useful camera FOV and three stable readbacks required')
    for q in c['probes']:
        if not vector(q.get('start_m')) or not finite(q.get('length_m')) or q['length_m'] <= 0 or type(q.get('expected_hit')) is not bool:
            raise ValueError('Explicit finite probe expectations required')
        if q['expected_hit'] and not finite(q.get('height_m')):
            raise ValueError('Hit elevation required')
    for q in c['checkpoints']:
        if not vector(q.get('position_m')) or not finite(q.get('radius_m')) or q['radius_m'] <= 0:
            raise ValueError('Bounded traversal checkpoint required')
    for o in c['objects']:
        if 'rotationMatrix' in o:
            if not vector(o['rotationMatrix'], 9) or not isinstance(o.get('expected_columns'), list) or len(o['expected_columns']) != 3:
                raise ValueError('Independent expected mathematical columns required')
            m = o['rotationMatrix']; expected = [[m[i], m[i+3], m[i+6]] for i in range(3)]
            if o['expected_columns'] != expected:
                raise ValueError('Expected columns must implement mathematical source/world yaw')


def parse(text):
    pattern = re.compile(r'^\s*\d+(?:\.\d+)?\|[DIWE]\|'+re.escape(PRODUCER)+r'\|\s*(P35I_[A-Z_]+)\|(.*)$')
    result = []
    for line in text.splitlines():
        m = pattern.fullmatch(line)
        if m:
            result.append((m[1], json.loads(m[2])))
    return result


def evaluate(text, contract, native_exit, screenshots):
    validate_contract(contract)
    pairs = parse(text)
    observations = [r for marker, r in pairs if marker == 'P35I_OBSERVATION']
    failures, unknowns = [], []
    allowed = {'context', 'object', 'material', 'forest_type', 'probe', 'camera', 'vehicle', 'checkpoint', 'traversal', 'camera_return'}
    if any(not isinstance(r, dict) or r.get('kind') not in allowed for r in observations):
        raise ValueError('Unknown observation kind')
    if native_exit != 0:
        failures.append('Native exit nonzero: '+str(native_exit))
    if sum(m == 'P35I_START_PASSED' for m, _ in pairs) != 1 or sum(m == 'P35I_CAPTURE_COMPLETE' for m, _ in pairs) != 1:
        failures.append('Incomplete or duplicated start/finish protocol')
    if any(m == 'P35I_STOP' for m, _ in pairs):
        failures.append('Native logger refused/stopped')
    def rows(kind, expected=None):
        found = [r for r in observations if r.get('kind') == kind]
        if expected is not None:
            ids = [r.get('id') for r in found]
            if set(ids) != set(expected) or len(ids) != len(set(ids)):
                failures.append('Missing/unexpected/duplicate '+kind+' evidence')
        return {r.get('id'): r for r in found}
    context = rows('context', ['world']).get('world', {})
    if context.get('mission') != MISSION or context.get('forest_managers') != 1 or context.get('terrain_blocks') != 0:
        failures.append('Wrong mission/world ownership')
    objects = rows('object', [r['id'] for r in contract['objects']])
    orientation = {}
    for c in contract['objects']:
        a = objects.get(c['id'], {})
        if not a.get('found') or a.get('class') != c['class']:
            failures.append('Missing/wrong scene consumer: '+c['id']); continue
        for key in ('shapeName', 'collisionType'):
            if key in c and a.get(key) != c[key]:
                failures.append('Changed '+key+': '+c['id'])
        if 'position' in c and not close(a.get('transform', {}).get('position'), c['position'], 0.03):
            failures.append('Position not retained: '+c['id'])
        if 'scale' in c and not close(a.get('transform',{}).get('scale'),c['scale'],0.003):
            failures.append('Authored scale not retained: '+c['id'])
        if 'rotationMatrix' in c:
            cols = a.get('transform', {}).get('columns', [])[:3]
            matrix = c['rotationMatrix']
            direct = [matrix[i:i+3] for i in (0, 3, 6)]
            transpose = [list(x) for x in zip(*direct)]
            orientation[c['id']] = ('serialized_chunks' if len(cols) == 3 and all(close(cols[i], direct[i], 2e-5) for i in range(3)) else
                'serialized_transpose' if len(cols) == 3 and all(close(cols[i], transpose[i], 2e-5) for i in range(3)) else 'unmatched')
            if not (len(cols) == 3 and all(close(cols[i], c['expected_columns'][i], 2e-5) for i in range(3))):
                failures.append('Native basis does not implement mathematical world yaw: '+c['id'])
    materials = rows('material', [r['id'] for r in contract['materials']])
    for c in contract['materials']:
        a = materials.get(c['id'], {})
        if not a.get('found') or a.get('mapTo') != c.get('mapTo'):
            failures.append('Material missing/mapTo mismatch: '+c['id'])
        if 'groundType' in c and a.get('groundType') != c['groundType']:
            failures.append('GroundType mismatch: '+c['id'])
    forest = rows('forest_type', [r['id'] for r in contract['forest_types']])
    for c in contract['forest_types']:
        a = forest.get(c['id'], {})
        if not a.get('found') or a.get('shapeFile') != c['shapeFile']:
            failures.append('Forest type missing/mismatch: '+c['id'])
    probes = rows('probe', [r['id'] for r in contract['probes']])
    for c in contract['probes']:
        a = probes.get(c['id'], {}); d = a.get('distance_m')
        if not finite(d) or d < 0 or not close(a.get('start_m'), c['start_m'], 0.002) or a.get('length_m') != c['length_m']:
            failures.append('Invalid/unavailable mandatory ray: '+c['id']); continue
        hit = d < c['length_m']-0.001
        if hit != c['expected_hit']:
            failures.append('Finite-footprint/control mismatch: '+c['id'])
        elif hit and abs(c['start_m'][2]-d-c['height_m']) > 0.03:
            failures.append('Ray hit wrong elevation: '+c['id'])
        if hit:
            unknowns.append('Distance-only ray has no object/material attribution: '+c['id'])
    cameras = rows('camera', [r['id'] for r in contract['views']])
    for c in contract['views']:
        a = cameras.get(c['id'], {})
        if (not close(a.get('position_m'), c['position_m'], 0.1) or not close(a.get('forward'), c['forward'], 0.003)
            or a.get('source') != 'core_camera.finalCameraData' or type(a.get('applied_frame')) is not int
            or type(a.get('readback_frame')) is not int or a['readback_frame'] <= a['applied_frame']
            or not vector(a.get('quaternion'), 4) or abs(sum(x*x for x in a.get('quaternion', []))-1)>1e-4
            or vector(a.get('quaternion'),4) and not close(quaternion_forward(a['quaternion']),a.get('forward',[0,0,0]),0.003)
            or not finite(a.get('fov_deg')) or not c['min_fov_deg']<=a['fov_deg']<=c['max_fov_deg']
            or type(a.get('stable_frames')) is not int or a['stable_frames']<c['stable_readback_frames']):
            failures.append('Delayed effective camera mismatch: '+c['id'])
    checkpoint_rows = [r for r in observations if r.get('kind') == 'checkpoint']
    if [r.get('id') for r in checkpoint_rows] != [r['id'] for r in contract['checkpoints']]:
        failures.append('Ordered traversal checkpoints incomplete')
    vehicles = [r for r in observations if r.get('kind') == 'vehicle']
    initial = next((r for r in vehicles if r.get('id') == 'initial'), {}).get('vehicle', {})
    final = next((r for r in vehicles if r.get('id') == 'final'), {}).get('vehicle', {})
    if not initial.get('id') or initial.get('id') != final.get('id'):
        failures.append('Initial/final vehicle identity not retained')
    for v in (initial, final):
        if v.get('jbeam') != contract.get('vehicle_model') or str(v.get('partConfig', '')).lstrip('/') != contract.get('vehicle_configuration'):
            failures.append('Stock vehicle configuration not established')
    previous_time = -1
    for expected, actual in zip(contract['checkpoints'], checkpoint_rows):
        if (not vector(actual.get('position_m')) or math.dist(actual['position_m'], expected['position_m'])>expected['radius_m']
                or actual.get('vehicle_id') != initial.get('id') or not finite(actual.get('elapsed_s')) or actual['elapsed_s'] <= previous_time):
            failures.append('Invalid checkpoint position/vehicle/time: '+expected['id'])
        previous_time = actual.get('elapsed_s', previous_time)
    traversal = rows('traversal', ['final']).get('final', {})
    if traversal.get('mission_changes') != 0 or traversal.get('vehicle_changes') != 0 or traversal.get('large_position_jumps') != 0:
        failures.append('Traversal continuity guard failed/unavailable')
    if len(screenshots) < 4:
        failures.append('Fewer than four required local images: requested camera evidence incomplete')
    unknowns.extend(['Human visual interpretation and exact screenshot/view association require review',
        'Wheel support, junction traversal and driving quality require human report',
        'Exact friction, terrain API equivalence and native forest placement enumeration unverified',
        'Off-diagonal matrix columns checked against mathematical yaw; geometric/visual review remains necessary'])
    health = scene_failures(text)
    if health:
        failures.extend('Engine scene failure: '+str(x) for x in health)
    return {'collection_status': 'Complete', 'native_exit': native_exit,
        'diagnostic_verdict': 'Failed' if failures else 'PassedWithinReadOnlyScope',
        'full_acceptance': 'Failed' if failures else 'UnknownPendingHumanReview',
        'failures': failures, 'unknowns': unknowns, 'orientation_conventions': orientation,
        'observations': observations, 'screenshot_files': screenshots}


def collect(log, exit_path, contract_path, screenshot_root, output):
    out = Path(output)
    if out.exists():
        raise ValueError('New output directory required; historical evidence never overwritten')
    out.mkdir(parents=True)
    try:
        exit_record = load(exit_path)
        code = exit_record if type(exit_record) is int else next((exit_record[k] for k in ('ExitCode', 'exit_code', 'exitCode', 'exitcode') if k in exit_record), None)
        if type(code) is not int:
            raise ValueError('Actual integer exit code missing')
        images = [{'path': str(p), 'sha256': sha(p), 'bytes': p.stat().st_size} for p in sorted(Path(screenshot_root).rglob('*')) if p.is_file() and p.suffix.lower() in ('.png', '.jpg', '.jpeg')]
        result = evaluate(Path(log).read_text(encoding='utf-8', errors='replace'), load(contract_path), code, images)
        result['inputs'] = {str(p): sha(p) for p in (Path(log), Path(exit_path), Path(contract_path))}
    except Exception as e:
        result = {'collection_status': 'Error', 'diagnostic_verdict': 'Unknown', 'full_acceptance': 'Unknown', 'error': type(e).__name__+': '+str(e)}
    (out/'result.json').write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False)+'\n', encoding='utf-8')
    return result


if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('command', choices=['collect'])
    for key in ('log', 'exit', 'contract', 'screenshot-root', 'output'):
        a.add_argument('--'+key, required=True)
    n = a.parse_args(); r = collect(n.log, n.exit, n.contract, n.screenshot_root, n.output)
    print(json.dumps({k: r[k] for k in ('collection_status', 'diagnostic_verdict', 'full_acceptance')}))
    sys.exit(2 if r['collection_status'] == 'Error' else 1 if r['diagnostic_verdict'] == 'Failed' else 0)
