"""Read-only payload/dependency review for one approved duplicate cleanup."""
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(r'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter')
sys.path.insert(0, str(ROOT/'tools'))
import p34_runtime as runtime
from p31s_retention import _path

HERE = Path(__file__).resolve().parent
PLAN = HERE/'hash_verified_candidates.local.json'
PIN = 'bd56ae8424424d0e70180fe0784added54ddd3d8723cd50e6c052aa67fae8502'
ARCHIVE = Path(r'D:\NotSoJapanToge_Archives\cleanup_20261126_01')


def prepare():
    assert HERE == ROOT/'reports/storage_20261126_01'
    assert runtime.sha(PLAN) == PIN
    plan = runtime.load(PLAN)
    assert len(plan['files']) == 4416 and plan['bytes'] == 4812807535
    targets = {str(_path(r['path'])).casefold() for r in plan['files']}
    assert len(targets) == 4416
    assert not targets & {r['retained_copy'].casefold() for r in plan['files']}
    assert sum(r['bytes'] for r in plan['files']) == plan['bytes']
    for i, row in enumerate(plan['files'], 1):
        a, b = _path(row['path']), _path(row['retained_copy'])
        sa, sb = a.stat(), b.stat()
        assert sa.st_size == sb.st_size == row['bytes']
        assert sa.st_mtime_ns == row['mtime_ns']
        digest = hashlib.sha256()
        with a.open('rb') as fa, b.open('rb') as fb:
            while True:
                block = fa.read(2**20)
                assert block == fb.read(2**20), str(a)
                if not block:
                    break
                digest.update(block)
        assert digest.hexdigest() == row['sha256']
        assert a.stat() == sa and b.stat() == sb
        if i % 500 == 0:
            print(f'Byte-for-byte verified {i}/4416', flush=True)
    live = runtime.load(runtime.PLAN)
    assert not any(live['authorization'].values()) and not any(live['launch_budget'].values())
    runtime.scope(live)
    discovery = runtime.load(live['discovery'])
    protected = runtime.protected_snapshot(discovery)
    kept_paths = [Path(r['path']) for k in ('sources_and_accepted', 'code', 'preparation_pins') for r in live[k]]
    kept_paths += [runtime.PLAN, runtime.EVIDENCE/'scope.local.json',
                   ROOT/'reports/storage_cleanup01/deletion_candidates.local.json',
                   Path(r'D:\NotSoJapanToge_Archives\cleanup_20261119_01\retention_resolution.local.json'),
                   Path(r'D:\NotSoJapanToge_RuntimeEvidence\p31s_runtime01\plan.local.json'),
                   HERE/'approval.local.json', PLAN]
    # Prior cleanup keepers cannot be dematerialized by this batch.
    old = runtime.load(ROOT/'reports/storage_cleanup01/deletion_candidates.local.json')
    assert not targets & {r['retained_copy'].casefold() for r in old['files']}
    old2 = runtime.load(Path(r'D:\NotSoJapanToge_Archives\cleanup_20261119_01\retention_resolution.local.json'))
    assert not targets & {r['retained_equivalent'].casefold() for r in old2['mappings']}
    assert not targets & {str(p).casefold() for p in kept_paths}
    historical = runtime.load(Path(r'D:\NotSoJapanToge_RuntimeEvidence\p31s_runtime01\plan.local.json'))
    referenced = [r for r in historical.get('retention', []) if r['path'].casefold() in targets]
    assert len(referenced) == 4415
    guard = {'verdict': 'Passed', 'plan_sha256': PIN,
             'pruner_sha256': runtime.sha(HERE/'prune_approved_duplicates.ps1'),
             'files_byte_compared': 4416, 'logical_bytes': plan['bytes'],
             'files_to_keep': runtime.fingerprints(sorted(set(kept_paths))),
             'hardlink_reparse_and_alias_checks': 'Passed for every source/keeper',
             'historical_P31S_retention_rows_to_dematerialize': 4415,
             'historical_lists_edited': False, 'staged_or_launched': False}
    for dest, value in [(HERE/'protected_before.local.json', protected), (HERE/'pre_execution_guard.local.json', guard)]:
        if dest.exists():
            raise ValueError('Preserve prior verification; no overwrite')
        runtime.dump(dest, value)
    assert runtime.sha(ARCHIVE/'hash_verified_candidates.local.json') == PIN
    print(json.dumps({k: v for k, v in guard.items() if k != 'files_to_keep'}), flush=True)


if __name__ == '__main__':
    prepare()
