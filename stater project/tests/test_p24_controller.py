import json
from pathlib import Path
import re
import sys
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import p24_controller as controller
import p24_scene as scene


class ControllerContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not scene.SOURCE.exists():
            raise unittest.SkipTest('Private immutable Akina archive not supplied')
        _, cls.scene_report = scene.compile_scene({})
        cls.material_names = {}
        with zipfile.ZipFile(scene.SOURCE) as archive:
            cls.original = archive.read(controller.SOURCE_BASE + 'mainlevel.lua')
            for member in archive.namelist():
                if member.endswith('materials.json'):
                    for name, record in json.loads(archive.read(member)).items():
                        if record.get('class', '').lower() == 'material':
                            cls.material_names[name] = 'testCanonical_' + name
        cls.result = controller.compile_controller(cls.scene_report, cls.material_names)
        cls.lua = next(iter(cls.result['files'].values())).decode('utf-8')
        cls.report = cls.result['report']

    def test_deterministic_single_project_owned_controller(self):
        again = controller.compile_controller(self.scene_report, self.material_names)
        self.assertEqual(again, self.result)
        self.assertEqual(list(self.result['files']), ['levels/not_so_japan_toge/mainLevel.lua'])
        self.assertNotEqual(self.lua.encode(), self.original)
        self.assertFalse(self.report['source_controller_executed'])
        self.assertFalse(self.report['runtime_ready'])
        self.assertFalse(self.report['full_source_behavior_equivalent'])

    def test_actual_source_callbacks_functions_and_feature_claim_accounted(self):
        text = self.original.decode('utf-8-sig').replace('\r\r\n', '\n').replace('\r\n', '\n')
        originals = re.findall(r'^local function (\w+)\(', text, re.M)
        ledger = self.report['source_behavior_contract']
        self.assertEqual([r['function'] for r in ledger['functions']], originals)
        self.assertGreaterEqual(len(originals), 24)
        self.assertEqual(len(ledger['exports']), 6)
        self.assertIn('races', ledger['source_info_features'])
        self.assertEqual(ledger['packaged_gameplay_members'], [])
        self.assertTrue(any(r['operation'] == 'racesAndCheckpoints' for r in self.report['disabled_operations']))

    def test_preserves_exact_dry_ground_roughness_and_emission_contracts(self):
        rows = self.report['scoped_wet_materials']
        self.assertEqual(len(rows), 9)
        self.assertEqual({r['source_groundType_layer0'] for r in rows}, {'', 'ASPHALT_OLD', 'CONCRETE2'})
        self.assertEqual({r['source_roughnessFactor_layer0'] for r in rows}, {'1'})
        self.assertTrue(all(r['omitted_or_empty_groundType_not_replaced'] for r in rows))
        self.assertEqual(len(self.report['scoped_emissions']), 3)
        for row in rows + self.report['scoped_emissions']:
            self.assertEqual(row['generated_name'], self.material_names[row['source_name']])
        self.assertEqual(self.report['blockers'], [])

    def test_diagnostics_only_use_explicit_adapters_and_verified_read_calls(self):
        for forbidden in ('getAllObjects', 'findClassObjects', 'findFiles', 'setField(', ':reload(',
                          'reloadCollision', 'jsonWriteFile', 'loadJsonMaterialsFile',
                          'TorqueScript', 'core_environment.', 'setHidden', 'queueLua', 'require('):
            self.assertNotIn(forbidden, self.lua)
        self.assertIn('scenetree.findObject(generatedName)', self.lua)
        self.assertIn('material:getField("groundType", 0)', self.lua)
        self.assertEqual(self.report['context']['scene_names'], self.scene_report['source_name_to_generated'])
        self.assertEqual(self.report['context']['material_names'], self.material_names)
        self.assertIn('M.onClientStartMission =', self.lua)
        self.assertIn('M.onClientEndMission =', self.lua)
        self.assertIn('M.requestOperation =', self.lua)

    def test_missing_adapters_are_explicit_freeroam_blockers(self):
        names = dict(self.material_names)
        del names['MI_akina_dry_road_00']
        report = controller.compile_controller({'source_name_to_generated': {}}, names)['report']
        codes = {b['code'] for b in report['blockers']}
        self.assertIn('CONTROLLER_SCENE_ADAPTER_MISSING', codes)
        self.assertIn('CONTROLLER_WET_MATERIAL_ADAPTER_MISSING', codes)
        self.assertEqual(len(report['scoped_wet_materials']), 9)
        self.assertEqual(len(report['source_behavior_contract']['functions']), len(self.report['source_behavior_contract']['functions']))

    def test_disabled_optional_behaviors_remain_distinct_from_freeroam_blockers(self):
        self.assertEqual(self.report['blockers'], [])
        self.assertEqual({r['operation'] for r in self.report['complete_acceptance_blockers']}, set(controller.DISABLED))
        self.assertTrue(all(not r['automatic_execution'] for r in self.report['disabled_operations']))
        self.assertEqual(self.report['cloneOrigin_research']['native_effect'],
                         'Unknown; do not remove, resolve to a different cloud, or call it inert')
        dependencies = self.report['dependency_reachability']
        self.assertFalse(dependencies[0]['controller_registration_found'])
        self.assertFalse(dependencies[1]['source_flags']['isRenderEnabled'])

    def test_names_are_data_and_unsafe_inputs_rejected(self):
        self.assertEqual(controller.lua_value('a"b\\c'), '"a\\"b\\\\c"')
        with self.assertRaisesRegex(ValueError, 'control characters'):
            controller.lua_value('bad\nname')
        with self.assertRaisesRegex(ValueError, 'Unsafe authored'):
            controller.compile_controller(self.scene_report, self.material_names, '../other')
        with self.assertRaisesRegex(ValueError, 'nonempty string'):
            controller.compile_controller(self.scene_report, {'source': None})


if __name__ == '__main__':
    unittest.main()
