"""Independent actual-contract protocol counterexamples; no native game actions."""
import copy, hashlib, json, math, sys
from pathlib import Path

ROOT=Path(r'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter')
sys.path.insert(0,str(ROOT/'tools'))
import p35i_collect as collector

CONTRACT=Path(r'D:\NotSoJapanToge_Geodata\p35i\release01\runtime_contract.json')
OUTPUT=Path(sys.argv[1])
if OUTPUT.exists():raise ValueError('Fresh independent output required')
c=json.loads(CONTRACT.read_text())
rows=[{'kind':'context','id':'world','mission':c['mission'],'forest_managers':1,'terrain_blocks':0}]
for o in c['objects']:
    r={'kind':'object','id':o['id'],'found':True,'class':o['class'],'transform':{}}
    for k in ('shapeName','collisionType'):
        if k in o:r[k]=o[k]
    for k in ('position','scale'):
        if k in o:r['transform'][k]=o[k]
    if 'expected_columns' in o:r['transform']['columns']=o['expected_columns']
    rows.append(r)
rows += [dict(r,kind='material',found=True) for r in c['materials']]
rows += [dict(r,kind='forest_type',found=True) for r in c['forest_types']]
for p in c['probes']:
    rows.append({'kind':'probe','id':p['id'],'start_m':p['start_m'],'length_m':p['length_m'],
                 'distance_m':p['start_m'][2]-p['height_m'] if p['expected_hit'] else p['length_m']})
for v in c['views']:
    rows.append({'kind':'camera','id':v['id'],'position_m':v['position_m'],'forward':v['forward'],
                 'quaternion':[-2**-.5,0,0,2**-.5],'source':'core_camera.finalCameraData','fov_deg':65,
                 'applied_frame':10,'readback_frame':15,'stable_frames':3})
v={'id':123,'jbeam':c['vehicle_model'],'partConfig':c['vehicle_configuration']}
rows += [{'kind':'vehicle','id':i,'vehicle':v} for i in ('initial','final')]
rows += [dict(q,kind='checkpoint',vehicle_id=123,elapsed_s=i+1) for i,q in enumerate(c['checkpoints'])]
rows += [{'kind':'traversal','id':'final','mission_changes':0,'vehicle_changes':0,'large_position_jumps':0}]

# Derive the engine separator from an actual retained record, not a handcrafted format.
old=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p34_terrain02\session_diagnostic01\runtime\beamng.log').read_text(errors='replace')
native=next(l for l in old.splitlines() if '|GELua.nsjtP34Terrain.P34|' in l and 'P34_OBSERVATION|' in l)
prefix=native.split('P34_OBSERVATION|')[0].replace('GELua.nsjtP34Terrain.P34',collector.PRODUCER)
def text(rr):
    return '\n'.join([prefix+'P35I_START_PASSED|{}']+[prefix+'P35I_OBSERVATION|'+json.dumps(r) for r in rr]+[prefix+'P35I_CAPTURE_COMPLETE|{}'])
def evaluate(rr):return collector.evaluate(text(rr),c,0,[{'path':str(i)} for i in range(4)])
checks={}
base=evaluate(rows)
checks['actual_engine_prefix_positive']=base['diagnostic_verdict']=='PassedWithinReadOnlyScope'
checks['distance_only_physics_not_full_acceptance']=base['full_acceptance']=='UnknownPendingHumanReview' and any('attribution' in s for s in base['unknowns'])
def mutated(kind,key,value):
    rr=copy.deepcopy(rows);next(r for r in rr if r['kind']==kind)[key]=value
    return evaluate(rr)['diagnostic_verdict']=='Failed'
checks['wrong_consumer_shape_rejected']=mutated('object','shapeName','/unexpected.dae')
checks['invalid_mandatory_ray_rejected']=mutated('probe','distance_m',None)
checks['narrow_camera_fov_rejected']=mutated('camera','fov_deg',30)
checks['same_frame_camera_rejected']=mutated('camera','readback_frame',10)
checks['unstable_camera_rejected']=mutated('camera','stable_frames',1)
checks['inconsistent_quaternion_forward_rejected']=mutated('camera','quaternion',[0,0,0,1])
rr=copy.deepcopy(rows);next(r for r in rr if r['kind']=='probe' and not next(q for q in c['probes'] if q['id']==r['id'])['expected_hit'])['distance_m']=1
checks['negative_collision_control_hit_rejected']=evaluate(rr)['diagnostic_verdict']=='Failed'
rr=copy.deepcopy(rows);next(r for r in rr if r['kind']=='object' and 'columns'in r['transform'])['transform']['columns']=[[1,0,0],[0,1,0],[0,0,1]]
checks['unretained_yaw_rejected']=evaluate(rr)['diagnostic_verdict']=='Failed'
rr=copy.deepcopy(rows);rr=[r for r in rr if not(r['kind']=='checkpoint' and r['id']==c['checkpoints'][3]['id'])]
checks['missing_traversal_checkpoint_rejected']=evaluate(rr)['diagnostic_verdict']=='Failed'
echo=text(rows).replace(collector.PRODUCER,'GELua.ui_console.exec')
checks['console_echo_cannot_satisfy_protocol']=collector.evaluate(echo,c,0,[])['diagnostic_verdict']=='Failed'
result={'verdict':'Passed' if all(checks.values()) else 'Failed','checks':checks,'actual_engine_prefix_repr':repr(prefix),
        'contract_sha256':hashlib.sha256(CONTRACT.read_bytes()).hexdigest(),'code_sha256':collector.sha(Path(collector.__file__)),
        'positive_failures':base['failures'],'scope':'Synthetic observations generated from actual immutable contract; no native runtime acceptance.'}
OUTPUT.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
print(json.dumps({k:v for k,v in result.items() if k!='positive_failures'}))
raise SystemExit(0 if result['verdict']=='Passed' else 1)
