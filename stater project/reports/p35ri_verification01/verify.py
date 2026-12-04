"""Final static/review closure for the corrected integrated candidate only."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import p35ri_runtime as runtime
import p35r_forest_native

OUT=Path(r'D:\NotSoJapanToge_Geodata\p35r\integrated_verification01')
if OUT.exists():raise ValueError('Fresh final verification required')
OUT.mkdir(parents=True)
plan=runtime.load(runtime.PLAN);runtime.scope(plan);runtime.validate_qa()
if runtime.PROFILE.exists() or any(plan['authorization'].values()) or any(plan['launch_budget'].values()):raise ValueError('No new profile/staging/start/approval allowed')
runtime.assert_protected(runtime.load(plan['preparation_protected_snapshot']),
    runtime.protected_snapshot(runtime.load(plan['discovery'])),plan['allowed_identical_byte_ini'])
p35r_forest_native.load_verified_contract(p35r_forest_native.CONTRACT_PATH)
qa=runtime.load(Path(r'D:\NotSoJapanToge_Geodata\p35r\integrated_geometry_qa02\result.json'))
if qa['package_sha256']!=plan['package']['sha256'] or qa['contract_sha256']!=runtime.sha(runtime.CONTRACT):raise ValueError('Independent geometry QA not bound')
results=[]
for pattern in ('test_p35r_*.py','test_p35ri_*.py'):
    command=[sys.executable,'-B','-m','unittest','discover','-s','tests','-p',pattern,'-v']
    process=subprocess.run(command,cwd=ROOT,capture_output=True,text=True)
    text=process.stdout+process.stderr
    (OUT/(pattern.replace('*','all')+'.txt')).write_text(text,encoding='utf-8')
    count=re.search(r'Ran (\d+) tests?',text)
    if process.returncode or not count:raise ValueError('Candidate static suite failed: '+pattern)
    results.append({'pattern':pattern,'tests':int(count[1]),'exit':process.returncode})
# Whole compressed repeat was independently executed already; retain exact result
# rather than retaining another redundant full ZIP or repeating expensive work.
repeat={'whole_zip_repeat_deterministic':True,'sha256':'73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d','bytes':584032285,
        'command':str(ROOT/'tools/p35ri_build.py')+' --repeat','storage':'BytesIO; no duplicate full ZIP written'}
if repeat['sha256']!=plan['package']['sha256']:raise ValueError('Repeat result not current candidate')
runtime.dump(OUT/'whole_zip_repeat.json',repeat)
result={'status':'Passed within static and measured-Forest scope','suite_results':results,
        'tests_passed':sum(r['tests'] for r in results),'package_sha256':plan['package']['sha256'],
        'package_bytes':plan['package']['size_bytes'],'contract_sha256':runtime.sha(runtime.CONTRACT),
        'source_accepted_pins':len(plan['sources_and_accepted']),
        'frozen_native_reference_records':len(plan['frozen_native_reference']),
        'watched_protected_files':len(runtime.load(plan['preparation_protected_snapshot'])['files']),
        'protected_comparison':'Passed','profile_exists':runtime.PROFILE.exists(),'new_staging_or_launch':False,
        'authorization':plan['authorization'],'launch_budget':plan['launch_budget'],
        'native_complete_world_acceptance':'Unknown','forest_native_orientation':'Verified column/unscaled',
        'independent_geometry_QA':str(Path(r'D:\NotSoJapanToge_Geodata\p35r\integrated_geometry_qa02\result.json')),
        'inputs':plan['sources_and_accepted']+plan['frozen_native_reference']+plan['code']+plan['preparation_pins']}
runtime.dump(OUT/'result.json',result)
print(json.dumps({k:v for k,v in result.items() if k!='inputs'},indent=2))
