"""Repeatable local P0 checks against the recorded source/report baseline.

This checks actual observed inventory behavior and artifact consistency only.
It writes after-hash and verification metadata; it never writes source ZIPs.
"""
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

REPO = Path(__file__).resolve().parents[2]
OUTPUT = REPO / 'reports' / 'p0'


def read_json(name):
    return json.loads((OUTPUT / name).read_text(encoding='utf-8'))


def snapshot(directory):
    result = []
    for archive in sorted(directory.glob('*.zip')):
        if not archive.is_file():
            continue
        stat = archive.stat()
        digest = hashlib.sha256()
        with archive.open('rb') as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                digest.update(chunk)
        result.append({'archive': archive.name, 'size_bytes': stat.st_size,
                       'mtime_ns': stat.st_mtime_ns, 'sha256': digest.hexdigest()})
    return result


def main():
    os.chdir(REPO)
    directory = Path('..') / 'Initial D The Arcade Map Ports'
    checks = {}
    suite = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'],
                           capture_output=True, text=True, check=False)
    checks['existing_test_suite_exit_zero'] = suite.returncode == 0
    auditor = runpy.run_path(str(REPO / 'tools' / 'audit_map_archives.py'))
    inventory = auditor['inventory_directory'](directory)
    saved = read_json('map_inventory.json')
    inventory.pop('generated_utc', None)
    saved.pop('generated_utc', None)
    checks['repeat_inventory_equal_except_timestamp'] = inventory == saved
    collector = runpy.run_path(str(OUTPUT / 'inspect_text_metadata.py'))
    metadata = collector['collect'](directory)
    checks['repeat_text_metadata_equal'] = metadata == read_json('text_metadata.json')
    checks['no_supplemental_issues'] = metadata['issues'] == []
    checks['observed_archive_and_map_counts'] = inventory['archive_count'] == 13 and len(metadata['maps']) == 12
    checks['no_inventory_errors_or_path_flags'] = all(
        not a['error'] and not a['duplicate_paths_inside_archive'] and not a['suspicious_paths']
        for a in inventory['archives']) and not inventory['possible_cross_archive_path_conflicts']
    checks['material_counts_reconcile'] = (
        metadata['material_definition_count'] == 943 and
        sum(a['by_kind'].get('materials', 0) for a in inventory['archives']) == 124)
    checks['mesh_and_forest_counts_reconcile'] = (
        sum(a['by_kind'].get('geometry', 0) for a in inventory['archives']) == 7883 and
        sum(m['forest_payload_count'] for m in metadata['maps']) == 255)
    repeated = []
    for group in metadata['cross_archive_material_duplicates']['name']:
        entries = [e for e in group['entries'] if str(e['class']).lower() == 'material']
        if len({e['archive'] for e in entries}) > 1:
            repeated.append(entries)
    material_conflicts = {
        'repeated_material_names': len(repeated),
        'differing_definitions': sum(len({e['definition_sha256'] for e in g}) > 1 for g in repeated),
        'differing_after_stage_root_normalization': sum(
            len({e['stage_root_normalized_definition_sha256'] for e in g}) > 1 for g in repeated),
    }
    checks['material_namespace_counts_reconcile'] = material_conflicts == {
        'repeated_material_names': 39, 'differing_definitions': 27,
        'differing_after_stage_root_normalization': 14}
    terrains = [t for m in metadata['maps'] for t in m['terrain_payloads']]
    checks['terrain_payloads_equal_observed_hash'] = len(terrains) == 12 and all(
        t['size_bytes'] == 196625 and
        t['sha256'] == 'cec7446f08428f7dd5fb1bb06ccbfe4d0630c104f7e757ab3b519cef80a11104'
        for t in terrains)
    catalog = read_json('catalog.proposed.json')
    sources = {s['source_id']: s for s in catalog['sources']}
    assets = {a['asset_id']: a for a in catalog['assets']}
    checks['catalog_ids_unique'] = (
        len(sources) == len(catalog['sources']) == 12 and
        len(assets) == len(catalog['assets']) == 4 and
        len({s['stage_id'] for s in catalog['stages']}) == len(catalog['stages']) == 12)
    checks['catalog_references_resolve'] = all(a['source_id'] in sources for a in assets.values()) and all(
        s['source_id'] in sources and all(aid in assets for aid in s['road_asset_ids'] + s['collision_asset_ids'])
        for s in catalog['stages'])
    checks['no_invented_endpoints_bounds_or_placements'] = all(
        s['endpoints'] == [] and s['bounds'] is None and s['placement'] is None for s in catalog['stages'])
    member_matches = []
    for asset in assets.values():
        source = sources[asset['source_id']]
        archive = next(a for a in inventory['archives'] if a['archive'] == source['archive_name'])
        members = [e for e in archive['paths'] if e['path'] == asset['member_path']]
        member_matches.append(len(members) == 1 and members[0]['size_bytes'] == asset['size_bytes'] and
                              members[0]['zip_crc32'] == asset['zip_crc32'])
    checks['catalog_exact_member_metadata_matches'] = all(member_matches)
    after = snapshot(directory)
    before = {a['archive']: a for a in read_json('archive_integrity_before.json')}
    checks['source_archive_set_unchanged'] = set(before) == {a['archive'] for a in after}
    checks['source_bytes_and_sizes_unchanged'] = checks['source_archive_set_unchanged'] and all(
        a['sha256'] == before[a['archive']]['sha256'] and a['size_bytes'] == before[a['archive']]['size_bytes']
        for a in after)
    # PowerShell baseline uses seven fractional digits, exactly 100 ns ticks since Unix epoch here.
    from datetime import datetime, timezone
    def baseline_ticks(value):
        stamp = value.removesuffix('Z')
        date, fraction = stamp.split('.')
        seconds = int(datetime.fromisoformat(date).replace(tzinfo=timezone.utc).timestamp())
        return seconds * 10_000_000 + int(fraction.ljust(7, '0'))
    checks['source_modification_times_unchanged'] = checks['source_archive_set_unchanged'] and all(
        a['mtime_ns'] // 100 == baseline_ticks(before[a['archive']]['last_write_utc']) for a in after)
    checks['catalog_source_hashes_match_baseline'] = all(
        s['archive_sha256'] == before[s['archive_name']]['sha256'] == s['source_id'] for s in sources.values())
    (OUTPUT / 'archive_integrity_after.json').write_text(json.dumps(after, indent=2) + '\n', encoding='utf-8')
    result = {'status': 'Verified by test', 'python_version': sys.version,
              'checks': checks, 'all_checks_passed': all(checks.values()),
              'material_conflict_counts': material_conflicts,
              'suite_command': 'python -m unittest discover -s tests -v',
              'suite_returncode': suite.returncode, 'suite_stdout': suite.stdout, 'suite_stderr': suite.stderr,
              'limitations': ['Local static checks only; BeamNG not run.',
                              'No full ZIP member decompression/integrity test.',
                              'Not a formal schema validator or generator test.']}
    (OUTPUT / 'verification.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(suite.stdout + suite.stderr)
    for name, passed in checks.items():
        print(('PASS ' if passed else 'FAIL ') + name)
    return 0 if result['all_checks_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
