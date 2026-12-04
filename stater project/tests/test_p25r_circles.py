"""Regression checks against actual accepted source/canonical circle candidates."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import p25r_circles as c
from p24_dae import verify_dae


class CircleEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.output = Path(cls.temp.name) / 'evidence'
        cls.evidence = c.run(cls.output)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_actual_source_families_do_not_invent_three_instances(self):
        for stage in ('akina', 'akagi'):
            rows = [r for r in self.evidence['candidates'] if r['stage'] == stage]
            self.assertEqual(sum(r['family'] == 'distant_view' for r in rows), 4)
            self.assertEqual(sum(r['family'] == 'satellite_overlay' for r in rows), 1)
        self.assertEqual(len(self.evidence['meshes']), 6)
        self.assertEqual(len(self.evidence['candidates']), 11)

    def test_real_distant_geometry_is_thin_radial_shell_and_single_detail_mesh(self):
        distant = [m for m in self.evidence['meshes'] if 'distantview' in m['source_member']]
        self.assertEqual(len(distant), 3)
        for mesh in distant:
            radial = mesh['radial_geometry']
            self.assertGreater(radial['min_radius_m'], 3997)
            self.assertLess(radial['max_radius_m'], 3998)
            self.assertIn('nulldetail25', mesh['source_nodes'])
            self.assertEqual(sum(n == 'node_a200' for n in mesh['source_nodes']), 1)

    def test_canonical_geometry_and_source_flags_remain_preserved(self):
        for row in self.evidence['candidates']:
            self.assertTrue(row['source_vs_generated_translation_verified'])
            self.assertIs(row['isRenderEnabled'], False)
            self.assertEqual(row['collisionType'], 'None')
            if row['family'] == 'satellite_overlay':
                self.assertIs(row['hidden'], True)
        for mesh in self.evidence['meshes']:
            self.assertTrue(mesh['identity_only_verifier'].startswith('Verified by test'))
            self.assertTrue(mesh['retained_p1_bounds_match'])

    def test_material_alpha_fields_and_distinct_akagi_variants_retained(self):
        rows = [m for m in self.evidence['meshes'] if 'distantview' in m['source_member']]
        names = set()
        for row in rows:
            for slot, semantic in row['material_semantics'].items():
                fields = semantic['value']
                self.assertIs(fields['alphaTest'], True)
                self.assertEqual(fields['alphaRef'], 64)
                self.assertIn('Stages/0/opacityMap', semantic['dependencies'])
                names.add(row['canonical_materials'][slot])
        self.assertEqual(len(names), 3)

    def test_original_controller_has_map_specific_exported_raster_swap(self):
        for stage in ('akina', 'akagi'):
            lines = self.evidence['stages'][stage]['source_bigmap_controller_contract']['lines']
            text = '\n'.join(line['text'] for line in lines)
            self.assertIn('if TorqueScriptLua then', text)
            self.assertIn('freeroam_bigMapMode.bigMapActive() == true', text)
            self.assertIn('hideGroup("exported", true)', text)
            self.assertIn('hideGroup("bigmap", false)', text)
            self.assertIn('hideGroup("exported", false)', text)
            self.assertIn('hideGroup("bigmap", true)', text)

    def test_existing_strict_verifier_rejects_real_source_numeric_change(self):
        manifest = c.read(c.ROOT / 'build/p24r_akina/release03/manifests/assets.json')
        row = next(r for r in manifest['meshes'] if 'distantview' in r['source_member'])
        with zipfile.ZipFile(c.ROOT.parent / 'Initial D The Arcade Map Ports/gameproject_akina_day_dry.zip') as archive:
            source = archive.read(next(n for n in archive.namelist() if n.lower() == row['source_member'].lower()))
        generated = (c.BASE / 'engineering_tree' / row['output']).read_bytes()
        self.assertIn(b'-3997.725', generated)
        altered = generated.replace(b'-3997.725', b'-3998.725', 1)
        with self.assertRaises(ValueError):
            verify_dae(source, altered, row['slot_map'], row.get('uri_map'))

    def test_fresh_evidence_guard_and_invalid_bounds_fail_closed(self):
        with self.assertRaises(ValueError):
            c.run(self.output)
        with self.assertRaises(ValueError):
            c.bounds(np.array([[0, float('nan'), 1]]))


if __name__ == '__main__':
    unittest.main()
