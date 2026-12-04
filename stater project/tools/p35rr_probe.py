"""Bounded ray comparison for the unchanged stopped world; no engine execution."""
from pathlib import Path
import hashlib
import json
import math
import re

import p35ri_collect as prior

SCHEMA = 'nsjt-p35rr-ray-comparison/1'
PRODUCER = 'GELua.nsjtP35RRays.P35RR'
METHODS = ('physics', 'game_collision', 'game_render')
PACKAGE_SHA = '73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d'
SOURCE_CONTRACT_SHA = '6defe13efcdd07bbc6451a94530b13fd770c62b10c4ca618b086ac8caf0f1b69'
SOURCE = Path(r'D:\NotSoJapanToge_Geodata\p35r\integrated01\diagnostic_contract.json')
OUT = Path(r'D:\NotSoJapanToge_Geodata\p35r\ray_comparison01')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def make_contract():
    if sha(SOURCE) != SOURCE_CONTRACT_SHA:
        raise ValueError('Frozen source contract changed')
    source = prior.load(SOURCE)
    prior.validate_contract(source)
    targets = {q['target'] for q in source['probes'] if q['expected_hit']}
    objects = [o for o in source['objects'] if o['id'] in targets]
    if len(objects) != 3:
        raise ValueError('Exactly two planes and the existing positive control required')
    queries = []
    for q in source['probes']:
        queries.append({'id': q['id'], 'start_m': q['start_m'],
            'end_m': [q['start_m'][0], q['start_m'][1], q['start_m'][2]-q['length_m']],
            'role': 'Previous native probe, unchanged', 'static_expected_hit': q['expected_hit']})
    elevated = next(q for q in source['probes'] if q['id'] == 'akagi_inside')['start_m'][2]
    for name, x, y, z in (
        ('zero_far_a', 10000, -10000, 5), ('zero_far_b', -20000, -20000, 5),
        ('elevated_far', 10000, -10000, elevated),
        ('zero_above_only', 10000, -10000, 15), ('zero_below_only', 10000, -10000, -5),
    ):
        queries.append({'id': name, 'start_m': [x,y,z], 'end_m': [x,y,z-10],
            'role': 'New discriminating control; native result not assumed'})
    for name in ('akina_outside', 'akina_unrotated_only', 'zero_far_a'):
        q = next(q for q in queries if q['id'] == name)
        queries.append({'id': name+'_reverse', 'start_m': q['end_m'], 'end_m': q['start_m'],
            'role': 'Reverse ray; sidedness/native result not assumed'})
    result = {'schema': SCHEMA, 'mission': prior.MISSION, 'package_sha256': PACKAGE_SHA,
        'source_contract_sha256': SOURCE_CONTRACT_SHA, 'methods': list(METHODS),
        'objects': objects, 'queries': queries,
        'limits': ['Gameengine ray and physics ray are different observations, not interchangeable acceptance',
            'No hit-object field assumed; only available scalar fields, point and normal retained',
            'No driving, editor, camera or collision mutations; no friction/contact acceptance']}
    validate(result)
    return result


def validate(c):
    if (c.get('schema') != SCHEMA or c.get('mission') != prior.MISSION
            or c.get('package_sha256') != PACKAGE_SHA or c.get('source_contract_sha256') != SOURCE_CONTRACT_SHA
            or c.get('methods') != list(METHODS)):
        raise ValueError('Exact comparison contract required')
    if len(c.get('objects', [])) != 3 or len({o['id'] for o in c['objects']}) != 3:
        raise ValueError('Exactly three distinct native consumers required')
    for o in c['objects']:
        if o['class'] != 'TSStatic' or o.get('collisionType') != 'Visible Mesh Final':
            raise ValueError('Preserved colliding TSStatic required')
        if 'rotationMatrix' in o:
            prior.expected_basis(o)
    if len(c.get('queries', [])) != 20 or len({q['id'] for q in c['queries']}) != 20:
        raise ValueError('Exactly twenty distinct finite queries required')
    for q in c['queries']:
        if not prior.vector(q.get('start_m')) or not prior.vector(q.get('end_m')):
            raise ValueError('Finite ray endpoints required')
        if abs(math.dist(q['start_m'], q['end_m'])-10) > 1e-9:
            raise ValueError('Exact bounded ten-metre query required')
    by_id = {q['id']: q for q in c['queries']}
    for name in ('zero_far_a', 'zero_far_b'):
        q = by_id.get(name, {})
        if not q or q['start_m'][2] != 5 or q['end_m'][2] != -5:
            raise ValueError('Negative controls must cross z0')


def parse(text):
    pattern = re.compile(r'^\s*\d+(?:\.\d+)?\|[DIWE]\|'+re.escape(PRODUCER)+r'\|\s*(P35RR_[A-Z_]+)\|(.*)$')
    return [(m[1], json.loads(m[2])) for line in text.splitlines() if (m := pattern.fullmatch(line))]


def evaluate(text, c, native_exit):
    validate(c)
    pairs = parse(text)
    failures = []
    if native_exit != 0:
        failures.append('Native exit nonzero/unknown')
    if not pairs or pairs[0][0] != 'P35RR_BEGIN' or pairs[-1][0] != 'P35RR_CAPTURE_COMPLETE':
        failures.append('Incomplete or out-of-order capture')
    if sum(m == 'P35RR_BEGIN' for m,_ in pairs) != 1 or sum(m == 'P35RR_CAPTURE_COMPLETE' for m,_ in pairs) != 1:
        failures.append('Capture must be single-use')
    begins=[row for marker,row in pairs if marker=='P35RR_BEGIN']
    finishes=[row for marker,row in pairs if marker=='P35RR_CAPTURE_COMPLETE']
    if begins and (begins[0].get('schema')!=SCHEMA or begins[0].get('read_only') is not True):
        failures.append('Wrong capture schema/read-only declaration')
    if finishes and (finishes[0].get('queries')!=20 or finishes[0].get('methods')!=3):
        failures.append('Wrong capture completion counts')
    if any(m not in ('P35RR_BEGIN','P35RR_OBSERVATION','P35RR_CAPTURE_COMPLETE') for m,_ in pairs):
        failures.append('Logger stopped or emitted unknown marker')
    observations = [r for m,r in pairs if m == 'P35RR_OBSERVATION']
    contexts = [r for r in observations if r.get('kind') == 'context']
    if len(contexts) != 1 or contexts[0].get('mission') != c['mission'] or contexts[0].get('forest_managers') != 1 or contexts[0].get('terrain_blocks') != 0:
        failures.append('Wrong context/world ownership')
    if any(r.get('kind') not in ('context','object','ray') for r in observations):
        failures.append('Unexpected observation kind')
    objects = [r for r in observations if r.get('kind') == 'object']
    if len(objects) != 3 or {r.get('id') for r in objects} != {o['id'] for o in c['objects']}:
        failures.append('Missing/duplicate consumers')
    actual = {r.get('id'): r for r in objects}
    for o in c['objects']:
        a = actual.get(o['id'], {})
        if (a.get('found') is not True or a.get('class') != o['class']
                or a.get('shapeName') != o['shapeName'] or a.get('collisionType') != o['collisionType']
                or not prior.close(a.get('position_m'), o['position'], .03)
                or not prior.close(a.get('scale'), o['scale'], .003)):
            failures.append('Consumer identity/placement mismatch: '+o['id'])
        if 'rotationMatrix' in o:
            expected = prior.expected_basis(o)
            cols = a.get('columns', [])
            if len(cols) != 3 or not all(prior.close(cols[i],expected[i],2e-5) for i in range(3)):
                failures.append('Consumer source basis mismatch: '+o['id'])
    rays = [r for r in observations if r.get('kind') == 'ray']
    expected = [(q['id'], method) for q in c['queries'] for method in METHODS]
    if [(r.get('id'),r.get('method')) for r in rays] != expected:
        failures.append('Missing/duplicate/out-of-order ray observations')
    queries = {q['id']: q for q in c['queries']}
    for a in rays:
        q = queries.get(a.get('id'))
        if q is None or not prior.close(a.get('start_m'),q['start_m'],1e-8) or not prior.close(a.get('end_m'),q['end_m'],1e-8):
            failures.append('Changed ray endpoints'); continue
        if a.get('status') != 'Observed' or type(a.get('hit')) is not bool:
            failures.append('Native ray unavailable: '+str(a.get('id'))+'/'+str(a.get('method'))); continue
        if a.get('method') == 'physics':
            d = a.get('distance_m')
            if not prior.finite(d) or not 0 <= d <= 10.001 or a['hit'] != (d < 9.999):
                failures.append('Invalid physics distance/hit')
        elif a['hit']:
            if not prior.vector(a.get('point_m')) or not prior.vector(a.get('normal')):
                failures.append('Invalid gameengine point/normal')
            else:
                point=a['point_m'];start=q['start_m'];end=q['end_m']
                direction=[(b-a)/10 for a,b in zip(start,end)]
                along=sum((x-a)*d for x,a,d in zip(point,start,direction))
                residual=math.dist(point,[a+along*d for a,d in zip(start,direction)])
                if not -.03<=along<=10.03 or residual>.03:
                    failures.append('Gameengine hit lies outside bounded query')
    return {'collection_status': 'Complete', 'protocol_verdict': 'Failed' if failures else 'PassedReadOnlyCapture',
        'cause_verdict': 'Unknown pending comparison review', 'driving_acceptance': 'Not tested',
        'failures': failures, 'observations': observations}


if __name__ == '__main__':
    if OUT.exists():
        raise ValueError('Preserve existing preparation')
    contract = make_contract()
    OUT.mkdir(parents=True)
    (OUT/'contract.json').write_text(json.dumps(contract,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    print(json.dumps({'queries':len(contract['queries']),'methods':len(METHODS),'contract':str(OUT/'contract.json'),'sha256':sha(OUT/'contract.json')}))
