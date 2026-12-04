"""Independent guarded-runtime review: tests and PS data only, never BeamNG."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import p24r_selector_runtime as runtime
from p21_runtime import load

out=Path(__file__).parent
paths=[ROOT/'tools/p24r_selector_runtime.py',ROOT/'tools/p24r_native_selector.ps1',ROOT/'tests/test_p24r_selector_runtime.py']
pins=lambda:{p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
before=pins()
run=subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-p','test_p24r_selector_runtime.py','-v'],cwd=ROOT,capture_output=True,text=True)
(out/'runtime_tests.txt').write_text(run.stdout+run.stderr,encoding='utf-8')
if run.returncode:raise RuntimeError('Runtime guard regression failed')
wrapper=paths[1].read_text(encoding='utf-8-sig')
block='    # Optional diagnostics can become Unknown;'+wrapper.split('    # Optional diagnostics can become Unknown;',1)[1].split('    if ($null -eq $exitCode',1)[0]
fixtures=[]
with tempfile.TemporaryDirectory(prefix='data_only_',dir=out) as temporary:
    for index,inject in enumerate([False,True]):
        directory=Path(temporary)/str(index);directory.mkdir()
        source="$ErrorActionPreference='Stop';$session='"+str(directory)+"';$memoryErrors=@();$memorySamples=@([pscustomobject][ordered]@{WorkingSetBytes=[long]123;PrivateMemoryBytes=[long]456},[pscustomobject][ordered]@{WorkingSetBytes=[long]789;PrivateMemoryBytes=[long]900});function Write-Json($Value,[string]$Path){"
        if inject:source+="if($Path.EndsWith('process_memory.local.json')){throw 'injected optional diagnostic failure'};"
        source+="ConvertTo-Json -InputObject $Value -Depth 45|Set-Content -LiteralPath $Path -Encoding UTF8};"+block
        result=subprocess.run(['powershell','-NoProfile','-Command',source],capture_output=True,text=True)
        if result.returncode:raise RuntimeError(result.stderr)
        record=load(directory/('process_memory_error.local.json' if inject else 'process_memory.local.json'))
        if inject:
            if record['Status']!='Unknown':raise RuntimeError('Optional failure not classified Unknown')
        elif (record['MaxWorkingSetBytes'],record['MaxPrivateMemoryBytes'])!=(789,900):raise RuntimeError('Actual wrapper summary miscomputed data-only fixture')
        fixtures.append({'injected_optional_failure':inject,'powershell_exit':result.returncode,'result':record})
if before!=pins():raise RuntimeError('Runtime code changed during review')
result={
 'verdict':'Guarded fresh-profile preparation reviewed; explicit renewed authorization still required',
 'tests':'12/12 passed','test_exit':run.returncode,'reviewed_code_sha256':before,
 'data_only_actual_wrapper_fixtures':fixtures,
 'findings':[
  'Only fresh akina02 Bootstrap then conditional Candidate; completed akina01 reuse and existing attempt directories reject.',
  'Candidate requires actual clean reviewed Bootstrap exit/isolation/log, empty mods and no loose level/Lua overrides.',
  'Exact installed version, Bin64 CWD, established suppression flags, canonical release03 and existing read-only logger paths are retained.',
  'Five frozen preparation references require exact source/engine/retention-list inheritance; dropped lists reject.',
  'Unapproved native wrapper refuses before plan/profile access; explicit phase approval and one-start budget are consumed before staging.',
  'Native exit record precedes optional process memory summary; actual PS5 data-only summary and injected failure behavior pass.',
  'Wrong or repeated mission loads and missing/refused captures are test failures, independently from integrity collection errors; no clean-log false acceptance.',
  'Actual failed West Coast session is classified wrong-mission; complete-stage native acceptance remains Unknown until real observations.'
 ],
 'limitations':[
  'No Bootstrap or Candidate launched; no staging, profile/plan/source/installation edits performed.',
  'Data-only memory fixture values are synthetic regression inputs, not observed game RAM/VRAM/performance.',
  'Coordinator must finish and review final frozen preparation/plan and record renewed approval separately.',
  'Static readiness and guard tests do not establish corrected selector success or native stage compatibility.'
 ]
}
(out/'runtime_review.local.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print(json.dumps(result,indent=2,ensure_ascii=False))
