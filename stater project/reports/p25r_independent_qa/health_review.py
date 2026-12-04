"""Independent read-only P25R health/retention review. Outputs only beside this file."""
from pathlib import Path
import collections
import hashlib
import json
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ENGINE = Path(r'D:\SteamLibrary\steamapps\common\BeamNG.drive')

def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()

def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))

def health(session):
    logpath = session / 'runtime/beamng.log'
    lines = logpath.read_text(encoding='utf-8', errors='replace').splitlines()
    alloc = []
    warnings = []
    shutdown = []
    loading = []
    errors = []
    for lineno, line in enumerate(lines, 1):
        match = re.match(r'\s*(\d+\.\d+)\|([A-Z])\|([^|]+)\|(.*)', line)
        if not match:
            continue
        time, severity, component, message = match.groups()
        row = {'line': lineno, 'seconds_since_start': float(time), 'component': component, 'message': message.strip()}
        if severity == 'E':
            errors.append(row)
        if '*** shutdown ***' in message:
            shutdown.append(row)
        if component == 'transientPool':
            warnings.append(row)
        if component == 'd3d12ma' and 'UNFREED ALLOCATION' in message:
            size = re.search(r'\bSize: (\d+)', message)
            row['size_bytes'] = int(size.group(1)) if size else None
            row['name'] = message.split('Name: ', 1)[-1]
            alloc.append(row)
        if 'Level loaded in ' in message:
            loading.append(row)
    memory = load(session / 'process_memory.local.json')
    samples = memory['Samples']
    shutdown_time = shutdown[0]['seconds_since_start'] if shutdown else None
    return {
        'session': str(session), 'log_sha256': sha(logpath),
        'exit': load(session / 'exit.local.json'),
        'level_load_records': loading, 'shutdown_records': shutdown,
        'unfreed_allocation_records': alloc,
        'unfreed_allocation_count': len(alloc),
        'sum_logged_allocation_sizes_bytes': sum(a['size_bytes'] or 0 for a in alloc),
        'logged_size_histogram': dict(collections.Counter(a['size_bytes'] for a in alloc)),
        'all_allocations_after_shutdown_marker': shutdown_time is not None and all(a['seconds_since_start'] > shutdown_time for a in alloc),
        'first_allocation_seconds': alloc[0]['seconds_since_start'] if alloc else None,
        'last_allocation_seconds': alloc[-1]['seconds_since_start'] if alloc else None,
        'transient_pool_count': len(warnings),
        'transient_pool_time_range': [warnings[0]['seconds_since_start'], warnings[-1]['seconds_since_start']] if warnings else [],
        'transient_pool_message_histogram': dict(collections.Counter(a['message'] for a in warnings)),
        'other_error_records': [e for e in errors if e['component'] != 'd3d12ma'],
        'sample_count': len(samples),
        'max_sampled_working_set_bytes': max(s['WorkingSetBytes'] for s in samples),
        'max_sampled_private_bytes': max(s['PrivateMemoryBytes'] for s in samples),
        'memory_sampler_other_fields': {k: v for k, v in memory.items() if k != 'Samples'},
    }

def retention(manifest):
    original = load(manifest)
    failures = []
    for row in original['files']:
        path = Path(row['path'])
        if not path.is_file():
            failures.append({'path': str(path), 'reason': 'missing'})
            continue
        st = path.stat()
        digest = sha(path)
        if (st.st_size, st.st_mtime_ns, digest) != (row['size_bytes'], row['mtime_ns'], row['sha256']):
            failures.append({'path': str(path), 'reason': 'size/mtime/hash mismatch', 'actual': [st.st_size, st.st_mtime_ns, digest]})
    return {'manifest': str(manifest), 'manifest_sha256': sha(manifest), 'count': len(original['files']), 'failures': failures}

def main():
    sessions = {
        'akina_complete': ROOT / 'reports/p24r_selector_runtime01/session_candidate01',
        'combined_complete': ROOT / 'reports/p25_runtime02/session_candidate01',
    }
    evidence = {k: health(v) for k, v in sessions.items()}
    protected = [retention(ROOT / 'reports/p25_candidate_review' / n) for n in ('completed_profile_retention.local.json', 'completed_sessions_retention.local.json')]
    sources = [
        'lua/ge/extensions/core/camera.lua', 'lua/ge/extensions/core/metrics.lua',
        'lua/ge/extensions/editor/mainMenu.lua', 'lua/ge/extensions/mcp/tools/perf.lua',
        'settings/inputmaps/keyboard.json',
    ]
    sourcepins = [{'path': str(ENGINE / s), 'sha256': sha(ENGINE / s)} for s in sources]
    result = {
        'status': 'Observed and independently recomputed from retained native logs; no game start',
        'sessions': evidence, 'completed_retention': protected, 'installed_source_pins': sourcepins,
        'limits': [
            'Two different single sessions are not a controlled benchmark.',
            'Sum of logged sizes is only the sum of reported allocation records; not measured VRAM usage or leaked process memory.',
            'Shutdown allocation records are not evidence of progressive in-session memory growth; a memory leak is Unknown.',
            'Whole-process memory samples include menu/loading/gameplay/exit and are not per-region or frame-time/VRAM measurements.',
        ],
        'recommended_future_health_experiment': {
            'status': 'Proposed, separately scoped only if performance symptoms or growth evidence justify it',
            'design': 'Compare pinned Akina and combined packages with matched graphics, stock vehicle, fixed camera sequence/dwell, empty traffic and cold/warm state explicitly labelled. Record process memory at matched boundaries plus raw supported frame/GPU-memory getter snapshots; compare steady-state deltas and shutdown signatures across repeats. Do not mix into current circle observation or change renderer/settings.',
            'decision': 'Track the changed shutdown signature in the next already-needed visual session; current two samples do not justify extra dedicated starts solely to count allocations.',
        },
    }
    (HERE / 'health_review.local.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: {key: val for key, val in value.items() if key in ('unfreed_allocation_count', 'sum_logged_allocation_sizes_bytes', 'logged_size_histogram', 'transient_pool_count', 'transient_pool_time_range', 'sample_count', 'max_sampled_working_set_bytes', 'max_sampled_private_bytes', 'all_allocations_after_shutdown_marker')} for k, value in evidence.items()}, indent=2))
    print('Retention:', [(r['count'], len(r['failures'])) for r in protected])
    if any(r['failures'] for r in protected):
        raise SystemExit('Completed retention mismatch')

if __name__ == '__main__':
    main()
