"""Freeze successful read-only native comparison; no contact/cause promotion."""
from pathlib import Path
import json
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import p35rr_runtime as r

p=r.load(r.PLAN);r.scope(p)
if any(p['authorization'].values()) or any(p['launch_budget'].values()):
    raise ValueError('Both starts must be consumed')
s=Path(p['sessions']['Observation'])
closure=r.load(s/'closure.local.json');collection=r.load(s/'collection.local.json')
if (closure.get('ExitCode')!=0 or not closure.get('Launched') or not closure.get('Staged')
        or closure.get('Failure') or closure.get('CollectionErrors') or closure.get('TestFailures')
        or collection.get('native_exit_code')!=0 or collection.get('test_failures')):
    raise ValueError('Observation did not close/collect cleanly')
launch=r.load(s/'launch.local.json')
if launch['Executable']!=p['executable'] or launch['WorkingDirectory']!=p['cwd'] or launch['Args']!=p['argv']:
    raise ValueError('Native launch context differs')
for name in ('discovery_before.local.json','discovery_after.local.json'):
    r.base.validate_discovery(r.load(s/name))
log=s/'runtime/beamng.log';text=r.base.read_runtime_log(log)
if r.base.evaluate_log(text,'Integrated',p['effective_userpath']):raise ValueError('Native context/scene failure')
if r.sha(log)!=r.sha(Path(p['effective_userpath'])/'beamng.log'):raise ValueError('Current native log changed')
before=r.load(s/'protected_before.local.json');after=r.load(s/'protected_after.local.json')
r.base.assert_protected(r.load(p['reviews']['Bootstrap']['protected_snapshot']),before,p['allowed_identical_byte_ini'])
r.base.assert_protected(before,after,p['allowed_identical_byte_ini'])
r.base.assert_protected(after,r.base.protected_snapshot(r.load(p['discovery'])),p['allowed_identical_byte_ini'])
for key in ('package','logger','contract'):
    if r.sha(p[key]['destination'])!=p[key]['sha256']:raise ValueError('Staged input changed')
mods=Path(p['effective_userpath'])/'mods'
if {f.name for f in mods.iterdir()}!={'db.json','not_so_japan_toge.zip'} or len(r.load(mods/'db.json').get('mods',{}))!=1:
    raise ValueError('Unexpected active packages')
c=r.load(r.CONTRACT);evaluated=r.probe.evaluate(text,c,0)
stored=r.load(s/'ray_comparison.local.json')
if evaluated!=stored or evaluated['protocol_verdict']!='PassedReadOnlyCapture' or evaluated['failures']:
    raise ValueError('Diagnostic replay mismatch/failure')
out=r.EVIDENCE/'review_observation01'
if out.exists():raise ValueError('Preserve recorded review')
out.mkdir()
frozen=r.base.fingerprints([f for f in s.rglob('*') if f.is_file()])
r.dump(out/'frozen_session.local.json',frozen)
r.dump(out/'frozen_staged_inputs.local.json',r.base.fingerprints([Path(p[k]['destination']) for k in ('package','logger','contract')]))
rows=[v for v in evaluated['observations'] if v['kind']=='ray']
by_id={}
for row in rows:by_id.setdefault(row['id'],{})[row['method']]=row
comparison=[]
for q in c['queries']:
    methods=by_id[q['id']]
    comparison.append({'id':q['id'],'start_m':q['start_m'],'end_m':q['end_m'],
        'physics_distance_m':methods['physics']['distance_m'],
        'physics_hit':methods['physics']['hit'],'game_collision_hit':methods['game_collision']['hit'],
        'game_render_hit':methods['game_render']['hit'],
        'original_static_expected_hit':q.get('static_expected_hit'),
        'target_attribution':'Unknown: no identity field captured'})
r.dump(out/'method_comparison.local.json',comparison)
result={'verdict':'Passed bounded read-only capture','native_exit_code':0,'ray_observations':len(rows),
    'queries':20,'methods':3,'renderer':'D3D12','effective_userpath':p['effective_userpath'],
    'protected_files':len(after['files']),'source_accepted_code_frozen_integrity':'Passed',
    'log_sha256':r.sha(log),'frozen_session_files':len(frozen),
    'observed':'Far empty downward z0 crossings return physics hits while both gameengine modes miss; reverse/above/below segments miss',
    'engine_implementation_cause':'Unknown','physical_floor_or_wheel_contact':'Unknown','crossing':'Not tested',
    'coordinator_staging_or_launch':False,'retry_authorized':False}
r.dump(out/'review.local.json',result)
p['status']='Both starts consumed. Read-only20x3comparison Passed/exit0; directional far-z0 physics returns observed, gameengine finite footprint matches. Cause/contact/crossing not accepted. No retry.'
r.dump(r.PLAN,p)
notice=(
    '**P3.5R native ray comparison complete (2026-11-28):** Both starts consumed, Observation exit0. '
    '60valid ray observations; independent source controls retained. Both gameengine modes match finite '
    'geometry for original12probes; physics hits z0 on two far-empty downward segments as well as '
    'the Akinaoutside probes. Above/below-only and reverse segments miss. This establishes broader '
    'direction-dependent physics-query returns, not Akina-local attribution or a drivable infinitefloor. '
    'Exact engine cause/physicalfloor/contact/crossing remainUnknown. review_observation01 freezes '
    'session/staged hashes;67watchedprotected/source/accepted/code/frozen integrity pass. '
    'No new staging/start/retry authorized; old integrated gate/code/profile/package remainunchanged. '
    'Next independent interpretation/updated evidence-based gate requires new reviewed runtime scope.\n\n'
)
for name in ('AGENTS.md','CURRENT_STATUS.md','ROADMAP.md'):
    path=ROOT/name;raw=path.read_bytes()
    if name=='AGENTS.md':
        marker=b'## Non-negotiable rules\r\n'
        if marker not in raw:marker=b'## Non-negotiable rules\n'
        if marker not in raw:raise ValueError('Instruction anchor missing')
        raw=raw.replace(marker,marker+notice.encode(),1)
    else:raw=notice.encode()+raw
    path.write_bytes(raw)
print(json.dumps(result))
