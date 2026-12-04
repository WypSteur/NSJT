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

import p35r2_contract as evidence

SCHEMA = 'nsjt-p35r2-integrated-contract/1'
PRODUCER = 'GELua.nsjtP35R2Integrated.P35R2'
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


def validate_contract(c, receipt_path=None):
    return evidence.validate_contract(c,receipt_path)


def scene_failures(text):
    return [{'kind':'native_scene_or_import_failure','line':line} for line in text.splitlines() if re.search(r'Shape with invalid detail levels:|Unable to deserialize file .*items\.level\.json|NoMesh|unable to load shape|failed.*(?:COLLADA|XML)',line,re.I)]


source_native_columns=evidence.source_columns
expected_basis=evidence.expected_basis


def parse(text):
    pattern = re.compile(r'^\s*\d+(?:\.\d+)?\|[DIWE]\|'+re.escape(PRODUCER)+r'\|\s*(P35R2_[A-Z_]+)\|(.*)$')
    result = []
    for line in text.splitlines():
        m = pattern.fullmatch(line)
        if m:
            result.append((m[1], json.loads(m[2])))
    return result


def check_rays(observations,c,failures):
    rays=[r for r in observations if r.get('kind')=='ray']
    sequence=[(r.get('id'),r.get('method')) for r in rays]
    wanted=[(q['id'],m) for q in c['ray_queries'] for m in c['ray_methods']]
    finite_failed=physics_failed=sequence!=wanted
    if sequence!=wanted:failures.append('Missing/duplicate/out-of-order exact twenty-query three-method controls')
    queries={q['id']:q for q in c['ray_queries']}
    finite_expected={e['id']:e for e in c['finite_expectations']}
    physics_expected={e['id']:e for e in c['physics_expectations']}
    classifications=[]
    for row in rays:
        q=queries.get(row.get('id'));method=row.get('method')
        if not q or method not in c['ray_methods']:
            failures.append('Unexpected ray identity/method');finite_failed=physics_failed=True;continue
        expected=physics_expected[q['id']] if method=='physics' else finite_expected[q['id']]
        error=evidence.ray_failure(row,q,expected,method,True)
        if method=='physics' and (row.get('expected_classification')!=expected['classification'] or row.get('classification')!=expected['classification'] or row.get('matched') is not True):
            error=error or 'Changed/unmatched evidence-derived physics disposition label'
        if error:
            failures.append(q['id']+'/'+method+': '+error)
            if method=='physics':physics_failed=True
            else:finite_failed=True
        if method=='physics':
            classifications.append({'id':q['id'],'classification':expected['classification'] if not error else 'Unknown',
              'observed_distance_m':row.get('distance_m'),'matched_frozen_behavior':not bool(error),
              'wheel_support':'Unknown; distance-derived query result only'})
    return finite_failed,physics_failed,classifications


def associated_images(observations,c,cameras,screenshots,failures):
    records=[r for r in observations if r.get('kind')=='camera_image']
    wanted={v['id'] for v in c['views']}
    if len(records)!=4 or {r.get('id') for r in records}!=wanted:failures.append('Four unique camera-image associations required')
    paths=set();jobs=set();matched=[]
    def normalize(value):
        if not isinstance(value,str):return None
        value=value.replace('\\','/').lstrip('/')
        if not value.startswith('screenshots/') or any(p in ('..','.') for p in value.split('/')):return None
        return value
    catalog={normalize(s.get('virtual_path',s.get('relative_path'))):s for s in screenshots}
    for r in records:
        path=normalize(r.get('path'));job=r.get('job_id');native=cameras.get(r.get('id'),{});image=catalog.get(path)
        ready=r.get('ready_frame');saved=r.get('saved_frame');camera=r.get('camera',{})
        if (not path or path in paths or not isinstance(job,(str,int)) or isinstance(job,bool) or job in jobs
          or r.get('phase')!='done' or r.get('result')!=0 or r.get('source')!='screenshot.getScreenshotJobsSnapshotJson/onScreenshotAllDone'
          or type(ready) is not int or type(saved) is not int or saved<=ready or ready<native.get('readback_frame',10**12)
          or not close(camera.get('position_m'),native.get('position_m',[]),.1) or not close(camera.get('forward'),native.get('forward',[]),.003)
          or not finite(camera.get('fov_deg')) or not finite(native.get('fov_deg')) or abs(camera['fov_deg']-native['fov_deg'])>.05
          or not image or type(r.get('bytes')) is not int or r['bytes']<=0 or image.get('bytes')!=r['bytes']
          or not isinstance(image.get('sha256'),str) or len(image['sha256'])!=64):
            failures.append('Camera image path/job/frame/effective-pose/file mismatch: '+str(r.get('id')))
        else:matched.append({'view_id':r['id'],'virtual_path':path,'path':image.get('path'),'sha256':image['sha256'],'bytes':image['bytes']})
        paths.add(path);jobs.add(job if isinstance(job,(str,int)) else None)
    return matched


def image_marker_sequence(pairs,c,failures):
    for marker in ('P35R2_VIEW_READY','P35R2_IMAGE_RECORDED'):
        rows=[row for name,row in pairs if name==marker]
        if [r.get('id') for r in rows]!=[v['id'] for v in c['views']]:failures.append('Missing/duplicate/out-of-order '+marker)
    previous=-1
    for view in c['views']:
        identity=view['id']
        positions={}
        for key,predicate in (
          ('camera',lambda m,r:m=='P35R2_OBSERVATION' and r.get('kind')=='camera'),
          ('ready',lambda m,r:m=='P35R2_VIEW_READY'),
          ('image',lambda m,r:m=='P35R2_OBSERVATION' and r.get('kind')=='camera_image'),
          ('saved',lambda m,r:m=='P35R2_IMAGE_RECORDED')):
            matches=[(i,r) for i,(m,r) in enumerate(pairs) if predicate(m,r) and r.get('id')==identity]
            if len(matches)==1:positions[key]=matches[0]
        if len(positions)!=4 or not previous<positions.get('camera',(-1,))[0]<positions.get('ready',(-1,))[0]<positions.get('image',(-1,))[0]<positions.get('saved',(-1,))[0]:
            failures.append('Delayed camera/ready/image/save ordering mismatch: '+identity)
        elif positions['saved'][1].get('path')!=positions['image'][1].get('path'):
            failures.append('Image saved marker/path mismatch: '+identity)
        if 'saved' in positions:previous=positions['saved'][0]
    returns=[i for i,(m,r) in enumerate(pairs) if m=='P35R2_OBSERVATION' and r.get('kind')=='camera_return']
    if len(returns)!=1 or returns[0]<=previous:failures.append('Camera restored before all image saves or return missing')


def motion_evidence(pairs,c,failures):
    """Recheck retained motion; the jump bound is a heuristic, not contact proof."""
    indexed=[(i,r) for i,(m,r) in enumerate(pairs) if m=='P35R2_OBSERVATION']
    vehicles=[(i,r) for i,r in indexed if r.get('kind')=='vehicle']
    initial=[p for p in vehicles if p[1].get('id')=='initial']
    final=[p for p in vehicles if p[1].get('id')=='final']
    samples=[p for p in vehicles if p[1].get('id')=='sample']
    if len(initial)!=1 or len(final)!=1 or len(samples)<2:
        failures.append('Initial/final and meaningful retained vehicle samples required');return
    first,last=initial[0],final[0]
    identity=first[1].get('vehicle',{}).get('id')
    if type(identity) is not int or identity<=0 or not first[0]<samples[0][0]<=samples[-1][0]<last[0]:
        failures.append('Vehicle motion record identity/order invalid')
    previous=None;distance_total=0
    for index,row in vehicles:
        vehicle=row.get('vehicle',{});position=vehicle.get('position');elapsed=row.get('elapsed_s')
        if (vehicle.get('id')!=identity or vehicle.get('jbeam')!=c['vehicle_model']
          or str(vehicle.get('partConfig','')).lstrip('/')!=c['vehicle_configuration']
          or not vector(position) or not finite(elapsed) or elapsed<0):
            failures.append('Vehicle motion position/time/stock identity invalid');continue
        if previous:
            dt=elapsed-previous[0];moved=math.dist(position,previous[1])
            if dt<0 or row.get('id')=='sample' and dt<=0 or moved>120*max(dt,0)+20:
                failures.append('Vehicle motion time/order or position-jump guard failed')
            distance_total+=moved
        previous=(elapsed,position)
    if distance_total<=1:failures.append('No meaningful vehicle motion retained')
    for row,expected in ((first[1],c['checkpoints'][0]),(last[1],c['checkpoints'][-1])):
        position=row.get('vehicle',{}).get('position')
        if not vector(position) or math.dist(position,expected['position_m'])>expected['radius_m']:
            failures.append('Initial/final vehicle outside original route parking')
    checkpoints=[(i,r) for i,r in indexed if r.get('kind')=='checkpoint']
    for index,row in checkpoints:
        prior=[s for s in samples if s[0]<index]
        if not prior:
            failures.append('Checkpoint has no preceding retained vehicle sample');continue
        sample=prior[-1][1]
        if (row.get('vehicle_id')!=sample.get('vehicle',{}).get('id')
          or not finite(row.get('elapsed_s')) or not finite(sample.get('elapsed_s'))
          or abs(row['elapsed_s']-sample['elapsed_s'])>1e-8
          or not close(row.get('position_m'),sample.get('vehicle',{}).get('position',[]),1e-6)):
            failures.append('Checkpoint differs from its preceding vehicle sample')
    camera_indices=[i for i,r in indexed if r.get('kind')=='camera']
    if not checkpoints or not camera_indices or min(camera_indices)<=max(i for i,_ in checkpoints):
        failures.append('Camera views must follow complete ordered arrival evidence')
    returns=[i for i,r in indexed if r.get('kind')=='camera_return']
    traversals=[(i,r) for i,r in indexed if r.get('kind')=='traversal']
    if (len(returns)!=1 or not returns[0]<last[0] or len(traversals)!=1 or traversals[0][0]<=last[0]
      or not finite(traversals[0][1].get('elapsed_s')) or traversals[0][1]['elapsed_s']!=last[1].get('elapsed_s')):
        failures.append('Final vehicle/traversal evidence must follow camera restore with identical time')


def evaluate(text, contract, native_exit, screenshots, receipt_path=None):
    receipt=validate_contract(contract,receipt_path)
    pairs = parse(text)
    observations = [r for marker, r in pairs if marker == 'P35R2_OBSERVATION']
    failures, unknowns = [], []
    known_markers={'P35R2_OBSERVATION','P35R2_START_PASSED','P35R2_CAPTURE_COMPLETE','P35R2_STOP','P35R2_VIEW_READY','P35R2_IMAGE_RECORDED','P35R2_PROGRESS'}
    if any(marker not in known_markers for marker,_ in pairs):failures.append('Unexpected diagnostic marker')
    allowed = {'context', 'object', 'material', 'forest_type', 'forest_witness', 'ray', 'precheck', 'camera', 'camera_image', 'vehicle', 'checkpoint', 'traversal', 'camera_return'}
    if any(not isinstance(r, dict) or r.get('kind') not in allowed for r in observations):
        raise ValueError('Unknown observation kind')
    if type(native_exit) is not int or native_exit != 0:
        failures.append('Native exit nonzero: '+str(native_exit))
    if sum(m == 'P35R2_START_PASSED' for m, _ in pairs) != 1 or sum(m == 'P35R2_CAPTURE_COMPLETE' for m, _ in pairs) != 1:
        failures.append('Incomplete or duplicated start/finish protocol')
    if any(m == 'P35R2_STOP' for m, _ in pairs):
        failures.append('Native logger refused/stopped')
    starts=[i for i,(m,_) in enumerate(pairs) if m=='P35R2_START_PASSED']
    finishes=[i for i,(m,_) in enumerate(pairs) if m=='P35R2_CAPTURE_COMPLETE']
    if starts and finishes and (starts[0]>=finishes[0] or finishes[0]!=len(pairs)-1):
        failures.append('Invalid start/finish diagnostic order')
    if starts and any(i<starts[0] and r.get('kind') in ('camera','camera_image','checkpoint','traversal') for i,(m,r) in enumerate(pairs) if m=='P35R2_OBSERVATION'):
        failures.append('Traversal/view evidence precedes successful precheck')
    if starts:
        for i,(marker,row) in enumerate(pairs):
            if marker!='P35R2_OBSERVATION':continue
            if row.get('kind') in ('context','object','material','forest_type','forest_witness','ray','precheck') and i>=starts[0]:
                failures.append('Required source/ray/precheck evidence follows start')
            if row.get('kind')=='vehicle' and ((row.get('id')=='initial')!=(i<starts[0])):
                failures.append('Initial/sample/final vehicle evidence outside start order')
    def rows(kind, expected=None):
        found = [r for r in observations if r.get('kind') == kind]
        if expected is not None:
            ids = [r.get('id') for r in found]
            if set(ids) != set(expected) or len(ids) != len(set(ids)):
                failures.append('Missing/unexpected/duplicate '+kind+' evidence')
        return {r.get('id'): r for r in found}
    before_source=len(failures)
    context = rows('context', ['world']).get('world', {})
    if context.get('mission') != MISSION or context.get('forest_managers') != 1 or context.get('terrain_blocks') != 0 or context.get('ground_planes')!=0:
        failures.append('Wrong mission/world ownership')
    if context.get('native_forest_placement_count')!=contract['static_forest_placements']:
        failures.append('Native Forest placement count mismatch/unavailable')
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
            expected=expected_basis(c)
            if not (len(cols) == 3 and all(close(cols[i], expected[i], 2e-5) for i in range(3))):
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
    witnesses=rows('forest_witness',[r['id'] for r in contract['forest_witnesses']])
    for c in contract['forest_witnesses']:
        a=witnesses.get(c['id'],{})
        if a.get('found') is not True or a.get('matches')!=1 or a.get('canonical_type')!=c['canonical_type'] or a.get('shapeFile')!=c['shapeFile'] or not close(a.get('position_m'),c['position_m'],.002) or not finite(a.get('scale')) or abs(a['scale']-c['scale'])>2e-5:
            failures.append('Native Forest identity/position/scale mismatch: '+c['id']);continue
        cols=a.get('columns',[]);expected=source_native_columns(c['source_rotationMatrix'],c['stage_yaw_degrees'])
        if not isinstance(cols,list) or len(cols)!=3 or not all(close(cols[i],expected[i],2e-5) for i in range(3)):
            failures.append('Native Forest orientation mismatch: '+c['id'])
    source_failed=len(failures)>before_source
    finite_failed,physics_failed,ray_classifications=check_rays(observations,contract,failures)
    groups=rows('precheck',contract['precheck_groups'])
    for group in contract['precheck_groups']:
        row=groups.get(group,{})
        if row.get('status')!='Passed' or row.get('passed') is not True:failures.append('Native precheck group not Passed: '+group)
    if starts:
        for i,(marker,row) in enumerate(pairs):
            if marker=='P35R2_OBSERVATION' and row.get('kind')=='precheck' and i>=starts[0]:failures.append('Precheck group follows start')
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
    camera_returns=rows('camera_return',['vehicle'])
    returned=camera_returns.get('vehicle',{})
    camera_indices=[i for i,(m,r) in enumerate(pairs) if m=='P35R2_OBSERVATION' and r.get('kind')=='camera']
    return_indices=[i for i,(m,r) in enumerate(pairs) if m=='P35R2_OBSERVATION' and r.get('kind')=='camera_return']
    if returned.get('action')!='Camera only; no vehicle placement' or not camera_indices or not return_indices or return_indices[0]<=max(camera_indices):
        failures.append('Camera return after all four views not established')
    checkpoint_rows = [r for r in observations if r.get('kind') == 'checkpoint']
    if [r.get('id') for r in checkpoint_rows] != [r['id'] for r in contract['checkpoints']]:
        failures.append('Ordered traversal checkpoints incomplete')
    vehicles = [r for r in observations if r.get('kind') == 'vehicle']
    if any(r.get('id') not in ('initial','final','sample') for r in vehicles) or sum(r.get('id')=='initial' for r in vehicles)!=1 or sum(r.get('id')=='final' for r in vehicles)!=1:
        failures.append('Initial/final vehicle records missing/duplicated/unexpected')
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
    if traversal.get('vehicle_resets')!=0:failures.append('Vehicle reset guard failed/unavailable')
    if traversal.get('checkpoints')!=len(contract['checkpoints']) or not finite(traversal.get('elapsed_s')) or traversal['elapsed_s']<=0:
        failures.append('Traversal checkpoint/time summary unavailable')
    motion_evidence(pairs,contract,failures)
    image_associations=associated_images(observations,contract,cameras,screenshots,failures)
    image_marker_sequence(pairs,contract,failures)
    unknowns.extend(['Human visual interpretation and exact screenshot/view association require review',
        'Wheel support, junction traversal and driving quality require human report',
        'Exact friction and terrain API equivalence unverified; six Forest bases sampled, not every instance',
        'Off-diagonal matrix columns checked against mathematical yaw; geometric/visual review remains necessary'])
    health = scene_failures(text)
    if health:
        failures.extend('Engine scene failure: '+str(x) for x in health)
    return {'collection_status': 'Complete', 'native_exit': native_exit,
        'diagnostic_verdict': 'Failed' if failures else 'PassedAutomatedEvidence',
        'full_acceptance': 'Failed' if failures else 'UnknownPendingHumanReview',
        'failures': failures, 'unknowns': unknowns, 'orientation_conventions': orientation,
        'source_world':{'status':'Failed' if source_failed else 'PassedAutomatedEvidence'},
        'finite_geometry':{'status':'Failed' if finite_failed else 'PassedAutomatedEvidence','wheel_contact':'Not tested'},
        'physics_pattern':{'status':'Failed' if physics_failed else 'PassedAutomatedEvidence','classifications':ray_classifications,
          'observed_z0_query_ids':receipt['observed_z0_query_ids'],'cause':'Unknown; bounded query behavior only'},
        'continuous_traversal':{'status':'Failed' if failures else 'UnknownPendingHumanReview'},
        'planar_visual':'UnknownPendingHumanReview','planar_wheel_contact':'Not tested','exact_physical_equivalence':'Unknown',
        'observations': observations, 'screenshot_files': screenshots,'image_associations':image_associations}


def screenshot_catalog(root,manifest=None):
    root=Path(root).resolve();rows=[]
    if manifest:
        data=load(manifest);data=data.get('files',[]) if isinstance(data,dict) else data
        if not isinstance(data,list):raise ValueError('Structured screenshot manifest required')
        for row in data:
            path=Path(row['path']).resolve()
            if not path.is_relative_to(root) or not path.is_file():raise ValueError('Screenshot copy must remain inside evidence root')
            digest=sha(path);size=path.stat().st_size
            if row.get('sha256')!=digest or row.get('bytes')!=size:raise ValueError('Screenshot manifest/file hash mismatch')
            rows.append(dict(row,path=str(path),sha256=digest,bytes=size))
    else:
        for path in sorted(root.rglob('*')):
            if path.is_file() and path.suffix.lower() in ('.png','.jpg','.jpeg'):
                rows.append({'path':str(path),'virtual_path':'screenshots/'+path.relative_to(root).as_posix(),'sha256':sha(path),'bytes':path.stat().st_size})
    return rows


def collect(log, exit_path, contract_path, screenshot_root, output, receipt_path=None, screenshot_manifest=None):
    out = Path(output)
    if out.exists():
        raise ValueError('New output directory required; historical evidence never overwritten')
    out.mkdir(parents=True)
    try:
        exit_record = load(exit_path)
        code = exit_record if type(exit_record) is int else next((exit_record[k] for k in ('ExitCode', 'exit_code', 'exitCode', 'exitcode') if k in exit_record), None)
        if type(code) is not int:
            raise ValueError('Actual integer exit code missing')
        images=screenshot_catalog(screenshot_root,screenshot_manifest)
        result = evaluate(Path(log).read_text(encoding='utf-8', errors='replace'), load(contract_path), code, images,receipt_path)
        input_paths=[Path(log),Path(exit_path),Path(contract_path),Path(receipt_path or evidence.OUT/'evidence_receipt.json')]
        if screenshot_manifest:input_paths.append(Path(screenshot_manifest))
        result['inputs'] = {str(p): sha(p) for p in input_paths}
    except Exception as e:
        result = {'collection_status': 'Error', 'diagnostic_verdict': 'Unknown', 'full_acceptance': 'Unknown', 'error': type(e).__name__+': '+str(e)}
    (out/'result.json').write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False)+'\n', encoding='utf-8')
    return result


if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('command', choices=['collect'])
    for key in ('log', 'exit', 'contract', 'screenshot-root', 'output'):
        a.add_argument('--'+key, required=True)
    a.add_argument('--evidence-receipt',required=True);a.add_argument('--screenshot-manifest')
    n = a.parse_args(); r = collect(n.log, n.exit, n.contract, n.screenshot_root, n.output,n.evidence_receipt,n.screenshot_manifest)
    print(json.dumps({k: r[k] for k in ('collection_status', 'diagnostic_verdict', 'full_acceptance')}))
    sys.exit(2 if r['collection_status'] == 'Error' else 1 if r['diagnostic_verdict'] == 'Failed' else 0)


