"""New offline evidence collector; never launches, stages, repairs or edits P34.

P34 recovery is historical only. The P35 acceptance schema deliberately cannot
accept P34 view requests or nondiscriminating distance-only rays as proof.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import shutil

from p31_native_health import scene_failures


SCHEMA = 'nsjt-p35-diagnostic-contract/1'
PRODUCERS = {'p34': 'GELua.nsjtP34Terrain.P34', 'p35': 'GELua.nsjtP35Terrain.P35'}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def write(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def records(text, protocol, marker):
    """Only an actual native logger record counts; console echoes do not."""
    prefix = re.compile(r'^\s*\d+(?:\.\d+)?\|[DIWE]\|'+re.escape(PRODUCERS[protocol])+r'\|\s*'+re.escape(marker)+r'\|(.*)$')
    result = []
    for line in text.splitlines():
        match = prefix.fullmatch(line)
        if match:
            result.append(json.loads(match[1]))
    return result


def marker_count(text, protocol, marker):
    prefix = re.compile(r'^\s*\d+(?:\.\d+)?\|[DIWE]\|'+re.escape(PRODUCERS[protocol])+r'\|\s*'+re.escape(marker)+r'\|')
    return sum(bool(prefix.match(line)) for line in text.splitlines())


def finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def vector(value, size=3):
    return isinstance(value, list) and len(value) == size and all(finite(v) for v in value)


def close(a, b, tolerance):
    return vector(a, len(b)) and max(abs(x-y) for x, y in zip(a, b)) <= tolerance


def transform_matches(actual, expected):
    if not isinstance(actual, dict):
        return False
    columns = actual.get('columns')
    return (close(actual.get('position'), expected['position'], 0.002)
            and isinstance(columns, list) and len(columns) >= 3
            and all(close(columns[i], expected['columns'][i], 1e-5) for i in range(3)))


def validate_contract(contract):
    """Reject incomplete future diagnostics rather than silently relaxing them."""
    if contract.get('schema') != SCHEMA:
        raise ValueError('P35 schema required; historical P34 is not a P35 acceptance fixture')
    if contract.get('mission') != '/levels/not_so_japan_toge/main.level.json':
        raise ValueError('One exact authored mission required')
    for key in ('surfaces', 'probes', 'views'):
        rows = contract.get(key)
        if not isinstance(rows, list) or not rows:
            raise ValueError('Nonempty '+key+' required')
        if any(not isinstance(row, dict) or not isinstance(row.get('id'), str) or not row['id'] for row in rows):
            raise ValueError('Named '+key+' required')
        if len({r['id'] for r in rows}) != len(rows):
            raise ValueError('Duplicate '+key+' IDs')
    surfaces = {r['id'] for r in contract['surfaces']}
    for surface in contract['surfaces']:
        t = surface.get('transform', {})
        if not vector(t.get('position')) or not isinstance(t.get('columns'), list) or len(t['columns']) != 3 or not all(vector(v) for v in t['columns']):
            raise ValueError('Exact submitted transform required')
    categories = {'inside', 'outside', 'rotated_only', 'unrotated_only', 'positive_control', 'negative_control'}
    if not categories.issubset({p.get('kind') for p in contract['probes']}):
        raise ValueError('Inside/outside/exclusive and positive/negative collision controls required')
    for probe in contract['probes']:
        if probe.get('kind') not in categories or not vector(probe.get('start_m')) or not finite(probe.get('length_m')) or probe['length_m'] <= 0 or type(probe.get('expected_hit')) is not bool:
            raise ValueError('Finite vertical probe with explicit expectation required')
        if probe['expected_hit']:
            if not finite(probe.get('plane_z_m')) or not isinstance(probe.get('target'), str) or not probe['target']:
                raise ValueError('Expected hit elevation and target identity required')
            if not 0 <= probe['start_m'][2]-probe['plane_z_m'] < probe['length_m']:
                raise ValueError('Expected surface must lie within vertical ray')
        if probe['kind'] == 'positive_control' and not probe['expected_hit'] or probe['kind'] == 'negative_control' and probe['expected_hit']:
            raise ValueError('Contradictory collision control')
        if probe.get('surface') not in surfaces and probe['kind'] not in ('positive_control', 'negative_control'):
            raise ValueError('Unknown probe surface')
    if len({tuple(p['start_m']) for p in contract['probes']}) != len(contract['probes']):
        raise ValueError('Duplicate probe locations do not discriminate controls')
    for surface in surfaces:
        if not {'inside', 'outside', 'rotated_only', 'unrotated_only'}.issubset({p['kind'] for p in contract['probes'] if p.get('surface') == surface}):
            raise ValueError('Every surface requires finite-footprint controls')
    for view in contract['views']:
        if (view.get('surface') not in surfaces or not vector(view.get('position_m')) or not vector(view.get('forward'))
                or abs(sum(v*v for v in view['forward'])-1) > 1e-5 or not finite(view.get('fov_deg')) or not 0 < view['fov_deg'] < 180):
            raise ValueError('Camera target pose/forward/FOV required')
    if surfaces != {v['surface'] for v in contract['views']}:
        raise ValueError('Camera evidence must cover every surface')


def indexed(rows, kind, expected, failures):
    selected = [r for r in rows if r.get('kind') == kind]
    ids = [r.get('id') for r in selected]
    if set(ids) != set(expected) or len(ids) != len(set(ids)):
        failures.append('Missing, unexpected or duplicate '+kind+' evidence')
    return {r.get('id'): r for r in selected}


def quaternion_forward(q):
    """Installed camera forward is quaternion * vec3(0,1,0)."""
    x, y, z, w = q
    return [2*(x*y-z*w), 1-2*(x*x+z*z), 2*(y*z+x*w)]


def evaluate_p35(text, contract, images):
    validate_contract(contract)
    rows = records(text, 'p35', 'P35_OBSERVATION')
    failures, unknown = [], []
    if any(not isinstance(row, dict) or row.get('kind') not in ('context', 'surface', 'probe', 'camera') for row in rows):
        raise ValueError('Unexpected diagnostic observation kind')
    if marker_count(text, 'p35', 'P35_CAPTURE_COMPLETE') != 1 or marker_count(text, 'p35', 'P35_STOP'):
        failures.append('Capture incomplete, duplicated or refused')
    context = indexed(rows, 'context', ['native'], failures).get('native', {})
    if context.get('mission') != contract['mission']:
        failures.append('Wrong/unverified actual mission')
    surfaces = indexed(rows, 'surface', [v['id'] for v in contract['surfaces']], failures)
    for c in contract['surfaces']:
        if not transform_matches(surfaces.get(c['id'], {}).get('transform'), c['transform']):
            failures.append('Native transform not retained: '+c['id'])
    probes = indexed(rows, 'probe', [v['id'] for v in contract['probes']], failures)
    for c in contract['probes']:
        actual = probes.get(c['id'], {})
        distance = actual.get('distance_m')
        if (not finite(distance) or distance < 0 or not close(actual.get('start_m'), c['start_m'], 0.002)
                or actual.get('length_m') != c['length_m']):
            unknown.append('Missing/invalid vertical ray evidence: '+c['id']); continue
        if (distance < c['length_m']) != c['expected_hit']:
            failures.append('Incorrect collision control/result: '+c['id']); continue
        if c['expected_hit']:
            if abs(c['start_m'][2]-distance-c['plane_z_m']) > 0.02:
                failures.append('Wrong hit elevation: '+c['id'])
            if actual.get('target') != c['target']:
                unknown.append('Unattributed hit (distance alone insufficient): '+c['id'])
    cameras = indexed(rows, 'camera', [v['id'] for v in contract['views']], failures)
    for c in contract['views']:
        actual = cameras.get(c['id'], {})
        if (type(actual.get('applied_frame')) is not int or type(actual.get('readback_frame')) is not int
                or actual['readback_frame'] <= actual['applied_frame']
                or actual.get('source') != 'core_camera.finalCameraData'
                or not vector(actual.get('quaternion'), 4)
                or abs(sum(v*v for v in actual['quaternion'])-1) > 1e-4
                or not close(quaternion_forward(actual['quaternion']), c['forward'], 0.002)
                or not close(actual.get('position_m'), c['position_m'], 0.05)
                or not close(actual.get('forward'), c['forward'], 0.002)
                or not finite(actual.get('fov_deg')) or abs(actual['fov_deg']-c['fov_deg']) > 0.05):
            failures.append('Effective delayed camera readback failed: '+c['id'])
        if actual.get('screenshot_sha256') not in images:
            failures.append('Missing camera-associated screenshot: '+c['id'])
    return {'verdict': 'Failed' if failures else 'Unknown' if unknown else 'Passed',
            'failures': failures, 'unknowns': unknown, 'observations': rows,
            'visual_interpretation': 'Unknown: associated pixels still require visual review',
            'wheel_contact': 'Unknown: ray checks are not wheel/contact acceptance'}


def evaluate_p34(text, contract, images):
    rows = records(text, 'p34', 'P34_OBSERVATION')
    surfaces = {r['name']: r for r in rows if r.get('kind') == 'terrain'}
    comparisons = []
    for c in contract['terrains']:
        expected = {'position': c['position_m'], 'columns': c['rotation_matrix']}
        comparisons.append({'id': c['name'], 'transform_retained': transform_matches(surfaces.get(c['name'], {}).get('transform'), expected)})
    failures = ['Native transform not retained: '+c['id'] for c in comparisons if not c['transform_retained']]
    if len(rows) != 9 or marker_count(text, 'p34', 'P34_CAPTURE_COMPLETE') != 1 or marker_count(text, 'p34', 'P34_STOP'):
        failures.append('Historical capture incomplete/refused')
    if not images:
        failures.append('Historical screenshots missing')
    return {'verdict': 'Failed' if failures else 'Unknown', 'failures': failures,
            'unknowns': ['Historical collision controls nondiscriminating', 'Historical camera requests are not readbacks'],
            'observations': rows, 'transforms': comparisons, 'historical_only': True,
            'visual_interpretation': 'Unknown: horizon-level images do not show footprint',
            'wheel_contact': 'Unknown: no validated contact evidence'}


def collect(log, exit_record, contract, screenshot_root, output, protocol='p35'):
    """Read retained inputs and write only a new output directory; no retry overwrite."""
    paths = [Path(p).resolve() for p in (log, exit_record, contract, screenshot_root)]
    output = Path(output).resolve()
    if output.exists():
        raise ValueError('Fresh output required; consumed evidence never overwritten')
    if any(output == p or p in output.parents or output in p.parents for p in paths):
        raise ValueError('Output must be disjoint from every retained input')
    sources = list(paths[:3]) + sorted(p for p in paths[3].rglob('*') if p.is_file())
    if any(p.is_symlink() or p.is_junction() for p in [*paths, *sources]):
        raise ValueError('Linked evidence requires separately reviewed resolution')
    before = [{'path': str(p), 'sha256': digest(p)} for p in sources]
    output.mkdir(parents=True)
    result = {'schema': 'nsjt-p35-collection/1', 'protocol': protocol,
              'native_exit_code': None, 'native_process': 'Unknown', 'collection_errors': [],
              'diagnostic': {'verdict': 'Unknown'}, 'staged_or_launched': False,
              'further_launch_authorized': False}
    try:
        ex = load(paths[1]); result['native_exit_code'] = ex['ExitCode']
        if type(result['native_exit_code']) is not int:
            raise ValueError('Native exit code must be an actual integer')
        result['native_process'] = 'Exited normally' if ex['ExitCode'] == 0 else 'Nonzero exit; cause requires review'
        text = paths[0].read_text(encoding='utf-8-sig', errors='replace')
        images = []
        for source in sources[3:]:
            if source.suffix.lower() != '.png':
                continue
            dest = output/'screenshots'/source.relative_to(paths[3])
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, dest)
            images.append({'source': str(source), 'path': str(dest), 'sha256': digest(dest)})
        write(output/'screenshots.json', images)
        evaluate = evaluate_p34 if protocol == 'p34' else evaluate_p35
        result['diagnostic'] = evaluate(text, load(paths[2]), {r['sha256'] for r in images})
        result['scene_failures'] = scene_failures(text)
        if result['scene_failures']:
            result['diagnostic']['verdict'] = 'Failed'
        if ex['ExitCode'] != 0:
            result['diagnostic']['failures'].append('Native process exited with nonzero code; independent of collection success')
            result['diagnostic']['verdict'] = 'Failed'
        result['image_count'] = len(images)
    except Exception as error:
        result['collection_errors'].append(type(error).__name__+': '+str(error))
    result['input_bytes_unchanged'] = all(Path(r['path']).is_file() and digest(r['path']) == r['sha256'] for r in before)
    if not result['input_bytes_unchanged']:
        result['collection_errors'].append('Retained evidence changed during collection')
    result['collection_status'] = 'Failed' if result['collection_errors'] else 'Complete'
    result['accepted'] = False  # Collection never substitutes native/human visual/contact acceptance.
    write(output/'input_manifest.json', before)
    write(output/'result.json', result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['collect'])
    for key in ('log', 'exit', 'contract', 'screenshot-root', 'output'):
        parser.add_argument('--'+key, required=True, type=Path)
    parser.add_argument('--protocol', choices=['p34', 'p35'], default='p35')
    args = parser.parse_args()
    result = collect(args.log, args.exit, args.contract, args.screenshot_root, args.output, args.protocol)
    summary = {k: result[k] for k in ('collection_status', 'native_exit_code', 'native_process', 'collection_errors')}
    summary['diagnostic_verdict'] = result['diagnostic']['verdict']
    summary['result'] = str(args.output/'result.json')
    print(json.dumps(summary, allow_nan=False))
    return 2 if result['collection_errors'] else 1 if result['diagnostic']['verdict'] == 'Failed' else 0


if __name__ == '__main__':
    raise SystemExit(main())
