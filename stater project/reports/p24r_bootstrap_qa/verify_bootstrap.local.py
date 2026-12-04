"""Independent read-only bootstrap QA. Writes only its own review report."""
import collections
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from p21_runtime import load, check_retention
from p21b_runtime import assert_protected
from p21_0405_runtime import check_engine_records, validate_discovery
from p2_runtime import protected_snapshot
from p24r_reference_runtime import source_check

p = load(ROOT / 'reports/p24r_runtime01/plan.local.json')
s = Path(p['sessions']['Bootstrap'])
cur = Path(p['effective_userpath'])
checks = {}
def check(key, condition):
    checks[key] = bool(condition)
    if not condition:
        raise RuntimeError(key)

closure = load(s / 'closure.local.json')
exit_record = load(s / 'exit.local.json')
discovery = load(s / 'discovery_after.local.json')
integrity = load(s / 'integrity_closure.local.json')
check('closure_success', closure['ExitCode'] == 0 and closure['Launched'] and not closure['Staged'] and closure['Failure'] is None and closure['CollectionErrors'] == [] and exit_record['ExitCode'] == 0)
validate_discovery(discovery)
check('no_game_running_discovery', discovery['running_beamng_processes'] == [])
raw = (s / 'runtime/beamng.log').read_bytes()
log = raw.decode('utf-8-sig', errors='replace')
log_hash = hashlib.sha256(raw).hexdigest()
manifest = load(s / 'runtime/evidence_manifest.json')['files'][0]
check('frozen_log_hash', log_hash == manifest['sha256'] and len(raw) == manifest['size_bytes'] and manifest['source_stable_during_copy'] and manifest['source_hash_matches_copy'])
check('current_log_matches_frozen', hashlib.sha256((cur / 'beamng.log').read_bytes()).hexdigest() == log_hash)
check('effective_userpath', ('Virtual Filesystem: user path: ' + str(cur) + '\\ (Command line argument (-userpath))') in log)
check('version_build', 'v 0.40.5.0 - x64 - build 302427' in log)
check('d3d12_initialized', 'd3d12 render initialized' in log)
check('steam_cloud_inactive', 'Steam not in use' in log and 'SaveData cloud sync status: inactive' in log)
check('command_listener_disabled', 'Command listener disabled' in log)
check('no_level_loading', all(x not in log for x in ['Level loaded:', 'Level loading:', 'Loading level:']))
mods = cur / 'mods'
check('no_active_archive', not [f for f in mods.rglob('*') if f.is_file() and f.suffix.lower() in ('.zip', '.rar', '.7z')])
check('empty_mod_database', load(mods / 'db.json')['mods'] == {} and load(s / 'mod_database.local.json')['mods'] == {})
check('no_loose_mod_content', all(f.name == 'db.json' for f in mods.rglob('*') if f.is_file()))
check('no_lua_override', not (cur / 'lua').exists())
check_engine_records(p['engine_code'])
checks['engine_records_verified'] = True
source_count = source_check(p['source_archives'])
check('all_13_sources_unchanged', source_count == 13)
check_retention(p['toolchain'])
checks['toolchain_hashes_verified'] = True
check_retention(p['retention'])
checks['historical_retention_hashes_verified'] = True
before = load(s / 'protected_before.local.json')
after = load(s / 'protected_after.local.json')
preparation = load(p['preparation_protected_snapshot'])
assert_protected(preparation, before, p['allowed_identical_byte_ini'])
assert_protected(before, after, p['allowed_identical_byte_ini'])
assert_protected(after, protected_snapshot(discovery), p['allowed_identical_byte_ini'])
checks['protected_reference_before_after_current_verified'] = True
severities = collections.Counter(re.findall(r'^\s*[0-9.]+\|([DIWEA])\|', log, re.M))
check('no_error_severity', severities['E'] == 0)
check('wrapper_integrity_closure', integrity['errors'] == [] and integrity['sources'] == 13 and integrity['retention'] and integrity['engine'] and integrity['toolchain'])
identity = (s / 'native_identity.txt').read_bytes().decode('utf-16')
check('native_medium_integrity_token', 'S-1-16-8192' in identity and 'S-1-5-21-1768557270-2341564667-3314389917-1001' in identity)
result = {
    'scope': 'Independent read-only technical bootstrap review only; no staging, launch, plan/profile edits',
    'verdict': 'Passed technical gate',
    'checks': checks,
    'passed': len(checks),
    'frozen_log_sha256': log_hash,
    'frozen_log_bytes': len(raw),
    'severity_counts': dict(severities),
    'source_archive_count': source_count,
    'protected_file_count': len(after['files']),
    'retention_file_count': len(p['retention']),
    'toolchain_file_count': len(p['toolchain']),
    'engine_record_count': len(p['engine_code']),
    'warnings': [line for line in log.splitlines() if re.match(r'^\s*[0-9.]+\|W\|', line)],
    'limitations': [
        'No visual menu observation claimed. User reported closure; engine UI-load/shutdown logs do not prove screen correctness.',
        'No source terrain or source material acceptance yet.',
        'No Reference staging or launch performed. Conditional Reference requires root coordinator review.'
    ]
}
(Path(__file__).parent / 'review.local.json').write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
print(json.dumps(result, indent=2, ensure_ascii=False))
