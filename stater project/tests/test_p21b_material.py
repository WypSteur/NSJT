"""Actual private-source metadata checks; never launch/stage BeamNG."""
import copy
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import p21b_material as material

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT.parent / 'Initial D The Arcade Map Ports'
TEMPLATE = Path(r'D:\SteamLibrary\steamapps\common\BeamNG.drive\content\levels\template.zip')


class NormalizationTests(unittest.TestCase):
    def test_normalization_only_changes_the_stage_root(self):
        original = {'mapTo': 'MI_Comn_car_A_00', 'Stages': [{
            'opacityMap': '/levels/GameProject_akina_day_dry/art/GameProject/A.png'}]}
        result = material.normalize_root(original)
        self.assertEqual(result['mapTo'], original['mapTo'])
        self.assertEqual(result['Stages'][0]['opacityMap'], '/levels/STAGE/art/GameProject/A.png')
        self.assertIn('GameProject_akina', original['Stages'][0]['opacityMap'])

    def test_invalid_placement_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'config.json'
            cfg = json.loads(material.CONFIG.read_text())
            cfg['targets_m']['akina'] = [0, 1]
            path.write_text(json.dumps(cfg))
            with self.assertRaisesRegex(ValueError, 'placement'):
                material.load_config(path)


@unittest.skipUnless(TEMPLATE.exists() and (SOURCES / 'gameproject_akagi.zip').exists(),
                     'Local private sources/installation unavailable; source integration checks not run')
class ActualSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='p21b-material-tests-')
        cls.base = Path(cls.temp.name)
        cls.reference = cls.base / 'reference'
        cls.before = {p: material.sha(SOURCES / (s + '.zip')) for p, (s, _, _) in material.PILOTS.items()}
        material.build(SOURCES, TEMPLATE, cls.reference)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        self.root = self.base / self._testMethodName
        shutil.copytree(self.reference, self.root)

    def manifest(self, variant='order_ab'):
        return json.loads((self.root / variant / 'manifest.json').read_text())

    def change_scene(self, function, variant='order_ab'):
        path = self.root / variant / 'levels' / material.LEVEL / 'main/MissionGroup/p21b_props/items.level.json'
        rows = [json.loads(x) for x in path.read_text().splitlines()]
        function(rows)
        material.ndjson(path, rows)
        material.seal(self.root / variant)

    def test_two_real_consumers_and_actual_opacity_difference(self):
        consumers = {p: material.read_consumer(SOURCES, p) for p in material.PILOTS}
        comparison = material.source_comparison(consumers)
        self.assertFalse(comparison['same_dae_payload'])
        self.assertTrue(comparison['same_numeric_triangles'])
        self.assertTrue(comparison['normalized_equal_after_removing_akina_opacity'])
        self.assertFalse(comparison['akagi_opacity_field_present'])
        self.assertTrue(all(comparison['common_texture_payloads_equal'].values()))
        self.assertEqual(consumers['akina']['source_scene']['_line'], 998)
        self.assertEqual(consumers['akagi']['source_scene']['_line'], 1347)
        self.assertEqual(len(consumers['akina']['textures']), 4)
        self.assertEqual(len(consumers['akagi']['textures']), 3)

    def test_real_build_validates_without_modifying_either_source(self):
        result = material.verify(self.root)
        self.assertEqual(set(result), set(material.VARIANTS))
        for row in result.values():
            self.assertEqual(row['props'], 4)
            self.assertFalse(row['runtime_verified'])
        for pilot, (stage, _, _) in material.PILOTS.items():
            self.assertEqual(material.sha(SOURCES / (stage + '.zip')), self.before[pilot])

    def test_repeat_build_is_byte_identical(self):
        repeat = self.base / 'repeat'
        material.build(SOURCES, TEMPLATE, repeat)
        for path in self.reference.rglob('*'):
            if path.is_file():
                self.assertEqual(path.read_bytes(), (repeat / path.relative_to(self.reference)).read_bytes())

    def test_order_variants_keep_exact_original_definitions_in_separate_files(self):
        for variant, order in [('order_ab', ['akina', 'akagi']), ('order_ba', ['akagi', 'akina'])]:
            manifest = self.manifest(variant)
            self.assertEqual([r['pilot'] for r in manifest['materials']], order)
            for row in manifest['materials']:
                data = json.loads((self.root / variant / row['path']).read_text())
                dep = next(d for d in manifest['dependencies'] if d['pilot'] == row['pilot'])
                self.assertEqual(data, {material.SLOT: dep['definition']})

    def test_skin_changes_only_generated_name_mapto_and_instance_skin(self):
        manifest = self.manifest('skin')
        for row in manifest['materials']:
            data = json.loads((self.root / 'skin' / row['path']).read_text())
            definition = data[material.material_target(row['pilot'])]
            restored = copy.deepcopy(definition)
            restored['name'] = restored['mapTo'] = material.SLOT
            dep = next(d for d in manifest['dependencies'] if d['pilot'] == row['pilot'])
            self.assertEqual(restored, dep['definition'])
        for row in manifest['instances']:
            self.assertEqual(row['skin'], material.SLOT + '=' + material.material_target(row['pilot']))

    def test_source_rotation_tampering_is_rejected_even_after_reseal(self):
        self.change_scene(lambda rows: rows[0].update(rotationMatrix=[1,0,0,0,1,0,0,0,1]))
        with self.assertRaisesRegex(ValueError, 'settings/rotation'):
            material.verify(self.root)

    def test_original_render_flag_cannot_be_silently_changed(self):
        self.change_scene(lambda rows: rows[0].update(isRenderEnabled=True))
        with self.assertRaisesRegex(ValueError, 'settings/rotation'):
            material.verify(self.root)

    def test_collision_cannot_be_enabled_on_decorative_props(self):
        self.change_scene(lambda rows: rows[1].update(collisionType='Visible Mesh Final'))
        with self.assertRaisesRegex(ValueError, 'settings/rotation'):
            material.verify(self.root)

    def test_material_field_tampering_is_rejected_even_after_reseal(self):
        row = self.manifest()['materials'][0]
        path = self.root / 'order_ab' / row['path']
        data = json.loads(path.read_text())
        data[material.SLOT]['Stages'][0].pop('opacityMap')
        material.dump(path, data)
        material.seal(self.root / 'order_ab')
        with self.assertRaisesRegex(ValueError, 'Material definition mutated'):
            material.verify(self.root)

    def test_wrong_skin_cannot_fall_back_silently(self):
        self.change_scene(lambda rows: rows[0].update(skin='base=wrong'), 'skin')
        with self.assertRaisesRegex(ValueError, 'skin remapping'):
            material.verify(self.root)

    def test_package_contains_only_level_metadata_and_is_deterministic(self):
        a, b = self.base / 'package_a.zip', self.base / 'package_b.zip'
        material.package(self.root, 'order_ab', a)
        material.package(self.root, 'order_ab', b)
        self.assertEqual(material.sha(a), material.sha(b))
        with zipfile.ZipFile(a) as z:
            self.assertTrue(all(n.startswith('levels/' + material.LEVEL + '/') for n in z.namelist()))
            self.assertFalse(any(n.endswith(('.dae', '.dds', '.ter', '.forest4')) for n in z.namelist()))
        with self.assertRaisesRegex(ValueError, 'never overwrite'):
            material.package(self.root, 'order_ab', a)

    def test_unknown_output_file_fails_ledger(self):
        (self.root / 'order_ab' / 'rogue.txt').write_text('untracked')
        with self.assertRaisesRegex(ValueError, 'ledger'):
            material.verify(self.root)

    def test_floor_is_labelled_and_anchored_to_installed_convention(self):
        manifest = self.manifest()
        self.assertFalse(manifest['no_support_floor'])
        self.assertEqual(manifest['diagnostic_support']['generated_scene']['name'], 'p21b_DIAGNOSTIC_SUPPORT_ONLY')
        path = self.root / 'order_ab' / 'levels' / material.LEVEL / 'main/MissionGroup/p21b_environment/items.level.json'
        rows = [json.loads(x) for x in path.read_text().splitlines()]
        next(r for r in rows if r['class'] == 'GroundPlane')['position'] = [0, 0, 5]
        material.ndjson(path, rows)
        material.seal(self.root / 'order_ab')
        with self.assertRaisesRegex(ValueError, 'support plane'):
            material.verify(self.root)

    def test_existing_build_is_never_overwritten(self):
        with self.assertRaisesRegex(ValueError, 'never overwrite'):
            material.build(SOURCES, TEMPLATE, self.root)


if __name__ == '__main__':
    unittest.main()
