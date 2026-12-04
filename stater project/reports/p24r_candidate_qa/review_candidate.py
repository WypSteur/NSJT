"""Independent source/candidate checks; no compiler or runtime calls.

The accepted P24 independent comparison code is loaded unchanged. Its report
output is redirected here; its obsolete blocked-release assertion is recorded
as inapplicable to the newer technical candidate, never silently called passed.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import zipfile

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
OLD = ROOT / 'build/p24_akina/release02'
BASE = 'levels/not_so_japan_toge/'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def files_under(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob('*') if p.is_file()}


def run_deep(build):
    path = ROOT / 'reports/p24_independent_qa/review_build.py'
    before = sha(path.read_bytes())
    spec = importlib.util.spec_from_file_location('accepted_p24_independent_review', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.OUT = OUT
    class ReadOnlyBuildView:
        """Expose renamed tree directory to unchanged historical verifier."""
        name = build.name
        def __truediv__(self, child):
            return build / ('runtime_tree' if child == 'engineering_tree' else child)
        def glob(self, pattern):
            return build.glob(pattern)
        def __str__(self):
            return str(build)
    module.review(ReadOnlyBuildView())
    result_path = OUT / ('result.json' if build.name == 'release01' else 'result_' + build.name + '.json')
    result = load(result_path)
    applicable = [c for c in result['checks'] if c['check'] != 'blocked_not_runtime_candidate']
    if any(not c['passed'] for c in applicable):
        raise ValueError('Source-preservation review failed: ' + repr([c for c in applicable if not c['passed']]))
    if sha(path.read_bytes()) != before:
        raise ValueError('Accepted independent verifier changed')
    return {'accepted_verifier_sha256': before, 'applicable_checks': len(applicable),
            'applicable_passed': sum(c['passed'] for c in applicable),
            'inapplicable': ['blocked_not_runtime_candidate: new P24R technical candidate uses a separately reviewed readiness gate'],
            'raw_report': str(result_path.relative_to(ROOT))}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('build', nargs='?', type=Path, default=ROOT / 'build/p24r_akina/release01')
    parser.add_argument('--repeat', type=Path)
    args = parser.parse_args()
    if not (args.build / 'manifest.json').is_file():
        raise SystemExit('Candidate is not present; no review performed')
    deep = run_deep(args.build)
    tree = files_under(args.build / 'runtime_tree')
    old = files_under(OLD / 'engineering_tree')
    deleted = sorted(old.keys() - tree.keys())
    changed = sorted(p for p in old.keys() & tree.keys() if old[p] != tree[p])
    added = sorted(tree.keys() - old.keys())
    checks = []

    def check(name, condition, detail=None):
        checks.append({'check': name, 'passed': bool(condition), 'detail': detail})

    check('no_accepted_payload_deleted', not deleted, deleted)
    check('accepted_payload_changes_only_info', changed == [BASE + 'info.json'], changed)
    check('two_added_terrain_registration_files', len(added) == 2 and BASE + 'art/terrain/main.materials.json' in added, added)
    check('registry_byte_identical_to_accepted', (args.build / 'registry.json').read_bytes() == (OLD / 'registry.json').read_bytes())
    manifest = load(args.build / 'manifest.json')
    resolution = load(args.build / 'manifests/p24r_resolution.json')
    observed_path = ROOT / 'reports/p24r_reference_review/observation.local.json'
    observed = load(observed_path)
    check('evidence_pin_matches_frozen_observation', resolution['evidence_sha256'] == sha(observed_path.read_bytes()) ==
          manifest['source_reference_evidence_sha256'])
    check('exact_seven_historical_contracts_disposed', len(resolution['contracts']) == 7 and
          [r['original_blocker'] for r in resolution['contracts']] == load(OLD / 'manifest.json')['blockers'])
    check('optional_native_behavior_not_falsely_accepted', all(r['native_acceptance'] == 'Unknown' for r in resolution['contracts']) and
          manifest['full_source_behavior_equivalent'] is False and manifest['native_acceptance'] == 'Unknown' and
          manifest['runtime_ready'] is False and manifest['runtime_launched'] is False)
    check('separate_technical_preparation_gate', manifest['runtime_preparation_ready'] is True and
          manifest['blockers'] == [] and manifest['dependency_closure_complete'] is True)
    active = resolution['terrain']['active']
    inactive = resolution['terrain']['inactive']
    source = ROOT.parent / 'Initial D The Arcade Map Ports/gameproject_akina_day_dry.zip'
    member = 'levels/gameproject_akina_day_dry/art/terrain/main.materials.json'
    old_metadata = files_under(OLD / 'source_metadata')
    new_metadata = files_under(args.build / 'source_metadata')
    check('all_accepted_source_metadata_byte_identical', all(new_metadata.get(p) == data for p, data in old_metadata.items()))
    # Root follow-up: the original P24 blocked terrain definition was already
    # retained in source_metadata. Verify retention instead of expecting a new
    # file that source inspection shows was present in accepted release02.
    check('terrain_original_metadata_retained_without_unexpected_additions',
          set(new_metadata) == set(old_metadata) and member in old_metadata)
    with zipfile.ZipFile(source) as z:
        original_material_bytes = z.read(member)
        definitions = json.loads(original_material_bytes)
        check('terrain_original_full_json_provenance_retained', (args.build / 'source_metadata' / member).read_bytes() == original_material_bytes)
        check('terrain_exact_source_active_definition', active['definition'] == definitions[active['source_key']])
        check('terrain_exact_source_inactive_definition', inactive['definition'] == definitions[inactive['source_key']])
        generated = json.loads(tree[active['output']])
        expected = dict(definitions[active['source_key']])
        expected['name'] = active['canonical_name']
        expected['diffuseMap'] = '/' + resolution['terrain']['texture']['output']
        check('terrain_only_name_and_texture_reference_changed', generated == expected == active['generated'])
        selected = observed['selectedMaterials'][0]['material']
        check('terrain_selected_native_material_fields_matched', active['definition']['class'] == selected['className'] and
              all(active['definition'][k] == selected[k] for k in ['diffuseMap', 'internalName', 'groundmodelName', 'persistentId']))
        tex = resolution['terrain']['texture']
        check('terrain_selected_dds_byte_identical_source', tree[tex['output']] == z.read(tex['source_member']) and
              sha(tree[tex['output']]) == tex['source_sha256'])
    bridge = json.loads(tree[BASE + 'art/terrain/main.materials.json'])
    check('terrain_native_discovery_bridge_matches_typed_definition', bridge == {active['canonical_name']: generated})
    registered_terrain = []
    for p, data in tree.items():
        if p.endswith('materials.json'):
            doc = json.loads(data)
            for key, row in doc.items():
                if isinstance(row, dict) and row.get('class') == 'TerrainMaterial':
                    registered_terrain.append((p, key, row))
    check('exactly_one_active_terrain_material_registration', registered_terrain ==
          [(BASE + 'art/terrain/main.materials.json', active['canonical_name'], generated)])
    check('terrain_asphalt_internal_lookup_and_ground_preserved', generated['internalName'] == generated['groundmodelName'] == 'ASPHALT')
    check('inactive_foreign_terrain_not_registered_or_packaged', inactive['output'] not in tree and
          not any('st_kamuro_judge' in json.dumps(row) for _, _, row in registered_terrain) and
          inactive['universally_obsolete_proven'] is False)
    registry = load(args.build / 'registry.json')
    registry_ids = {r['canonical_id'] for r in registry['resources']}
    check('both_terrain_registry_identities_retained', {active['canonical_id'], inactive['canonical_id']} <= registry_ids)
    dependencies = load(args.build / 'manifests/required_dependencies.json')
    missing = []
    for edge in dependencies['edges']:
        key = edge['target'].lstrip('/')
        if key not in tree and not (key.endswith('.png') and key[:-4] + '.dds' in tree):
            missing.append(edge)
    check('all1267_declared_required_edges_resolve_payloads', not missing and len(dependencies['edges']) ==
          dependencies['canonical_edges_checked'] == 1267, missing)
    check('original_zip_runtime_dependencies_absent', dependencies['original_zip_runtime_dependencies'] == [] == manifest['source_zip_runtime_dependencies'])
    base_game = load(args.build / 'manifests/base_game.json')
    base_bad = []
    for item in base_game['evidence']:
        if 'archive' in item:
            with zipfile.ZipFile(item['archive']) as z:
                data = z.read(item['member'])
        else:
            data = Path(item['file']).read_bytes()
        if len(data) != item['bytes'] or sha(data) != item['sha256']:
            base_bad.append(item)
    check('installed_dependency_evidence_payloads_still_match', not base_bad,
          {'verified_members_or_files': len(base_game['evidence']), 'mismatches': base_bad})
    server = Path(base_game['installed_root']) / 'lua/ge/server/server.lua'
    text = server.read_text(encoding='utf-8-sig')
    check('installed_recursive_material_json_discovery_supported',
          'FS:findFiles(levelDir, "*.cs\\t*materials.json\\t*data.json\\t*datablocks.json", -1, true, false)' in text and
          "elseif string.find(filename, 'materials.json') then" in text and 'loadJsonMaterialsFile(filename)' in text)
    packaged = list(args.build.glob('*.zip'))
    check('exactly_one_runtime_package', len(packaged) == 1, [str(p) for p in packaged])
    if len(packaged) == 1:
        with zipfile.ZipFile(packaged[0]) as z:
            check('zip_unique_entries', len(z.namelist()) == len(set(z.namelist())))
            check('zip_exactly_generated_tree', set(z.namelist()) == set(tree))
            check('zip_payloads_exactly_generated_tree', all(z.read(p) == data for p, data in tree.items()))
            check('zip_self_contained_one_authored_level', all(p.startswith(BASE) for p in z.namelist()) and
                  not any(p.lower().endswith('.zip') or 'levels/gameproject_' in p.lower() for p in z.namelist()))
        check('zip_pin_matches_manifest', sha(packaged[0].read_bytes()) == manifest['runtime_package']['sha256'] and
              packaged[0].stat().st_size == manifest['runtime_package']['size_bytes'])
    if args.repeat:
        left = files_under(args.build)
        right = files_under(args.repeat)
        check('deterministic_complete_build_repeat', left == right,
              {'first_files': len(left), 'repeat_files': len(right)})
    result = {'schema': 'nsjt-p24r-independent-candidate-review-1',
              'build': str(args.build), 'deep_source_comparison': deep,
              'checks': checks, 'checks_total': len(checks), 'checks_passed': sum(c['passed'] for c in checks),
              'failures': [c for c in checks if not c['passed']],
              'runtime_compatibility': 'Unknown; no game operations by this review'}
    (OUT / 'candidate_result.json').write_text(json.dumps(result, sort_keys=True, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, sort_keys=True, indent=2))
    raise SystemExit(bool(result['failures']))


if __name__ == '__main__':
    main()
