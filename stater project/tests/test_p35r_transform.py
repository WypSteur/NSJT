"""Regression against actual frozen native bases and original source records."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import unittest
import zipfile

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import p35_world as old
import p35r_transform as fixed

DATA = Path(r'D:\NotSoJapanToge_Geodata\p35i')
SESSION = Path(r'D:\NotSoJapanToge_RuntimeEvidence\p35i_runtime01\session_integrated01')


class SceneRotationRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pins = json.loads((DATA / 'failure_qa_basis01/input_hashes.json').read_text())
        # QA uses a flat path->digest object. Do not accept mutated evidence.
        for filename, digest in pins.items():
            with Path(filename).open('rb') as stream:
                if hashlib.file_digest(stream, 'sha256').hexdigest() != digest:
                    raise AssertionError('Frozen evidence changed: ' + filename)
        result = old.load(SESSION / 'diagnostic_collection/result.json')
        cls.observed = {r['id']: r for r in result['observations'] if r['kind'] == 'object'}
        cls.contract = old.load(DATA / 'release01/runtime_contract.json')
        cls.ledger = old.load(DATA / 'release01/source_disposition.json')
        cls.placements = old.load(old.CANDIDATE / 'placements.json')
        cls.sources = {}
        for stage, label in old.SOURCES.items():
            with zipfile.ZipFile(old.SOURCE / (label + '.zip')) as z:
                cls.sources[stage] = {r['_member'] + ':' + str(r['_line']): r
                                      for r in old.load_scene_records(z)}

    def test_native_capture_proves_column_triplet_storage(self):
        checked = 0
        for row in self.contract['objects']:
            if 'rotationMatrix' not in row:
                continue
            native_columns = np.array(self.observed[row['id']]['transform']['columns'][:3])
            np.testing.assert_allclose(native_columns,
                                       np.array(row['rotationMatrix']).reshape(3, 3), atol=3e-8, rtol=0)
            checked += 1
        self.assertEqual(checked, 2384)

    def test_actual_source_relative_bases_preserved_for_every_active_source_static(self):
        counts = {'akina': 0, 'akagi': 0}
        for row in self.ledger:
            if row['class'] != 'TSStatic' or row.get('effective_position') is None:
                continue
            stage = row['stage']; source = self.sources[stage][row['source']]
            raw = source.get('rotationMatrix', np.eye(3).ravel().tolist())
            p = self.placements[stage]
            encoded = fixed.scene_rotation(raw, p)
            # Independent direct vector rotation, rather than calling encode/decode.
            angle = np.deg2rad(p['yaw_degrees']); c, s = np.cos(angle), np.sin(angle)
            R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
            columns = np.array(raw).reshape(3, 3)
            actual = np.array(encoded).reshape(3, 3)
            np.testing.assert_allclose(actual, columns @ R.T, atol=1e-15, rtol=0)
            np.testing.assert_allclose(actual @ actual.T, columns @ columns.T, atol=1e-15, rtol=0)
            counts[stage] += 1
        self.assertEqual(counts, {'akina': 1004, 'akagi': 1350})

    def test_asymmetric_source_rejects_naive_transpose_of_old_output(self):
        p = dict(self.placements['akagi'], yaw_degrees=90.)
        # Source basis: +90 around X, stored as column vectors.
        source = [1, 0, 0, 0, 0, 1, 0, -1, 0]
        actual = np.array(fixed.scene_rotation(source, p)).reshape(3, 3)
        expected_columns = np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]])
        np.testing.assert_allclose(actual, expected_columns, atol=1e-15)
        R = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1]])
        naive = (R @ np.array(source).reshape(3, 3)).T
        self.assertGreater(np.max(np.abs(naive - actual)), 0.9)

    def test_adapter_only_changes_orientation_preserves_omissions_and_inputs(self):
        p = self.placements['akina']
        source = {'class': 'TSStatic', 'position': [1, 2, 3], 'scale': [2, 3, 4]}
        canonical = dict(source, name='test', shapeName='/canonical.dae')
        original = copy.deepcopy((source, canonical))
        evidence = {'TSStatic': {'rotationMatrix': np.eye(3).ravel().tolist()}}
        legacy, used = old.spatial_record(canonical, source, p, evidence)
        out, new_used = fixed.spatial_record(canonical, source, p, evidence)
        self.assertEqual(used, new_used)
        self.assertNotIn('collisionType', out)
        self.assertEqual({k: v for k, v in out.items() if k != 'rotationMatrix'},
                         {k: v for k, v in legacy.items() if k != 'rotationMatrix'})
        self.assertEqual((source, canonical), original)
        with self.assertRaisesRegex(ValueError, 'Unobserved missing rotation'):
            fixed.spatial_record(canonical, source, p, {})

    def test_invalid_matrix_shapes_nonfinite_and_stage_scaling_reject(self):
        for value in ([0] * 8, [[1, 0, 0]] * 3, [float('nan')] * 9):
            with self.assertRaises(ValueError): fixed.decode_scene_basis(value)
        for value in ([0] * 9, [[float('inf')] * 3] * 3):
            with self.assertRaises(ValueError): fixed.encode_scene_basis(value)
        with self.assertRaises(ValueError):
            fixed.scene_rotation(np.eye(3).ravel(), dict(self.placements['akina'], scale=2))

    def test_zero_yaw_keeps_authored_precision_and_does_not_normalize(self):
        authored = [0.999999881, 0, 0, 0, 0.999999821, 0, 0, 0, 0.999999881]
        p = dict(self.placements['akina'], yaw_degrees=0.)
        self.assertEqual(fixed.scene_rotation(authored, p), authored)


if __name__ == '__main__': unittest.main()
