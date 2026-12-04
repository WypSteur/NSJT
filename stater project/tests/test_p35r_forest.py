import copy
import io
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
import zipfile
import xml.etree.ElementTree as ET

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
import p35r_forest as f


class ForestWitnessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload, cls.manifest = f.package_bytes()

    def observations(self, convention, scaled=False):
        rows = []
        for witness in self.manifest['witnesses']:
            for v in witness['variants']:
                record = v['record']; S = np.array(record['rotationMatrix']).reshape(3, 3)
                basis = S.T if convention == 'column' else S
                if scaled: basis = basis*record['scale']
                rows.append({'id': v['id'], 'found': True, 'matches': 1, 'canonical_type': witness['canonical_type'],
                             'position': record['pos'], 'scale': record['scale'], 'columns': basis.T.tolist()})
        return rows

    def test_actual_source_instances_and_metadata(self):
        self.assertEqual(len(self.manifest['witnesses']), 6)
        self.assertEqual({w['stage'] for w in self.manifest['witnesses']}, {'akina', 'akagi'})
        self.assertGreater(len({w['source']['scale'] for w in self.manifest['witnesses']}), 2)
        for w in self.manifest['witnesses']:
            S = np.array(w['source']['rotationMatrix']).reshape(3, 3)
            self.assertGreater(np.max(abs(S-S.T)), .5)
            ref = w['variants'][0]['record']
            self.assertEqual(ref['rotationMatrix'], w['source']['rotationMatrix'])
            self.assertEqual(ref['pos'], w['source']['pos'])
            for v in w['variants']:
                for k, value in w['source'].items():
                    if k not in {'pos', 'rotationMatrix', 'type'}: self.assertEqual(v['record'][k], value)

    def test_identifies_both_native_storage_conventions(self):
        for convention in ['row', 'column']:
            for scaled in [False, True]:
                result = f.classify(self.manifest, self.observations(convention, scaled))
                self.assertEqual(result['status'], 'Passed', result)
                self.assertEqual(result['convention'], convention)
                self.assertTrue(all(r['wrong_candidate_rejected'] for r in result['comparisons']))

    def test_rejects_missing_ambiguous_wrong_scale_and_position(self):
        for kind in ['missing', 'matches', 'scale', 'nan_scale', 'position', 'type']:
            rows = self.observations('column')
            if kind == 'missing': rows.pop()
            elif kind == 'matches': rows[0]['matches'] = 2
            elif kind == 'scale': rows[0]['scale'] += .2
            elif kind == 'nan_scale': rows[0]['scale'] = float('nan')
            elif kind == 'position': rows[0]['position'] = [0, 0, 0]
            else: rows[0]['canonical_type'] = 'other'
            self.assertEqual(f.classify(self.manifest, rows)['status'], 'Unknown')
        with self.assertRaises(ValueError): f.classify(self.manifest, rows+[rows[0]])
        rows = self.observations('column'); extra = copy.deepcopy(rows[0]); extra['id'] = 'unexpected'
        self.assertEqual(f.classify(self.manifest, rows+[extra])['status'], 'Unknown')

    def test_rejects_double_rotation_and_shared_native_bases(self):
        rows = self.observations('column')
        rows[1]['columns'] = (f.yaw(self.manifest['witnesses'][0]['placement']['yaw_degrees']) @ np.array(rows[1]['columns']).T).T.tolist()
        self.assertEqual(f.classify(self.manifest, rows)['status'], 'Unknown')
        rows = self.observations('column'); rows[2]['columns'] = copy.deepcopy(rows[1]['columns'])
        self.assertEqual(f.classify(self.manifest, rows)['status'], 'Unknown')

    def test_actual_package_closure_and_payload_preservation(self):
        with zipfile.ZipFile(io.BytesIO(self.payload)) as output, zipfile.ZipFile(f.ACCEPTED/'not_so_japan_toge.zip') as base, zipfile.ZipFile(f.DIAGNOSTIC/'not_so_japan_toge.zip') as diagnostic:
            names = set(output.namelist()); forest_count = 0
            for path in names:
                if path.endswith('.forest4.json'):
                    forest_count += len(output.read(path).splitlines())
                if path.endswith(('.json', '.dae')) and not path.startswith('lua/'):
                    text = output.read(path).decode()
                    for ref in re.findall(r'/levels/not_so_japan_toge/[^\s"<>]+', text):
                        resolved = self.manifest['cooked_texture_aliases'].get(ref, ref)
                        self.assertIn(resolved.lstrip('/'), names, (path, ref))
                        if resolved != ref:
                            self.assertEqual(ref[:-4]+'.dds', resolved)
                            self.assertTrue(any(r['member'] == resolved.lstrip('/') and r['resource_type'] == 'texture' for r in self.manifest['resources']))
            self.assertEqual(forest_count, 18)
            for r in self.manifest['resources']:
                source = base if r['member'] in base.namelist() else diagnostic
                self.assertEqual(output.read(r['member']), source.read(r['member']))
            self.assertEqual(self.manifest['scene_classes'].count('Forest'), 1)
            self.assertNotIn('TerrainBlock', self.manifest['scene_classes'])
            self.assertEqual(self.manifest['source_zip_runtime_dependencies'], [])
            self.assertFalse(any('gameproject_' in name for name in names))

    def test_whole_package_repeat_and_fresh_output_guard(self):
        repeated, manifest = f.package_bytes()
        self.assertEqual(repeated, self.payload)
        self.assertEqual(manifest, self.manifest)
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError): f.build(d)

    def test_stationary_pad_actual_footprint_and_spawn(self):
        with zipfile.ZipFile(io.BytesIO(self.payload)) as z:
            rows = [json.loads(line) for line in z.read(f.BASE+'main/MissionGroup/items.level.json').splitlines()]
            pad = next(r for r in rows if r['name'] == 'p35r_stationary_witness_pad')
            spawn = json.loads(z.read(f.BASE+'main/MissionGroup/PlayerDropPoints/items.level.json'))
            xml = ET.fromstring(z.read(pad['shapeName'].lstrip('/')))
            ns = {'c': 'http://www.collada.org/2005/11/COLLADASchema'}
            position = xml.find('.//c:vertices/c:input[@semantic="POSITION"]', ns).attrib['source'].lstrip('#')
            source = next(s for s in xml.findall('.//c:source', ns) if s.attrib['id'] == position)
            vertices = np.fromstring(source.find('c:float_array', ns).text, sep=' ').reshape(-1, 3)
            world = vertices*np.array(pad['scale'])+np.array(pad['position'])
            np.testing.assert_allclose(np.ptp(world, axis=0), [12, 12, 1], rtol=0, atol=1e-12)
            center = np.array(spawn['position'])
            self.assertTrue(np.all(center[:2]-world.min(axis=0)[:2] >= 6))
            self.assertTrue(np.all(world.max(axis=0)[:2]-center[:2] >= 6))
            self.assertAlmostEqual(center[2]-world.max(axis=0)[2], .2)
            self.assertEqual(pad['collisionType'], 'Visible Mesh Final')

    def test_native_log_completion_and_missing_completion(self):
        rows = self.observations('column')
        log = '\n'.join('12.34|I|P35R_FOREST| P35R_FOREST_OBSERVATION|'+json.dumps(r) for r in rows)
        with tempfile.TemporaryDirectory() as d:
            c = Path(d)/'contract.json'; p = Path(d)/'beamng.log'
            c.write_text(json.dumps(self.manifest)); p.write_text(log)
            self.assertEqual(f.collect(c, p)['status'], 'Unknown')
            p.write_text(log+'\n12|I|P35R_FOREST| P35R_FOREST_CAPTURE_COMPLETE|'+json.dumps({'captured': 18, 'total_items': 18, 'mission': self.manifest['mission']}))
            self.assertEqual(f.collect(c, p)['status'], 'Passed')
            correct = p.read_text(); p.write_text(correct.replace(self.manifest['mission'], '/levels/wrong/main.level.json'))
            self.assertEqual(f.collect(c, p)['status'], 'Unknown')
            p.write_text(correct)
            p.write_text(p.read_text()+'\n12|I|P35R_FOREST| P35R_FOREST_STOP|{"reason":"Consumed capture"}')
            self.assertEqual(f.collect(c, p)['status'], 'Unknown')

    def test_invalid_hypothesis_and_nonfinite_rejected(self):
        w = self.manifest['witnesses'][0]
        with self.assertRaises(ValueError): f.candidate_record(w['source'], w['canonical_type'], w['placement'], 'assume_scene')
        invalid = copy.deepcopy(w['source']); invalid['rotationMatrix'][0] = float('nan')
        with self.assertRaises(ValueError): f.candidate_record(invalid, w['canonical_type'], w['placement'], 'column')

    def test_nonzero_anchor_and_invalid_placement(self):
        w = self.manifest['witnesses'][0]; placement = copy.deepcopy(w['placement'])
        placement.update(source_anchor_xy_m=[7., 11.], translation_xyz_m=[20., 30., 40.], yaw_degrees=90.)
        source = copy.deepcopy(w['source']); source['pos'] = [9., 14., 5.]
        result = f.candidate_record(source, w['canonical_type'], placement, 'column')
        np.testing.assert_allclose(result['pos'], [17., 32., 45.], rtol=0, atol=1e-12)
        placement['pitch_degrees'] = 1
        with self.assertRaises(ValueError): f.candidate_record(source, w['canonical_type'], placement, 'column')


if __name__ == '__main__': unittest.main()
