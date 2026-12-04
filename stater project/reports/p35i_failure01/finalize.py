"""Finalize a separate failure review; never mutate frozen sessions or scopes."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import p35i_runtime as runtime

OUT = Path(r'D:\NotSoJapanToge_Geodata\p35i\failure_review01')
def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

frozen = json.loads((OUT / 'frozen_session_before.local.json').read_text())
unchanged = {r['path']: sha(r['path']) == r['sha256'] for r in frozen}
if not all(unchanged.values()):
    raise ValueError('Frozen session mutated during review')
plan = runtime.load(runtime.PLAN)
runtime.scope(plan)  # Read-only hashes/context/build checks. No preflight/start.
if any(plan['authorization'].values()) or any(plan['launch_budget'].values()):
    raise ValueError('Both consumed gates must remain closed')

notice = ('**P3.5 integrated stopped / both starts consumed (2026-11-27):** '
          'Native exit0, but P35I_STOP precheck Failed. Scene rotationMatrix column-triplet '
          'semantics contradict the compiler row-major assumption; source road/forest '
          'misalignment independently demonstrated near Akina Parking. Do not remove trees. '
          'Frozen session/release/code remain unchanged. New p35r_transform scene adapter '
          'passes six regression tests and independent 2,395-record comparison; forest JSON '
          'rotation, corrected planar orientation and spatial-cache requalification remain '
          'open. No corrected complete package or new staging/launch authorized. '
          'See P3_5_INTEGRATED_RUNTIME_RESULT.md. Prior eligible/approved text below is history.\n\n')
for filename in ('AGENTS.md', 'CURRENT_STATUS.md', 'ROADMAP.md'):
    path = ROOT / filename
    payload = path.read_bytes()
    if notice.encode() not in payload:
        if filename == 'AGENTS.md':
            marker = b'## Non-negotiable rules\r\n'
            if marker not in payload:
                marker = b'## Non-negotiable rules\n'
            if marker not in payload: raise ValueError('Instruction anchor absent')
            payload = payload.replace(marker, marker + notice.encode(), 1)
        else:
            payload = notice.encode() + payload
        path.write_bytes(payload)

run = subprocess.run([sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests',
                      '-p', 'test_p35r_transform.py', '-v'], cwd=ROOT,
                     capture_output=True, text=True)
test_path = OUT / 'scene_adapter_tests.txt'
if test_path.exists(): raise ValueError('Review output already exists')
test_path.write_text(run.stdout + run.stderr, encoding='utf-8')
if run.returncode: raise ValueError('Scene adapter tests failed')
result = {'frozen_session_files': len(unchanged), 'all_unchanged': all(unchanged.values()),
          'scope_integrity': 'Passed', 'both_launch_gates_consumed': True,
          'new_staging_or_launch': False, 'scene_adapter_tests': {'tests': 6, 'failures': 0},
          'package_rebuilt': False, 'runtime_ready': False,
          'review_outputs': {str(p): sha(p) for p in (ROOT / 'tools/p35r_transform.py',
                           ROOT / 'tests/test_p35r_transform.py', ROOT / 'P3_5_INTEGRATED_RUNTIME_RESULT.md',
                           test_path)}}
target = OUT / 'final_integrity_review.json'
if target.exists(): raise ValueError('Final review already exists')
target.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
print(json.dumps(result, indent=2))
