"""Independent continuation code review checks; own report writes only."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import p24r_candidate_resume as r
from p21_0405_runtime import check_engine_records
from p21_runtime import check_retention,load
from p21b_runtime import assert_protected
from p2_runtime import protected_snapshot

out=Path(__file__).parent
paths=[ROOT/'tools/p24r_candidate_resume.py',ROOT/'tools/p24r_native_candidate_v2.ps1',ROOT/'tests/test_p24r_candidate_resume.py']
pins=lambda:{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
before=pins()
old=load(r.OLD_PLAN)
profile_before=r.profile_records(Path(old['effective_userpath']))
closure_before=r.sha(r.BOOTSTRAP/'closure.local.json')
check_retention(old['retention']);check_retention(old['toolchain']);check_engine_records(old['engine_code']);r.original.source_check(old['source_archives'])
discovery=load(r.BOOTSTRAP/'discovery_after.local.json')
assert_protected(load(r.BOOTSTRAP/'protected_after.local.json'),protected_snapshot(discovery),old['allowed_identical_byte_ini'])
run=subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-p','test_p24r_candidate_resume.py','-v'],cwd=ROOT,capture_output=True,text=True)
(out/'tests.txt').write_text(run.stdout+run.stderr,encoding='utf-8')
if run.returncode:raise RuntimeError('Continuation regression tests failed')
p=copy.deepcopy(old)
p['retention']=list({row['path']:row for row in old['retention']+old['toolchain']}.values())
p['toolchain']=[{'path':str(path),'sha256':r.sha(path)} for path in paths]
r.verify_inherited_pins(p,old)
negative=[]
for field in ('source_archives','engine_code','retention','toolchain'):
    changed=copy.deepcopy(p);changed[field]=[]
    try:r.verify_inherited_pins(changed,old)
    except ValueError as error:negative.append({'mutated_field':field,'rejected':True,'reason':str(error)})
    else:raise RuntimeError('Dropped pin list was accepted: '+field)
if pins()!=before:raise RuntimeError('Code changed during review; rerun after freeze')
if r.profile_records(Path(old['effective_userpath']))!=profile_before:raise RuntimeError('Profile changed during review')
if r.sha(r.BOOTSTRAP/'closure.local.json')!=closure_before:raise RuntimeError('Historical closure changed')
assert closure_before==r.CLOSURE_SHA
assert not any(old['authorization'].values()) and not any(old['launch_budget'].values())
result={
 'verdict':'Reviewed continuation code suitable for preparing renewed authorization; not runtime authorization',
 'test_command':'python -m unittest discover -s tests -p test_p24r_candidate_resume.py -v',
 'test_exit_code':run.returncode,'tests_output_sha256':r.sha(out/'tests.txt'),
 'reviewed_code_sha256':before,
 'original_pins_verified':{'source_archives':len(old['source_archives']),'engine_records':len(old['engine_code']),'toolchain':len(old['toolchain']),'retention':len(old['retention'])},
 'negative_inheritance_checks':negative,
 'historical_failed_closure_preserved':True,'original_clean_closure_gate':'Blocked, not cleared or rewritten',
 'review_findings':[
  'Exception is hard-pinned to exact failed closure/log and reviewed French Property error after native exit0; other failures reject.',
  'Same existing empty akina01 profile only; one Candidate gate, no new Bootstrap or retry; package/logger/default flags remain pinned.',
  'Continuation must inherit all original source/engine pins exactly and all historical/toolchain retention pins; dropped lists reject.',
  'Renewed approval record and one-start budget required; old plan gates are explicitly closed.',
  'Native exit record precedes optional metrics; PSCustomObject sample fields and manual maxima avoid OrderedDictionary Measure-Object bug.',
  'Actual extracted optional metric block tested with samples, no samples and injected summary failure; failure records Unknown without retry.',
  'No failed historical exit or lost memory records reconstructed.'
 ],
 'limitations':[
  'Prepared final runtime02 plan/preflight must be reviewed by coordinator separately; this review does not grant approval.',
  'Data-only PowerShell tests do not start BeamNG or establish successful native stage loading.',
  'Optional measurement test declaration NativeExitEvidencePreserved is supported by separate exit-before-summary ordering check; no historical exit file is fabricated.',
  'Historical discovery supplies preflight registry context; native wrapper takes fresh discovery/protected observations before staging.',
  'No profile, plan, source, tool or game installation changed by this reviewer.'
 ]
}
(out/'review.local.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))
