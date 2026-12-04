"""Read-only native partial evidence review. Never stages, launches, or rewrites evidence."""
import collections, hashlib, json, math, re, sys
from pathlib import Path
REPO=Path(r'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter')
sys.path.insert(0,str(REPO/'tools'))
import p35r2_collect as collector
S=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p35r2_runtime01\session_integrated01')
P=Path(r'D:\NotSoJapanToge_Geodata\p35r2\protocol01')
OUT=Path(__file__).parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
text=(S/'runtime/beamng.log').read_text(encoding='utf8',errors='replace')
c=load(P/'contract.json');receipt=collector.validate_contract(c,P/'evidence_receipt.json')
pairs=collector.parse(text);obs=[r for m,r in pairs if m=='P35R2_OBSERVATION']
images=collector.screenshot_catalog(S/'screenshots',S/'screenshots.local.json')
result=collector.evaluate(text,c,load(S/'exit.local.json')['ExitCode'],images,P/'evidence_receipt.json')
frozen=load(S/'diagnostic_collection/result.json')
stop_index=next(i for i,(m,r) in enumerate(pairs) if m=='P35R2_STOP')
prefix=pairs[:stop_index]
vehicles=[(i,r) for i,(m,r) in enumerate(prefix) if m=='P35R2_OBSERVATION' and r.get('kind')=='vehicle']
initial=[(i,r) for i,r in vehicles if r.get('id')=='initial'];samples=[(i,r) for i,r in vehicles if r.get('id')=='sample']
errors=[];stats=[];distance=0;previous=None;identity=initial[0][1]['vehicle']['id']
for index,row in vehicles:
    v=row['vehicle'];pos=v['position'];elapsed=row['elapsed_s']
    if v['id']!=identity or v['jbeam']!=c['vehicle_model'] or v['partConfig'].lstrip('/')!=c['vehicle_configuration']:
        errors.append('Stock vehicle identity/configuration mismatch')
    if len(pos)!=3 or not all(math.isfinite(x) for x in pos) or not math.isfinite(elapsed):errors.append('Nonfinite position/time')
    if previous:
        dt=elapsed-previous[0];moved=math.dist(pos,previous[1]);distance+=moved
        if dt<0 or row['id']=='sample' and dt<=0 or moved>120*max(dt,0)+20:errors.append('Prefix time/jump heuristic mismatch')
        stats.append({'delta_time_s':dt,'distance_m':moved,'bound_m':120*max(dt,0)+20})
    previous=(elapsed,pos)
checkpoints=[(i,r) for i,(m,r) in enumerate(prefix) if m=='P35R2_OBSERVATION' and r.get('kind')=='checkpoint']
if [r['id'] for i,r in checkpoints]!=[r['id'] for r in c['checkpoints']]:errors.append('Ordered checkpoint coverage mismatch')
checkpoint_report=[];prior_time=-1
for (index,row),expected in zip(checkpoints,c['checkpoints']):
    near=[r for i,r in samples if i<index][-1]
    offset=math.dist(row['position_m'],expected['position_m'])
    if (row['vehicle_id']!=identity or row['elapsed_s']<=prior_time or offset>expected['radius_m']
      or row['elapsed_s']!=near['elapsed_s'] or math.dist(row['position_m'],near['vehicle']['position'])>1e-6):errors.append('Checkpoint not tied to preceding stock motion sample')
    checkpoint_report.append({'id':row['id'],'elapsed_s':row['elapsed_s'],'offset_from_target_m':offset,'radius_m':expected['radius_m'],'position_m':row['position_m']})
    prior_time=row['elapsed_s']
source_kinds=collections.Counter(r['kind'] for r in obs)
ray_failures=[];finite_failed,physics_failed,classifications=collector.check_rays(obs,c,ray_failures)
scene_failures=collector.scene_failures(text)
error_lines=[line for line in text.splitlines() if re.search(r'\|E\|',line)]
warn_lines=[line for line in text.splitlines() if re.search(r'\|W\|',line)]
report={
 'schema':'nsjt-p35r2-independent-native-partial-review/1','date':'2026-11-30',
 'review_scope':'Independent read-only replay and prefix calculation; no frozen module execution, log/profile modification, staging or game start',
 'inputs':{str(p):sha(p) for p in (S/'runtime/beamng.log',S/'exit.local.json',S/'diagnostic_collection/result.json',S/'collection.local.json',S/'screenshots.local.json',P/'contract.json',P/'evidence_receipt.json',REPO/'tools/p35r2_collect.py',REPO/'tools/p35r2_contract.py',Path(__file__))},
 'native_exit':load(S/'exit.local.json'),
 'replayed_complete_evaluation':{'diagnostic_verdict':result['diagnostic_verdict'],'failures':result['failures'],'same_failures_as_frozen':result['failures']==frozen['failures']},
 'source_world':result['source_world'],'source_observation_counts':dict(source_kinds),
 'finite_geometry':{'status':'PassedAutomatedEvidence' if not finite_failed else 'Failed','query_count':40},
 'physics_pattern':{'status':'PassedAutomatedEvidence' if not physics_failed else 'Failed','query_count':20,'classifications':classifications,'ray_failures':ray_failures},
 'context':next(r for r in obs if r['kind']=='context'),'precheck_records':[r for r in obs if r['kind']=='precheck'],
 'prefix_motion':{'status':'Retained prefix evidence matches bounded sampled-motion heuristic' if not errors else 'Failed','errors':errors,'vehicle_id':identity,
   'initial_records':len(initial),'samples_before_first_STOP':len(samples),'sampled_distance_sum_m':distance,
   'last_sample_elapsed_s':samples[-1][1]['elapsed_s'],'maximum_sample_gap_s':max(r['delta_time_s'] for r in stats),
   'maximum_sample_displacement_m':max(r['distance_m'] for r in stats),'minimum_jump_guard_margin_m':min(r['bound_m']-r['distance_m'] for r in stats),
   'checkpoint_records':checkpoint_report,'first_STOP':pairs[stop_index][1],
   'stop_records':[r for m,r in pairs if m=='P35R2_STOP'],
   'acceptance':'Not a completed traversal protocol or human driving/contact acceptance; no final vehicle/summary/camera evidence; crash location/cause not inferred'},
 'native_scene_health':{'recognized_import_scene_failures':scene_failures,'error_lines':len(error_lines),'warning_lines':len(warn_lines),
   'D3D12MA_unfreed_allocation_records':sum('UNFREED ALLOCATION' in x for x in error_lines),
   'other_error_lines':[x for x in error_lines if 'UNFREED ALLOCATION' not in x],
   'unique_warning_messages':sorted(set(re.sub(r'^.*?\|W\|','',x) for x in warn_lines))},
 'capture':{'retained_screenshot_files':len(images),'native_associated_view_images':len(result['image_associations']),
   'planned_cameras':source_kinds.get('camera',0),'capture_complete_markers':sum(m=='P35R2_CAPTURE_COMPLETE' for m,r in pairs)},
 'verdict':'Partial prechecks independently verified; full protocol Failed as designed after reset. Do not override or launder frozen failure.',
 'limits':['Neither finite rays nor physics-query behavior identify wheel-contact material or exact friction.',
   'Native Forest count and six witnesses do not enumerate/render-accept every placement.',
   'Motion is sampled and heuristic, not exhaustive continuous wheel support; a crash and reset were reported.',
   'No planned views/final summary, so planar visual acceptance remains Unknown; planar wheel contact not tested.',
   'Shutdown allocation logs alone do not demonstrate a memory leak; scene octree self-repair is retained without causal attribution.',
   'Integrity/protected/source checks delegated to coordinator; this review does not write approval or modify consumed budgets.']}
(OUT/'result.json').write_text(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+'\n',encoding='utf8')
print(json.dumps({k:report[k] for k in ('verdict','source_world','finite_geometry','capture')},indent=2))
print(json.dumps(report['prefix_motion'],indent=2));print('Report:',OUT/'result.json')
