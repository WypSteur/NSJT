"""Freeze and summarize stopped native evidence, without changing consumed files."""
from pathlib import Path
import collections
import json
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import p35ri_runtime as r
import p35ri_collect as protocol

p = r.load(r.PLAN)
r.scope(p)
r.validate_qa()
if any(p['authorization'].values()) or any(p['launch_budget'].values()):
    raise ValueError('Both starts must be consumed')
s = Path(p['sessions']['Integrated'])
closure = r.load(s / 'closure.local.json')
if closure['ExitCode'] != 0 or closure['Failure'] or closure['CollectionErrors']:
    raise ValueError('Unexpected native exit or collection failure; retain for separate investigation')
out = r.EVIDENCE / 'review_stop01'
if out.exists():
    raise ValueError('Preserve existing review')
out.mkdir()
frozen = r.fingerprints([f for f in s.rglob('*') if f.is_file()])
r.dump(out / 'frozen_session.local.json', frozen)
frozen_active = r.fingerprints([Path(p[k]['destination']) for k in ('package', 'logger', 'contract')])
r.dump(out / 'frozen_staged_inputs.local.json', frozen_active)
for key in ('package', 'logger', 'contract'):
    if r.sha(p[key]['destination']) != p[key]['sha256']:
        raise ValueError('Staged input changed: ' + key)
for key in ('discovery_before.local.json', 'discovery_after.local.json'):
    r.validate_discovery(r.load(s / key))
before = r.load(s / 'protected_before.local.json')
after = r.load(s / 'protected_after.local.json')
r.assert_protected(r.load(p['reviews']['Bootstrap']['protected_snapshot']), before, p['allowed_identical_byte_ini'])
r.assert_protected(before, after, p['allowed_identical_byte_ini'])
r.assert_protected(after, r.protected_snapshot(r.load(p['discovery'])), p['allowed_identical_byte_ini'])
c = r.load(r.CONTRACT)
log = s / 'runtime/beamng.log'
text = r.read_runtime_log(log)
if r.evaluate_log(text, 'Integrated', p['effective_userpath']):
    raise ValueError('Native context/scene import failure needs separate investigation')
result = protocol.evaluate(text, c, 0, [])
pairs = protocol.parse(text)
obs = [row for marker, row in pairs if marker == 'P35RI_OBSERVATION']
counts = collections.Counter(row['kind'] for row in obs)
actual_probes = {row['id']: row for row in obs if row['kind'] == 'probe'}
probes = []
for q in c['probes']:
    a = actual_probes[q['id']]
    hit = a['distance_m'] < q['length_m'] - .001
    probes.append({'id': q['id'], 'expected_hit': q['expected_hit'], 'observed_hit': hit,
        'distance_m': a['distance_m'], 'hit_z_m': q['start_m'][2]-a['distance_m'] if hit else None,
        'start_m': q['start_m'], 'matched': hit == q['expected_hit'],
        'native_target_identity': 'Unknown: distance-only API'})
mandatory_prefixes = ('Wrong mission/', 'Native Forest', 'Missing/wrong scene', 'Changed ',
    'Position not retained:', 'Authored scale', 'Native basis', 'Material missing', 'GroundType mismatch',
    'Forest type', 'Invalid/unavailable mandatory ray:', 'Finite-footprint/', 'Ray hit wrong elevation')
precheck_failures = [v for v in result['failures'] if v.startswith(mandatory_prefixes)]
scene = []
with zipfile.ZipFile(p['package']['path']) as z:
    for name in z.namelist():
        if name.endswith('/items.level.json'):
            scene.extend(json.loads(line) for line in z.read(name).decode('utf-8-sig').splitlines() if line.strip())
native_objects = [v for v in obs if v['kind'] == 'object']
nearby = {}
for q in c['probes']:
    if q['id'] not in ('akina_outside', 'akina_unrotated_only'):
        continue
    x, y, z = q['start_m']
    nearby[q['id']] = [v for v in native_objects if v.get('bounds', {}).get('min')
        and v.get('collisionType') != 'None'
        and v['bounds']['min'][0]-.03 <= x <= v['bounds']['max'][0]+.03
        and v['bounds']['min'][1]-.03 <= y <= v['bounds']['max'][1]+.03
        and v['bounds']['min'][2]-.03 <= z and v['bounds']['max'][2]+.03 >= z-q['length_m']]
r.dump(out / 'probe_comparison.local.json', probes)
r.dump(out / 'native_aabb_candidates.local.json', nearby)
r.dump(out / 'scene_classes.local.json', dict(collections.Counter(v['class'] for v in scene)))
report = {
    'verdict': 'Stopped at mandatory precheck; continuous crossing not attempted/accepted',
    'native_exit': 0, 'diagnostic_stop': [v for m, v in pairs if m == 'P35RI_STOP'],
    'log_sha256': r.sha(log), 'observation_counts': dict(counts),
    'precheck_failures': precheck_failures,
    'all_collector_failures': result['failures'],
    'source_accepted_frozen_code_integrity': 'Passed', 'protected_files': len(after['files']),
    'staged_input_hashes': 'Passed', 'frozen_session_files': len(frozen),
    'retry_authorized': False, 'coordinator_staging_launch': False,
    'limits': ['Missing finish/camera/driving evidence follows intentional precheck stop, not independent proof of more defects',
        'Distance-only ray hits cannot identify the responsible consumer or prove wheel contact',
        'Object/material/Forest registration and basis checks do not establish full rendering or collision equivalence'],
}
r.dump(out / 'review.local.json', report)
p['status'] = 'Both starts consumed. Integrated exit0 but mandatory precheck stopped on two Akina finite-footprint rays. No retry/staging/start authorized; frozen review_stop01 retained.'
r.dump(r.PLAN, p)
notice = (
    '**P3.5R corrected integrated stopped (2026-11-27):** Both starts consumed. '
    'Integrated exit0, but P35RI_STOP at frame0: akina_outside and akina_unrotated_only '
    'distance-only rays hit z0 where static finite-plane geometry predicted misses. '
    'Other10rays matched; scene/material/Forest registration and source-basis comparisons '
    'have no reported mismatch. No driving/camera acceptance. review_stop01 freezes '
    'session/staged hashes; source/accepted/code/frozen/protected integrity verified. '
    'Cause remains under focused read-only investigation; do not infer object attribution, '
    'remove vegetation, modify frozen code/profile/build, or retry. No new start authorized. '
    'Prior eligible entries below are historical.\n\n'
)
for filename in ('AGENTS.md', 'CURRENT_STATUS.md', 'ROADMAP.md'):
    path = ROOT / filename
    raw = path.read_bytes()
    if filename == 'AGENTS.md':
        marker = b'## Non-negotiable rules\r\n'
        if marker not in raw:
            marker = b'## Non-negotiable rules\n'
        raw = raw.replace(marker, marker + notice.encode(), 1)
    else:
        raw = notice.encode() + raw
    path.write_bytes(raw)
print(json.dumps({k: report[k] for k in ('native_exit', 'observation_counts', 'precheck_failures', 'protected_files', 'frozen_session_files')}))
