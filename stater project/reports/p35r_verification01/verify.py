"""Final static verification only. Never launch/stage or modify protected data."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import p35r_runtime as runtime
import p35r_compile as compiler

OUT=Path(r'D:\NotSoJapanToge_Geodata\p35r\verification01')
if OUT.exists():raise ValueError('Fresh verification output required')
OUT.mkdir(parents=True)
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))

plan=load(runtime.PLAN);runtime.scope(plan);runtime.validate_qa()
if runtime.PROFILE.exists() or any(plan['authorization'].values()) or any(plan['launch_budget'].values()):
    raise ValueError('No profile/staging/start/approval allowed in static preparation')
frozen=load(Path(r'D:\NotSoJapanToge_Geodata\p35i\failure_review01\frozen_session_before.local.json'))
if not all(sha(r['path'])==r['sha256'] for r in frozen):raise ValueError('Failed native evidence changed')
scene=load(compiler.OUT/'manifest.json')
for member,digest in scene['files'].items():
    if sha(compiler.OUT/'overlay'/member)!=digest:raise ValueError('Corrected scene component changed')
replayed=compiler.prepare()
if replayed[1]!=scene:raise ValueError('Corrected scene repeat mismatch')
for name,object in [('source_disposition.json',replayed[3]),('transformation_ledger.json',replayed[2]),
                    ('planes.json',replayed[4]),('source_native_expectations.json',replayed[5]),('planar_probes.json',replayed[6])]:
    if load(compiler.OUT/name)!=object:raise ValueError('Recovered metadata repeat mismatch: '+name)
run=subprocess.run([sys.executable,'-B','-m','unittest','discover','-s','tests','-p','test_p35r_*.py','-v'],
                   cwd=ROOT,capture_output=True,text=True)
(OUT/'tests.txt').write_text(run.stdout+run.stderr,encoding='utf-8')
match=re.search(r'Ran (\d+) tests?',run.stdout+run.stderr)
if run.returncode or not match:raise ValueError('Static suite failed')
runtime.assert_protected(load(plan['preparation_protected_snapshot']),runtime.protected_snapshot(load(plan['discovery'])),plan['allowed_identical_byte_ini'])
inputs=plan['sources_and_accepted']+plan['frozen_failed_session']+plan['code']+plan['preparation_pins']
result={'status':'Passed within bounded offline scope','tests':int(match.group(1)),'test_exit_code':run.returncode,
        'source_and_accepted_pins':len(plan['sources_and_accepted']),'frozen_failed_session_files':len(frozen),
        'all_frozen_failed_files_unchanged':True,'protected_reference_files':len(load(plan['preparation_protected_snapshot'])['files']),
        'protected_comparison':'Passed against newly reviewed current baseline',
        'scene_component':str(compiler.OUT),'scene_manifest_sha256':sha(compiler.OUT/'manifest.json'),
        'scene_repeat_deterministic':True,'canonical_payloads_modified':0,'forest_placements_retained':69337,
        'native_forest_orientation':'Unknown; focused witness required','integrated_runtime_ready':False,
        'profile_exists':runtime.PROFILE.exists(),'new_staging_or_launch':False,
        'authorization':plan['authorization'],'launch_budget':plan['launch_budget'],
        'witness_package_sha256':plan['package']['sha256'],'witness_bytes':plan['package']['size_bytes'],
        'reviewed_inputs':inputs}
(OUT/'result.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k!='reviewed_inputs'},indent=2))
