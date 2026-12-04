"""Freeze and review the completed native Forest gate. No game operations."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import p35r_runtime as r

p=r.load(r.PLAN);r.scope(p);r.validate_qa()
s=Path(p['sessions']['Witness']);c=r.load(s/'closure.local.json');result=r.load(s/'forest_result.local.json')
if (c.get('ExitCode')!=0 or not c.get('Launched') or not c.get('Staged') or c.get('Failure')
    or c.get('CollectionErrors') or c.get('TestFailures')):raise ValueError('Native closure failed')
if any(p['authorization'].values()) or any(p['launch_budget'].values()):raise ValueError('Both starts must be consumed')
if r.load(s/'collection.local.json')['test_failures']:raise ValueError('Collection failed')
for n in ('discovery_before.local.json','discovery_after.local.json'):r.validate_discovery(r.load(s/n))
before=r.load(s/'protected_before.local.json');after=r.load(s/'protected_after.local.json')
r.assert_protected(before,after,p['allowed_identical_byte_ini'])
r.assert_protected(after,r.protected_snapshot(r.load(p['discovery'])),p['allowed_identical_byte_ini'])
review_bootstrap=r.load(r.EVIDENCE/'review_bootstrap01/frozen_session.local.json');r.check_retention(review_bootstrap)
text=r.read_runtime_log(s/'runtime/beamng.log')
if r.evaluate_log(text,'Witness',p['effective_userpath']):raise ValueError('Witness native log context failed')
if r.sha(p['package']['destination'])!=p['package']['sha256']:raise ValueError('Staged ZIP differs')
fresh=r.p35r_forest.collect(p['contract'],s/'runtime/beamng.log')
if result!=fresh or result.get('status')!='Passed' or result.get('convention')!='column':raise ValueError('Forest gate not established')
if len(result['comparisons'])!=6 or any(not x['correct_candidate_passed'] or not x['wrong_candidate_rejected'] for x in result['comparisons']):raise ValueError('Incomplete discrimination')
out=r.EVIDENCE/'review_witness01'
if out.exists():raise ValueError('Review already exists; preserve it')
out.mkdir()
frozen=r.fingerprints([f for f in s.rglob('*') if f.is_file()]);r.dump(out/'frozen_session.local.json',frozen)
summary={'status':'Passed within six-source/18-item native Forest orientation scope','exit_code':0,'convention':'column',
         'scale_mode_for_nonunit_sources':'unscaled native basis; uniform scale retained separately',
         'all_six_correct_candidates_passed':True,'all_six_wrong_candidates_rejected':True,
         'protected_files':len(after['files']),'source_accepted_code_old_evidence_integrity':'Passed',
         'original_ZIP_runtime_dependency':False,'driving_acceptance':'Not tested','integrated_world_acceptance':'Unknown',
         'both_native_starts_consumed':True,'new_staging_or_launch_authorized':False,
         'frozen_session_files':len(frozen),'inputs':r.fingerprints([s/'runtime/beamng.log',s/'forest_result.local.json',Path(p['contract'])])}
r.dump(out/'review.local.json',summary)
p['status']='Both starts consumed. Native Forest witness reviewed Passed; offline full-world recovery may continue. No further staging/start authorized.'
r.dump(r.PLAN,p)
print(__import__('json').dumps(summary))
