"""Collector integration tests; fixtures never launch BeamNG."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

TOOLS = Path(__file__).resolve().parents[1]/'tools'
sys.path.insert(0, str(TOOLS))
import p35_collect as c

P34 = Path(r'D:\NotSoJapanToge_RuntimeEvidence\p34_terrain02')
FIXTURE = Path(r'D:\NotSoJapanToge_Geodata\p34\fixture03\nsjt_p34_terrain.zip')


def fixture():
    transform = {'position': [0, 0, 0], 'columns': [[1, 0, 0], [0, 1, 0], [0, 0, 1]]}
    probes = []
    for i, kind in enumerate(('inside', 'outside', 'rotated_only', 'unrotated_only', 'positive_control', 'negative_control')):
        hit = kind in ('inside', 'rotated_only', 'positive_control')
        probes.append({'id': kind, 'kind': kind, 'surface': 'surface', 'start_m': [i*10, 0, 10],
                       'length_m': 20, 'expected_hit': hit, 'plane_z_m': 0 if hit else None,
                       'target': 'surface' if hit else None})
    contract = {'schema': c.SCHEMA, 'mission': '/levels/not_so_japan_toge/main.level.json',
                'surfaces': [{'id': 'surface', 'transform': transform}], 'probes': probes,
                'views': [{'id': 'overhead', 'surface': 'surface', 'position_m': [0, 0, 50],
                           'forward': [0, 0, -1], 'fov_deg': 60}]}
    rows = [{'kind': 'context', 'id': 'native', 'mission': contract['mission']},
            {'kind': 'surface', 'id': 'surface', 'transform': copy.deepcopy(transform)}]
    for probe in probes:
        rows.append({'kind': 'probe', 'id': probe['id'], 'start_m': probe['start_m'], 'length_m': 20,
                     'distance_m': 10 if probe['expected_hit'] else 20, 'target': probe['target']})
    rows.append({'kind': 'camera', 'id': 'overhead', 'source': 'core_camera.finalCameraData',
                 'position_m': [0, 0, 50], 'forward': [0, 0, -1], 'quaternion': [-2**-.5, 0, 0, 2**-.5],
                 'fov_deg': 60, 'applied_frame': 10, 'readback_frame': 12, 'screenshot_sha256': 'image'})
    return contract, rows


def log(rows, complete=True):
    text = '\n'.join('1.000|I|GELua.nsjtP35Terrain.P35| P35_OBSERVATION|'+json.dumps(r) for r in rows)
    return text+('\n2.000|I|GELua.nsjtP35Terrain.P35| P35_CAPTURE_COMPLETE|done' if complete else '')


class P35Collector(unittest.TestCase):
    def test_installed_import_and_complete_branch(self):
        self.assertTrue(callable(c.scene_failures))
        contract, rows = fixture()
        result = c.evaluate_p35(log(rows), contract, {'image'})
        self.assertEqual(result['verdict'], 'Passed')
        self.assertIn('Unknown', result['wheel_contact'])
        self.assertIn('Unknown', result['visual_interpretation'])

    def test_console_echo_and_wrong_producer_do_not_count(self):
        echoed = '1|I|GELua.ui_console.exec| P35_CAPTURE_COMPLETE|done'
        echoed += '\n1|I|GELua.ui_console.exec| P35_OBSERVATION|{"kind":"camera"}'
        self.assertEqual(c.marker_count(echoed, 'p35', 'P35_CAPTURE_COMPLETE'), 0)
        self.assertEqual(c.records(echoed, 'p35', 'P35_OBSERVATION'), [])
        contract, rows = fixture()
        self.assertEqual(c.evaluate_p35(log(rows, False)+'\n'+echoed, contract, {'image'})['verdict'], 'Failed')

    def test_failed_native_transform_is_failed_even_when_capture_complete(self):
        contract, rows = fixture()
        contract['surfaces'][0]['transform']['columns'] = [[0, 1, 0], [-1, 0, 0], [0, 0, 1]]
        result = c.evaluate_p35(log(rows), contract, {'image'})
        self.assertEqual(result['verdict'], 'Failed')
        self.assertTrue(any('transform' in s for s in result['failures']))

    def test_missing_images_fail(self):
        contract, rows = fixture()
        self.assertEqual(c.evaluate_p35(log(rows), contract, set())['verdict'], 'Failed')

    def test_bad_negative_control_and_wrong_hit_height_fail(self):
        for name, distance in (('negative_control', 10), ('positive_control', 9)):
            contract, rows = fixture()
            next(r for r in rows if r['id'] == name)['distance_m'] = distance
            self.assertEqual(c.evaluate_p35(log(rows), contract, {'image'})['verdict'], 'Failed')

    def test_unattributed_ray_is_unknown_not_passed(self):
        contract, rows = fixture()
        next(r for r in rows if r['id'] == 'inside')['target'] = 'Unknown: distance-only'
        self.assertEqual(c.evaluate_p35(log(rows), contract, {'image'})['verdict'], 'Unknown')

    def test_requested_pose_or_same_update_never_replaces_readback(self):
        for key, value in (('readback_frame', 10), ('forward', [0, 1, 0]), ('source', 'requested setter'), ('fov_deg', None)):
            contract, rows = fixture()
            rows[-1][key] = value
            self.assertEqual(c.evaluate_p35(log(rows), contract, {'image'})['verdict'], 'Failed')

    def test_incomplete_collision_contract_rejects_before_evaluation(self):
        contract, rows = fixture()
        contract['probes'] = contract['probes'][:-1]
        with self.assertRaisesRegex(ValueError, 'controls required'):
            c.evaluate_p35(log(rows), contract, {'image'})

    def test_duplicate_observations_fail(self):
        contract, rows = fixture()
        self.assertEqual(c.evaluate_p35(log(rows+[rows[-1]]), contract, {'image'})['verdict'], 'Failed')
        with self.assertRaisesRegex(ValueError, 'Unexpected diagnostic'):
            c.evaluate_p35(log(rows+[{'kind': 'unsupported'}]), contract, {'image'})

    def test_actual_historical_p34_full_cli_and_input_preservation(self):
        session = P34/'session_diagnostic01'
        screenshots = P34/'recovery_diagnostic01/screenshots'
        before = {str(p): c.digest(p) for p in session.rglob('*') if p.is_file()}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with zipfile.ZipFile(FIXTURE) as z:
                (root/'contract.json').write_bytes(z.read('levels/not_so_japan_toge/p34_contract.json'))
            command = [sys.executable, '-B', str(TOOLS/'p35_collect.py'), 'collect', '--protocol', 'p34',
                       '--log', str(session/'runtime/beamng.log'), '--exit', str(session/'exit.local.json'),
                       '--contract', str(root/'contract.json'), '--screenshot-root', str(screenshots), '--output', str(root/'output')]
            process = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(process.returncode, 1, process.stderr)
            result = c.load(root/'output/result.json')
            self.assertEqual(result['native_exit_code'], 0)
            self.assertEqual(result['collection_status'], 'Complete')
            self.assertEqual(result['collection_errors'], [])
            self.assertEqual(result['image_count'], 4)
            self.assertEqual(len(result['diagnostic']['observations']), 9)
            self.assertEqual(sum(r['transform_retained'] for r in result['diagnostic']['transforms']), 2)
            self.assertEqual(result['diagnostic']['verdict'], 'Failed')
            self.assertFalse(result['accepted'])
            with self.assertRaisesRegex(ValueError, 'Fresh output'):
                c.collect(session/'runtime/beamng.log', session/'exit.local.json', root/'contract.json', screenshots, root/'output', 'p34')
        self.assertEqual(before, {str(p): c.digest(p) for p in session.rglob('*') if p.is_file()})

    def test_native_exit_and_collection_error_are_independent(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); (root/'images').mkdir()
            (root/'log').write_text('no logger evidence', encoding='utf-8')
            c.write(root/'exit.json', {'ExitCode': 0}); c.write(root/'contract.json', {'schema': 'bad'})
            result = c.collect(root/'log', root/'exit.json', root/'contract.json', root/'images', root/'out')
            self.assertEqual(result['native_exit_code'], 0)
            self.assertEqual(result['native_process'], 'Exited normally')
            self.assertEqual(result['collection_status'], 'Failed')
            self.assertTrue(result['collection_errors'])
            c.write(root/'exit.json', {'ExitCode': 42})
            result = c.collect(root/'log', root/'exit.json', root/'contract.json', root/'images', root/'out2')
            self.assertEqual(result['native_exit_code'], 42)
            self.assertNotEqual(result['native_process'], 'Exited normally')
            contract, rows = fixture()
            c.write(root/'contract.json', contract)
            (root/'log').write_text(log(rows), encoding='utf-8')
            result = c.collect(root/'log', root/'exit.json', root/'contract.json', root/'images', root/'out3')
            self.assertEqual(result['collection_status'], 'Complete')
            self.assertEqual(result['native_exit_code'], 42)
            self.assertEqual(result['diagnostic']['verdict'], 'Failed')
            self.assertTrue(any('Native process' in f for f in result['diagnostic']['failures']))

    def test_p35_rejects_old_p34_contract(self):
        with zipfile.ZipFile(FIXTURE) as z:
            contract = json.loads(z.read('levels/not_so_japan_toge/p34_contract.json'))
        with self.assertRaisesRegex(ValueError, 'historical P34'):
            c.validate_contract(contract)


if __name__ == '__main__':
    unittest.main()
