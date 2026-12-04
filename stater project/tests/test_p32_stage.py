import copy
import json
from pathlib import Path
import sys
import unittest
import zipfile
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import p32_stage as s
from p1_geometry import load_scene_records, scene_transform, apply_transform


class PlacementTests(unittest.TestCase):
    def setUp(self):
        self.p = {'yaw_degrees': 90, 'translation_xy_m': [10, 20], 'source_anchor_xy_m': [2, 3], 'scale': 1}

    def test_anchor_yaw_sign_and_z_exact(self):
        self.assertEqual(s.point([2, 3, 1130], self.p), [10., 20., 1130])
        np.testing.assert_allclose(s.point([3, 3, 668.01685], self.p), [10, 21, 668.01685])
        self.assertIsInstance(s.point([3, 3, 1130], self.p)[2], int)
        self.assertEqual(np.signbit(s.point([3, 3, -0.0], self.p)[2]), True)

    def test_rejects_unauthorized_or_nonfinite(self):
        for patch in ({'scale': .999}, {'scale': True}, {'translation_z_m': 0}, {'pitch_degrees': 0},
                      {'translation_xy_m': [0, 0, 0]}, {'yaw_degrees': float('nan')}):
            with self.subTest(patch=patch), self.assertRaises(ValueError): s.validate_placement({**self.p, **patch})

    def test_source_rotation_left_composition_preserves_grade_bank(self):
        r = [1, 0, 0, 0, .8, -.6, 0, .6, .8]
        result = np.array(s.rotation(r, self.p)).reshape(3, 3)
        np.testing.assert_allclose(result[2], np.array(r).reshape(3, 3)[2])
        np.testing.assert_allclose(result.T @ result, np.eye(3), atol=1e-12)
        np.testing.assert_allclose(result, s.yaw_matrix(self.p) @ np.array(r).reshape(3, 3))

    def test_terrain_fail_closed_and_no_replacement(self):
        terrain = {'class': 'TerrainBlock', 'position': [1, 2, -155], 'terrainFile': 'original.ter'}
        out, status = s.transform_record(terrain, self.p)
        self.assertIsNone(out); self.assertEqual(status['status'], 'Blocked')
        self.assertEqual(terrain['terrainFile'], 'original.ter')
        out, status = s.transform_record(terrain, {**self.p, 'yaw_degrees': 0})
        self.assertEqual(out['position'][2], -155)
        self.assertEqual(out['terrainFile'], terrain['terrainFile'])

    def test_omitted_defaults_class_specific_and_no_matrix_guess(self):
        row = {'class': 'TSStatic', 'shapeName': 'original.dae', 'collisionType': 'Visible Mesh Final'}
        self.assertEqual(s.transform_record(row, self.p)[1]['status'], 'Blocked')
        defaults = {'TSStatic': {'position': [0, 0, 0], 'evidence': 'observed native witness'}}
        self.assertIn('rotation', s.transform_record(row, self.p, defaults=defaults)[1]['reason'])
        row['rotationMatrix'] = np.eye(3).ravel().tolist()
        out, status = s.transform_record(row, self.p, defaults=defaults)
        self.assertEqual(out['collisionType'], row['collisionType'])
        self.assertEqual(s.transform_record({'class': 'SpawnSphere'}, self.p, defaults=defaults)[1]['status'], 'Blocked')

    def test_decalroad_four_components_only(self):
        row = {'class': 'DecalRoad', 'position': [2, 3, 9], 'nodes': [[3, 3, 5, 6], [2, 4, 4, 7]]}
        out, _ = s.transform_record(row, self.p)
        self.assertEqual([n[2:] for n in out['nodes']], [[5, 6], [4, 7]])
        with self.assertRaises(ValueError): s.transform_record({**row, 'nodes': [[1, 2, 3, 4, 5, 0, 0, 1]]}, self.p)

    def test_forest_metadata_not_deduplicated(self):
        row = {'pos': [2, 3, 5], 'rotationMatrix': np.eye(3).ravel().tolist(), 'ctxid': 12, 'scale': 1.2, 'type': 'source'}
        out = s.transform_forest(row, self.p)
        self.assertEqual(out['pos'], [10, 20, 5])
        self.assertEqual({k: v for k, v in row.items() if k not in ('pos', 'rotationMatrix')}, {k: v for k, v in out.items() if k not in ('pos', 'rotationMatrix')})
        self.assertEqual(row['pos'], [2, 3, 5])

    def test_fit_unit_scale_reverse_ambiguity(self):
        a = np.array([[0, 0], [10, 0], [10, 10], [0, 12], [0, 25.]])
        r = np.array([[0, -1], [1, 0]])
        b = a @ r.T + [50, 100]
        fit = s.rigid_fit(a, b)
        self.assertAlmostEqual(fit['yaw_degrees'], 90)
        self.assertAlmostEqual(fit['rms_residual_m'], 0)
        scaled = s.rigid_fit(a, b * 2)
        self.assertGreater(scaled['rms_residual_m'], 1)
        self.assertEqual(scaled['scale'], 1)
        hypotheses = s.road_hypotheses(a, b)
        self.assertEqual(len(hypotheses), 2)
        self.assertEqual(hypotheses[0]['independent_semantic_correspondences'], 0)

    def test_collinear_anchor_rejection(self):
        with self.assertRaises(ValueError): s.rigid_fit([[0, 0], [1, 0], [2, 0]], [[5, 0], [6, 0], [7, 0]])

    def test_actual_scene_relative_geometry_no_z_change(self):
        source = Path(r'D:\Initial D The Arcade Map Ports\gameproject_akina_day_dry.zip')
        if not source.exists(): self.skipTest('Private source not supplied')
        with zipfile.ZipFile(source) as z:
            rows = load_scene_records(z)
        chosen = [r for r in rows if r['class'] == 'TSStatic' and 'position' in r and 'rotationMatrix' in r][:20]
        self.assertGreater(len(chosen), 2)
        points = np.array([[0., 0, 0], [1, 2, 3], [-3, 5, 8]])
        for row in chosen:
            out, status = s.transform_record(row, self.p)
            old_vertices = apply_transform(points, scene_transform(row))
            new_vertices = apply_transform(points, scene_transform(out))
            expected = np.array([s.point(p.tolist(), self.p) for p in old_vertices])
            np.testing.assert_allclose(new_vertices, expected, rtol=0, atol=1e-9)
            np.testing.assert_array_equal(old_vertices[:, 2], new_vertices[:, 2])
            self.assertEqual(out.get('collisionType'), row.get('collisionType'))
            self.assertEqual(out.get('scale'), row.get('scale'))

    def test_complete_actual_disposition_and_terrain_blocks(self):
        path=s.ROOT/'reports/p32_stages01/geographic_transform_audit.local.json'
        if not path.exists(): self.skipTest('Private generated geographic audit not supplied')
        report=json.loads(path.read_text())
        expected={'akina':(1047,44024,744),'akagi':(1401,25313,611)}
        for stage in report['stages']:
            count,forest,dae=expected[stage['id']]
            self.assertEqual(len(stage['scene_records']),count)
            self.assertEqual(len({r['source'] for r in stage['scene_records']}),count)
            self.assertEqual(sum(r['count'] for r in stage['forest_partitions']),forest)
            self.assertEqual(len(stage['source_DAE']),dae)
            self.assertEqual(stage['rotated_release'],'BLOCKED')
            terrain=[r for r in stage['scene_records'] if r['class']=='TerrainBlock']
            self.assertEqual(len(terrain),1)
            self.assertIsNone(terrain[0]['generated_analysis'])
            self.assertEqual(terrain[0]['status']['status'],'Blocked')

    def test_actual_road_invariant_payloads_and_no_z_drift(self):
        path=s.ROOT/'reports/p32_stages01/road_invariants.local.json'
        if not path.exists(): self.skipTest('Private actual-source invariant report not supplied')
        report=json.loads(path.read_text())
        self.assertEqual(sum(c['triangles_checked'] for c in report['checks']),1456)
        for check in report['checks']:
            self.assertTrue(check['all_vertex_Z_exact'])
            self.assertEqual(check['source_collisionType'],'Visible Mesh Final')
            self.assertLess(check['maximum_edge_length_difference_m'],1e-8)

    def test_osm_route_connectivity_rejects_gaps(self):
        class Frame:
            def to_local(self,x,y):return x,y
        raw={'elements':[{'type':'node','id':i,'lon':i,'lat':0} for i in (1,2,3,4)]+
             [{'type':'way','id':1,'nodes':[1,2],'tags':{'ref':'33'}},
              {'type':'way','id':2,'nodes':[3,4],'tags':{'ref':'33'}}]}
        with self.assertRaises(ValueError):s.connected_reference_road(raw,'33',[1,0],[4,0],Frame())

    def test_turning_features_do_not_invent_named_landmarks(self):
        road=[[0,0],[100,0],[110,20],[100,40],[0,40]]
        curves=s.curvature_features(road,spacing=5,window=20,threshold_degrees=60)
        self.assertGreaterEqual(len(curves),1)
        self.assertTrue(all(set(c)=={'distance_along_m','position_xy','signed_turn_degrees'} for c in curves))


if __name__ == '__main__': unittest.main()
