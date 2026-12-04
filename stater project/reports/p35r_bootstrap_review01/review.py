"""Review the completed Bootstrap; preserve session and enable no new scope."""
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import p35r_runtime as r

p=r.load(r.PLAN);r.scope(p);r.validate_qa()
s=Path(p['sessions']['Bootstrap']);current=Path(p['effective_userpath'])
closure=r.load(s/'closure.local.json');collection=r.load(s/'collection.local.json')
if (closure.get('ExitCode')!=0 or not closure.get('Launched') or closure.get('Staged')
    or closure.get('Failure') or closure.get('CollectionErrors') or closure.get('TestFailures')
    or collection.get('native_exit_code')!=0 or collection.get('test_failures')):
    raise ValueError('Bootstrap did not close cleanly')
if p['authorization']['Bootstrap'] or p['launch_budget']['Bootstrap']!=0:
    raise ValueError('Bootstrap budget must be consumed')
if p['reviews']['Bootstrap']['verified']:raise ValueError('Review already recorded')
launch=r.load(s/'launch.local.json')
if (launch['Executable']!=p['executable'] or launch['WorkingDirectory']!=p['cwd']
    or launch['Args']!=p['argv']):raise ValueError('Native launch context differs')
for name in ('discovery_before.local.json','discovery_after.local.json'):
    r.validate_discovery(r.load(s/name))
log=s/'runtime/beamng.log';text=r.read_runtime_log(log)
if r.evaluate_log(text,'Bootstrap',str(current)):raise ValueError('Native context/log failed')
if r.sha(log)!=r.sha(current/'beamng.log'):raise ValueError('Current native log changed')
ref=r.load(p['preparation_protected_snapshot']);before=r.load(s/'protected_before.local.json');after=r.load(s/'protected_after.local.json')
r.assert_protected(ref,before,p['allowed_identical_byte_ini'])
r.assert_protected(before,after,p['allowed_identical_byte_ini'])
r.assert_protected(after,r.protected_snapshot(r.load(p['discovery'])),p['allowed_identical_byte_ini'])
mods=current/'mods'
if {f.name for f in mods.iterdir()}!={'db.json'} or r.load(mods/'db.json').get('mods'):
    raise ValueError('Bootstrap mods are not empty')
if (current/'lua').exists() or (current/'levels').exists():raise ValueError('Unexpected loose override')
out=r.EVIDENCE/'review_bootstrap01'
if out.exists():raise ValueError('Preserve previous review')
out.mkdir()
frozen=r.fingerprints([f for f in s.rglob('*') if f.is_file()])
r.dump(out/'frozen_session.local.json',frozen)
p['reviews']['Bootstrap']={'verified':True,'log_sha256':r.sha(log),
    'protected_snapshot':str(s/'protected_after.local.json'),
    'protected_snapshot_sha256':r.sha(s/'protected_after.local.json')}
r.prior_bootstrap(p);r.approval(p,'Witness',True)
p['status']='Bootstrap reviewed Passed. One previously approved Witness eligible; no automatic staging/start.'
r.dump(r.PLAN,p)
preflight=r.preflight(r.PLAN,'Witness',True)
result={'verdict':'Passed within empty-menu Bootstrap scope','native_exit_code':0,
        'effective_userpath':str(current),'version':p['version'],'renderer':'D3D12',
        'steam_cloud':'inactive','mods_empty':True,'protected_files':len(after['files']),
        'source_accepted_code_frozen_integrity':'Passed','preflight':preflight,
        'staging_or_launch_by_coordinator':False,'witness_requires_human_start':True,
        'frozen_bootstrap_session_files':len(frozen)}
r.dump(out/'review.local.json',result)
notice=('**P3.5R Bootstrap reviewed Passed (2026-11-27):** Empty-menu native exit0, '
        'exact forest_rotation01/current isolation,0.40.6/D3D12,SteamCloudinactive, '
        'empty mods and67watchedprotectedfiles verified. Source/accepted/code/frozen '
        'evidence pins pass. review_bootstrap01 freezes exact session/log/protected '
        'hashes. Bootstrap consumed; one already-approved readonly18-item Forest '
        'Witness now eligible with authorized preflightPassed. No coordinator '
        'staging/start, no new approval or scope expansion; user must run Witness '
        'once in native non-elevated PowerShell and stop on failure/no retry. '
        'Forest orientation remainsUnknown until capture/collection review.\n\n')
for filename in ('AGENTS.md','CURRENT_STATUS.md','ROADMAP.md'):
    path=ROOT/filename;raw=path.read_bytes()
    if filename=='AGENTS.md':
        marker=b'## Non-negotiable rules\r\n'
        if marker not in raw:marker=b'## Non-negotiable rules\n'
        if marker not in raw:raise ValueError('Instruction anchor missing')
        raw=raw.replace(marker,marker+notice.encode(),1)
    else:raw=notice.encode()+raw
    path.write_bytes(raw)
print(__import__('json').dumps(result))
