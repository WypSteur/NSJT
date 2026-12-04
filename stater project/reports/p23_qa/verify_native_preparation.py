"""Read-only final P2.3 guard QA; never authorize, stage, launch or alter a profile."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
PLAN = ROOT / 'reports/p23_runtime01/plan.local.json'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    plan = json.loads(PLAN.read_text(encoding='utf-8-sig'))
    original = sha(PLAN)
    assert set(plan['authorization']) == set(plan['launch_budget']) == {'Bootstrap', 'Control', 'Pair'}
    assert all(type(v) is bool and v is False for v in plan['authorization'].values())
    assert all(type(v) is int and v == 1 for v in plan['launch_budget'].values())
    assert not Path(plan['profile']).exists()
    assert all(not Path(p).exists() for p in plan['sessions'].values())
    assert not plan['reviews']['Bootstrap']['verified'] and not plan['reviews']['Control']['verified']
    assert len(plan['retention']) == 2441
    assert len(plan['toolchain']) == 173
    assert len(plan['engine_code']) == 21
    assert len(plan['source_archives']) == 13
    protected = json.loads(Path(plan['preparation_protected_snapshot']).read_text())
    assert len(protected['files']) == 35
    commands = [
        [sys.executable, str(ROOT/'tools/p23_runtime.py'), 'preflight', str(PLAN), 'Bootstrap'],
        ['powershell.exe', '-NoProfile', '-NonInteractive', '-File', str(ROOT/'tools/p23_native.ps1'),
         '-Phase', 'Bootstrap', '-ValidateOnly', '-PlanPath', str(PLAN)],
    ]
    results = []
    for index, command in enumerate(commands):
        completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
        (OUT/('native_check_' + str(index) + '.txt')).write_text(completed.stdout + completed.stderr,
                                                               encoding='utf-8')
        assert completed.returncode == 0, completed.stderr
        results.append({'command': command, 'exit_code': completed.returncode,
                        'stdout': completed.stdout, 'stderr': completed.stderr})
    assert sha(PLAN) == original
    assert not Path(plan['profile']).exists()
    assert all(not Path(p).exists() for p in plan['sessions'].values())
    result = {'status': 'Passed static/read-only native preparation QA; no game start',
              'plan_sha256': original, 'plan_unchanged': True,
              'authorization': plan['authorization'], 'launch_budget': plan['launch_budget'],
              'new_runtime_profile_and_sessions_absent': True,
              'counts': {key: len(plan[key]) for key in ('retention','toolchain','engine_code','source_archives')},
              'protected_files': len(protected['files']), 'commands': results,
              'runtime_acceptance': 'Unknown; explicit renewed approval and native evidence required'}
    (OUT/'native_preparation_verification.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({key: result[key] for key in ('status','plan_unchanged','authorization','launch_budget',
                                                  'new_runtime_profile_and_sessions_absent','counts')}, indent=2))

if __name__ == '__main__':
    main()
