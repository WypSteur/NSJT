import copy
import json
from pathlib import Path
import sys
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import p25_forest_terrain as p


class ActualAkagiForestTerrain(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not p.SOURCE.exists() or not p.ACCEPTED_TREE.exists():
            raise unittest.SkipTest('Private original Akagi and accepted Akina build required')
        cls.requirements = p.inspect_requirements()
        cls.paths = {}
        cls.names = {}
        for i, r in enumerate(cls.requirements['asset_references']):
            if not r['source_member_exists']: continue
            suffix = {'shape': '.dae', 'texture': '.dds', 'terrain': '.ter'}[r['kind']]
            cls.paths[r['source_path']] = '/levels/not_so_japan_toge/art/test_p25/' + str(i) + suffix
        for i, r in enumerate(cls.requirements['definitions']):
            cls.names[r['kind'] + ':' + r['source_key']] = 'P25_TEST_' + str(i)
        cls.policy = {'mode': 'source-equivalent-project-owned-namespace', 'active_source_key': 'ASPHALT',
                      'reason': 'TEST ONLY source-equivalent project policy', 'evidence': 'Actual source fields and DDS comparison'}
        cls.derivative = '/levels/not_so_japan_toge/art/test_p25/derivative.ter'
        cls.compiled = p.compile_forest_terrain(cls.paths, cls.names, terrain_policy=cls.policy, terrain_output_path=cls.derivative)
        with zipfile.ZipFile(p.SOURCE) as z:
            cls.source_forests = {n: p.records(z.read(n)) for n in z.namelist() if n.endswith('.forest4.json')}
            cls.original_terrain = z.read(p.TERRAIN_MEMBER)

    def test_all25313_placements_protected_fields_and_rigid_translation(self):
        report = self.compiled['report']
        self.assertEqual(report['counts']['combined_forest_placements'], 69337)
        self.assertEqual(len(report['forest_placements']), 25313)
        count = 0
        for row in report['forest_files']:
            old = self.source_forests[row['source_member']]
            new = p.records(self.compiled['files'][row['canonical_member']])
            self.assertEqual(len(old), len(new))
            for before, after in zip(old, new):
                expected = {**before, 'type': self.compiled['forest_type_names'][before['type']],
                            'pos': [before['pos'][0] + 4760.9279, before['pos'][1], before['pos'][2]]}
                self.assertEqual(expected, after)
                count += 1
        self.assertEqual(count, 25313)

    def test_accepted_akina_forest_payloads_entries_and_all35_types(self):
        prefix = 'levels/not_so_japan_toge/'
        old = json.loads((p.ACCEPTED_TREE / prefix / 'art/forest/managedItemData.json').read_bytes())
        new = json.loads(self.compiled['files'][prefix + 'art/forest/managedItemData.json'])
        self.assertEqual(len(new), 35)
        for key, row in old.items(): self.assertEqual(row, new[key])
        for path in (p.ACCEPTED_TREE / prefix / 'forest').glob('*.forest4.json'):
            self.assertEqual(path.read_bytes(), self.compiled['files'][path.relative_to(p.ACCEPTED_TREE).as_posix()])
        for row in self.compiled['report']['forest_definitions']:
            self.assertEqual({k:v for k,v in row['source_definition'].items() if k not in {'name','internalName','shapeFile'}},
                             {k:v for k,v in row['generated_definition'].items() if k not in {'name','internalName','shapeFile'}})

    def test_namespace_changes_only_counted_string_tail_never_arrays(self):
        report = self.compiled['report']['terrain']['identity_only_namespace']
        generated = self.compiled['files'][self.derivative.lstrip('/')]
        prefix = report['protected_prefix_bytes']
        self.assertEqual(prefix, 196617)
        self.assertEqual(self.original_terrain[:prefix], generated[:prefix])
        self.assertEqual(report['geometry_arrays_and_material_count_unchanged'], True)
        self.assertEqual(p.parse_terrain(generated)['material_names'], [self.names['terrain_material:ASPHALT']])
        self.assertEqual(p.parse_terrain(generated)['layer_histogram'], {'0': 65536})
        self.assertEqual(p.parse_terrain(generated)['stored_height_u16_min'], 16384)
        self.assertEqual(self.compiled['source_metadata'][p.TERRAIN_MEMBER], self.original_terrain)

    def test_active_typed_material_ground_association_pid_and_inactive_provenance(self):
        material = next(iter(self.compiled['terrain_material_definitions'].values()))
        self.assertEqual(material['internalName'], self.names['terrain_material:ASPHALT'])
        self.assertEqual(material['groundmodelName'], 'ASPHALT')
        self.assertNotEqual(material['persistentId'], '51011c0e-adbb-44f0-8f9e-6d4592296b43')
        self.assertEqual(len(self.compiled['terrain_material_definitions']), 1)
        self.assertEqual(len(self.compiled['report']['terrain']['source_material_definitions']), 2)
        self.assertEqual(self.compiled['report']['blockers'], [])
        self.assertFalse(self.compiled['report']['runtime_verified'])
        self.assertEqual(self.compiled['report']['terrain']['proposed_generated_scene_record']['position'],
                         [-752.116699 + 4760.9279, 3202.08301, -155])

    def test_default_policy_preserves_terrain_but_blocks_ambiguous_registration(self):
        result = p.compile_forest_terrain(self.paths, self.names)
        self.assertTrue(result['report']['blockers'])
        self.assertFalse(result['terrain_material_definitions'])
        self.assertEqual(result['files'][result['report']['terrain']['canonical_member']], self.original_terrain)

    def test_invalid_namespace_and_unsupported_data_rejected(self):
        for payload in [self.original_terrain + b'x', self.original_terrain[:150], b'\x08' + self.original_terrain[1:]]:
            with self.assertRaises(ValueError): p.rename_terrain_material(payload, {'ASPHALT': 'TEST'})
        for mapping in [{}, {'OTHER': 'TEST'}, {'ASPHALT': 'x' * 256}, {'ASPHALT': '../unsafe'}]:
            with self.assertRaises(ValueError): p.rename_terrain_material(self.original_terrain, mapping)

    def test_transform_and_required_resources_fail_closed(self):
        with self.assertRaises(ValueError): p.placement([float('nan'), 0, 0])
        with self.assertRaises(ValueError): p.placement([0, 0, 0], 1)
        paths = dict(self.paths)
        del paths[next(r['source_path'] for r in self.requirements['asset_references'] if r['kind'] == 'shape')]
        with self.assertRaises(ValueError): p.compile_forest_terrain(paths, self.names)
        names = dict(self.names)
        forest_names = [k for k in names if k.startswith('forest_type:')]
        names[forest_names[1]] = names[forest_names[0]]
        with self.assertRaises(ValueError): p.compile_forest_terrain(self.paths, names)

    def test_documented_policy_requires_unique_derivative_and_provenance(self):
        with self.assertRaises(ValueError): p.compile_forest_terrain(self.paths, self.names, terrain_policy={})
        with self.assertRaises(ValueError):
            p.compile_forest_terrain(self.paths, self.names, terrain_policy=self.policy,
                                    terrain_output_path=self.paths['/' + p.TERRAIN_MEMBER])
        with self.assertRaises(ValueError):
            p.compile_forest_terrain(self.paths, self.names, terrain_policy=self.policy,
                                    terrain_output_path=self.paths['/' + p.TERRAIN_MEMBER].lstrip('/'))


if __name__ == '__main__': unittest.main()
