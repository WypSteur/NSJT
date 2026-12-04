import copy
import json
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import p25_build as build
from p25_release import validate_manifest


class GeneratedCombinedBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path=ROOT/'build/p25_combined/release03'
        if not cls.path.exists():raise unittest.SkipTest('Private combined build unavailable')
        cls.manifest=build.read(cls.path/'manifest.json')

    def test_complete_tree_hashes_and_release_gate(self):
        self.assertEqual(build.verify_tree(self.path)['files'],2025)
        self.assertTrue(validate_manifest(self.manifest))

    def test_no_waiver_for_required_resources_or_unverified_claims(self):
        changes=[{'blockers':[{'code':'missing_required'}]}, {'static_dependency_closure_complete':False},
                 {'runtime_ready':True},{'source_zip_runtime_dependencies':['gameproject_akagi.zip']},
                 {'source_counts':{}},{'full_source_behavior_equivalent':True}]
        for change in changes:
            with self.assertRaises(ValueError):validate_manifest({**self.manifest,**change})

    def test_no_second_level_or_scale_or_silent_Akina_migration(self):
        for change in [{'level':'akagi'}, {'files':self.manifest['files']+[{'path':'levels/akagi/main.level.json'}]},
                       {'placements':{'akina':{'translation_m':[1,0,0]}}}]:
            with self.assertRaises(ValueError):validate_manifest({**self.manifest,**change})

    def test_akina_records_and_registry_regression(self):
        r=build.read(self.path/'manifests/akina_regression.json')
        self.assertTrue(r['all_1047_Akina_scene_records_equal'])
        self.assertTrue(r['all_seed_registry_sources_resources_aliases_equal'])
        self.assertEqual(r['removed_payloads'],[])
        self.assertEqual(r['byte_unchanged_payloads'],1099)

    def test_terrain_identity_and_explicit_texture_dependency(self):
        report=build.read(self.path/'manifests/forest_terrain.json')
        definitions=build.read(self.path/'engineering_tree/levels/not_so_japan_toge/art/terrain/akagi.materials.json')
        definition=next(iter(definitions.values()))
        closure=build.read(self.path/'manifests/dependency_closure.json')
        self.assertIn(definition['diffuseMap'],{e['target'] for e in closure['edges']})
        self.assertTrue(report['terrain']['identity_only_namespace']['geometry_arrays_and_material_count_unchanged'])
        self.assertEqual(definition['groundmodelName'],'ASPHALT')
        self.assertNotEqual(definition['internalName'],'ASPHALT')

    def test_registered_materials_and_two_unused_metadata_definitions(self):
        r=build.read(self.path/'manifests/material_identities.json')
        self.assertTrue(r['native_names_unique'] and r['mapTo_unique'] and r['persistentId_unique'])
        rows=build.read(self.path/'manifests/material_registration_disposition.json')
        unused=[m for m in rows if 'No dry-freeroam' in m['reason']]
        self.assertEqual(len(unused),2)
        self.assertTrue(all(not m['active_runtime_definition'] for m in unused))

    def test_world_controller_is_single_read_only_context_owner(self):
        r=build.read(self.path/'manifests/controller.json')
        self.assertEqual(set(r['contexts']),{'akina','akagi'})
        self.assertFalse(r['terrain_helper_calls']);self.assertFalse(r['source_controllers_executed'])
        source=(self.path/'engineering_tree/levels/not_so_japan_toge/mainLevel.lua').read_text()
        self.assertNotIn('safeTeleport',source)
        self.assertNotIn('setPosition',source)


if __name__=='__main__':unittest.main()
