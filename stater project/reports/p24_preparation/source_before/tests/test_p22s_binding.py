"""Actual accepted-fixture delta tests; no mocked rendering acceptance."""
import copy
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import p22s_binding as binding


class MaterialDiagnostic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files,cls.report,cls.graph=binding.assemble()

    def test_actual_reference_preserved_except_declared_overrides(self):
        for path,payload in self.files.items():
            before=(binding.REFERENCE/path).read_bytes()
            if path not in self.report['changed_reference_files']:self.assertEqual(before,payload,path)
            if path.endswith(('.dae','.dds','items.level.json')):self.assertEqual(before,payload,path)
        self.assertEqual(len(self.report['changed_reference_files']),4)
        self.assertEqual(len([p for p in self.files if p.endswith('.dds')]),4)

    def test_only_material_factor_changes_and_opacity_distinction_remains(self):
        for row in self.report['overlays']:
            old=row['production_definition'];new=copy.deepcopy(row['fixture_definition'])
            self.assertEqual(new['Stages'][0].pop('baseColorFactor'),[1,0,0,1] if row['pilot']=='akina' else [0,0,1,1])
            self.assertEqual(new,old)
            self.assertEqual('opacityMap' in old['Stages'][0],row['pilot']=='akina')
            self.assertEqual(row['identity'],new['mapTo'])

    def test_observation_reference_preserves_all_materials(self):
        files,report,_=binding.assemble('reference_observed')
        self.assertEqual(set(report['changed_reference_files']),{binding.BASE+'mainLevel.lua',binding.BASE+'info.json'})
        for path in self.files:
            if path.endswith(('.dae','.dds','.materials.json','items.level.json')):
                self.assertEqual(files[path],(binding.REFERENCE/path).read_bytes())

    def test_unknown_discriminator_or_variant_rejected(self):
        bad=binding.read_config();bad['akina']=[1,1,1,1]
        with self.assertRaises(ValueError):binding.read_config(bad)
        with self.assertRaises(ValueError):binding.assemble('production')

    def test_telemetry_queries_definitions_without_mutating_objects(self):
        lua=self.files[binding.BASE+'mainLevel.lua'].decode()
        self.assertIn('m:getField("baseColorFactor",layer)',lua)
        self.assertIn('P22S_BINDING_CONSUMER',lua)
        self.assertIn('P22S_VIEW',lua)
        for forbidden in [':setField(',':setPosition(',':setMaterial(', 'setMaterialFocus','MaterialEditor']:
            self.assertNotIn(forbidden,lua)
        for row in self.report['overlays']:
            self.assertIn(row['identity'],lua)
        self.assertEqual(self.report['effective_binding_verdict'].split(';')[0],'Unknown')


if __name__=='__main__':unittest.main()
