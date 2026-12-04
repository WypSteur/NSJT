import copy
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
import p35r_forest_native as native


class NativeForestContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.receipt = native.load_verified_contract()
        cls.report = native.read(native.CONTRACT_PATH)
        with zipfile.ZipFile(native.FIXTURE) as z:
            cls.witness = json.loads(z.read('lua/ge/extensions/nsjtP35rForest.contract.json'))

    def test_actual_frozen_native_evidence(self):
        self.assertEqual(len(self.report['witnesses']), 6)
        self.assertEqual(len(self.report['observations']), 18)
        self.assertTrue(all(w['convention'] == 'column' and w['native_basis_scale'] == 'unscaled' for w in self.report['witnesses']))
        self.assertEqual(len(self.receipt.source_type_aliases), 35)
        self.assertEqual(len(self.report['source_consumer_classes']), 35)
        self.assertEqual(set(self.report['source_consumer_classes'].values()), {'TSForestItemData'})
        self.assertLess(max(r['basis_error_max'] for r in self.report['observations']), 1e-6)
        self.assertGreater(min(w['wrong_candidate_basis_distance_max'] for w in self.report['witnesses']), .001)

    def test_cannot_accept_hand_authored_passed_or_modified_contract(self):
        w = self.witness['witnesses'][0]
        with self.assertRaises(ValueError): native.transform_record(w['source'], w['canonical_type'], w['placement'], {'status': 'Passed', 'convention': 'column'})
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'contract.json'; fake = copy.deepcopy(self.report); fake['convention'] = 'row'; fake['status'] = 'Passed'
            path.write_text(json.dumps(fake))
            with self.assertRaises(ValueError): native.load_verified_contract(path)

    def test_changed_evidence_or_executable_hash_fails_closed(self):
        original = native.sha
        for target in [native.FIXTURE, native.SESSION/'runtime/beamng.log', native.ENGINE, native.SOURCES['akina']]:
            def changed(path): return '0'*64 if Path(path) == target else original(path)
            with patch.object(native, 'sha', side_effect=changed):
                with self.assertRaises(ValueError): native.load_verified_contract()

    def test_replays_actual_native_candidates_and_preserves_metadata(self):
        for w in self.witness['witnesses']:
            result = native.transform_record(w['source'], w['canonical_type'], w['placement'], self.receipt)
            actual_candidate = next(v['record'] for v in w['variants'] if v['role'] == 'column_candidate')
            np.testing.assert_allclose(result['pos'], actual_candidate['pos'], rtol=0, atol=1e-11)
            np.testing.assert_allclose(result['rotationMatrix'], actual_candidate['rotationMatrix'], rtol=0, atol=1e-14)
            for key, value in w['source'].items():
                if key not in {'type', 'pos', 'rotationMatrix'}: self.assertEqual(result[key], value)
            old = next(v['record'] for v in w['variants'] if v['role'] == 'row_candidate')
            self.assertGreater(max(abs(a-b) for a, b in zip(result['rotationMatrix'], old['rotationMatrix'])), .001)

    def test_nonzero_anchor_positive_negative_yaw_and_local_vertices(self):
        w = next(w for w in self.witness['witnesses'] if w['id'] == 'akagi_5'); src = copy.deepcopy(w['source'])
        for angle in [90., -53., 0.]:
            placement = copy.deepcopy(w['placement']); placement.update(yaw_degrees=angle, source_anchor_xy_m=[7., 11.], translation_xyz_m=[20., 30., 40.])
            result = native.transform_record(src, w['canonical_type'], placement, self.receipt)
            a = math.radians(angle); c, s = math.cos(a), math.sin(a)
            source_native = np.array(src['rotationMatrix']).reshape(3, 3).T
            rotation = np.array([[c, -s, 0.], [s, c, 0.], [0., 0., 1.]])
            vertex = np.array([3.4, -1.2, 2.1])*src['scale']
            reference = rotation @ (source_native @ vertex+np.array(src['pos'])-[7., 11., 0.])+[20., 30., 40.]
            output = np.array(result['rotationMatrix']).reshape(3, 3).T @ vertex+result['pos']
            np.testing.assert_allclose(output, reference, rtol=0, atol=1e-10)
            if angle == 0.: self.assertEqual(result['rotationMatrix'], src['rotationMatrix'])

    def test_invalid_alias_scale_rotation_and_placement_rejected(self):
        w = self.witness['witnesses'][0]
        for key, value in [('scale', float('nan')), ('scale', [1, 2, 1]), ('rotationMatrix', [1, 2, 3]), ('type', 'invented')]:
            src = copy.deepcopy(w['source']); src[key] = value
            with self.assertRaises((ValueError, TypeError)): native.transform_record(src, w['canonical_type'], w['placement'], self.receipt)
        p = copy.deepcopy(w['placement']); p['pitch_degrees'] = 1
        with self.assertRaises(ValueError): native.transform_record(w['source'], w['canonical_type'], p, self.receipt)
        with self.assertRaises(ValueError): native.transform_record(w['source'], 'NSJT_WRONG_TYPE', w['placement'], self.receipt)

    def test_all_original_forest_instances(self):
        aliases = dict(self.receipt.source_type_aliases); placements = native.read(native.PLACEMENTS); counts = {}
        for stage, archive in native.SOURCES.items():
            count = 0; p = placements[stage]; a = math.radians(p['yaw_degrees']); c, s = math.cos(a), math.sin(a)
            with zipfile.ZipFile(archive) as z:
                for entry in native.read(native.REPORTS[stage])['forest_files']:
                    for raw in z.read(entry['source_member']).splitlines():
                        if not raw.strip(): continue
                        src = json.loads(raw); before = copy.deepcopy(src)
                        result = native.transform_record(src, aliases[src['type']], p, self.receipt)
                        expected = []
                        for i in range(0, 9, 3):
                            x, y, zz = src['rotationMatrix'][i:i+3]; expected.extend([c*x-s*y, s*x+c*y, zz])
                        self.assertLessEqual(max(abs(x-y) for x, y in zip(result['rotationMatrix'], expected)), 1e-14)
                        for key in src:
                            if key not in {'pos', 'rotationMatrix', 'type'}: self.assertEqual(result[key], src[key])
                        self.assertEqual(src, before); count += 1
            counts[stage] = count
        self.assertEqual(counts, {'akina': 44024, 'akagi': 25313})

    def test_parser_rejects_native_stop_extra_and_incomplete(self):
        log = (native.SESSION/'runtime/beamng.log').read_text(errors='replace')
        self.assertEqual(len(native._native_rows(log)), 18)
        for changed in [log+'\nP35R_FOREST_STOP|{}', log.replace('P35R_FOREST_CAPTURE_COMPLETE|', 'MISSING|'),
                        log+'\nP35R_FOREST_OBSERVATION|{"id":"unexpected"}']:
            with self.assertRaises(ValueError): native._native_rows(changed)


if __name__ == '__main__': unittest.main()
