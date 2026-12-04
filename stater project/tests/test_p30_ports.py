"""Source-backed P3 port regression tests; no native engine claims."""
import json
from pathlib import Path
import sys
import unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p30_ports as ports


class PortGeometryTests(unittest.TestCase):
    def test_rigid_frame_roundtrip(self):
        xyz=np.array([[1.,2.,3.],[-10.,5.,0.]])
        shifted=ports.rigid_points(xyz,[7,8,9],90)
        np.testing.assert_allclose(ports.rigid_points(shifted-[7,8,9],[0,0,0],-90),xyz,atol=1e-12)
        np.testing.assert_allclose(np.linalg.norm(shifted[1]-shifted[0]),np.linalg.norm(xyz[1]-xyz[0]))

    def test_triangle_box_crossing_without_contained_vertex(self):
        tri=np.array([[-2,0,0],[2,0,0],[0,2,0.]])
        self.assertTrue(ports.triangle_aabb_intersects(tri,[-.1,-.1,-.1],[.1,.1,.1]))
        self.assertFalse(ports.triangle_aabb_intersects(tri,[3,3,3],[4,4,4]))

    def test_boundary_not_aabb_extremum(self):
        # Skew road strip: endpoint recovered from topology rather than min/max XYZ.
        t=np.array([[[0,-2,0],[0,2,0],[20,-2,2]],[[0,2,0],[20,2,2],[20,-2,2]]],float)
        p=ports.terminal_chain(t,np.array([1.,0,.1]),[-1,0,-.1],np.array([0.,0.,0.]))
        np.testing.assert_allclose(p['position_m'],[0,0,0]);self.assertAlmostEqual(p['width_m'],4)
        self.assertLess(p['outward_tangent_unit'][0],0)
        self.assertTrue(all(s['supported'] for s in p['incoming_surface_samples']))

    def test_wrong_boundary_probe_rejected(self):
        tri=np.array([[[0,-2,0],[0,2,0],[20,-2,0]],[[0,2,0],[20,2,0],[20,-2,0]]],float)
        with self.assertRaisesRegex(ValueError,'does not touch'):
            ports.terminal_chain(tri,[1,0,0],[-1,0,0],np.array([5.,0.,0.]))


class ActualOriginalPortTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (ports.ROOT.parent/'Initial D The Arcade Map Ports/gameproject_akagi.zip').exists():
            raise unittest.SkipTest('Private original pilot archives not supplied')
        cls.catalog=ports.build_catalog()

    def test_four_source_qualified_actual_boundaries(self):
        self.assertEqual(len(self.catalog['ports']),4)
        for p in self.catalog['ports']:
            self.assertEqual(p['source_consumer']['collisionType'],'Visible Mesh Final')
            self.assertGreaterEqual(len(p['local']['edge_polyline_m']),3)
            self.assertTrue(p['boundary_triangle_evidence'])
            self.assertTrue(p['qualification']['static_attachable'])
            self.assertFalse(p['qualification']['source_intervention_authorized'])
            np.testing.assert_allclose(np.linalg.norm(p['world']['surface_normal_unit']),1,atol=1e-12)
            self.assertAlmostEqual(np.dot(p['world']['surface_normal_unit'],p['world']['outward_tangent_unit']),0,places=12)

    def test_accepted_world_transform_applied_only_once(self):
        for p in self.catalog['ports']:
            for key in ('position_m','edge_polyline_m','left_edge_m','right_edge_m'):
                np.testing.assert_allclose(np.array(p['local'][key])+p['transform']['translation_m'],p['world'][key],atol=1e-10)
            np.testing.assert_allclose(p['world']['outward_tangent_unit'],p['local']['outward_tangent_unit'])

    def test_real_crown_cannot_be_silently_flattened(self):
        akagi=next(p for p in self.catalog['ports'] if p['id']=='nsjt.port.akagi.start.v1')
        self.assertGreater(akagi['world']['boundary_plane_residual_m'],.04)
        self.assertFalse(akagi['qualification']['single_planar_cross_section_within_1mm'])
        self.assertEqual(len(akagi['world']['edge_polyline_m']),7)
        self.assertTrue(akagi['qualification']['static_attachable'])
        self.assertNotEqual(akagi['world']['surface_center_m'],akagi['world']['position_m'])
        self.assertEqual([s['distance_inside_m'] for s in akagi['world']['incoming_cross_sections']],[0,1,5,10])

    def test_actual_endpoints_not_existing_ai_seed(self):
        previous=json.loads((ports.ROOT/'reports/p1/endpoint_candidates.json').read_text())
        for p in self.catalog['ports']:
            stage=next(s for s in previous['stages'] if s['stage_id']==p['source_stage_id'])
            seed=next(e for e in stage['endpoints'] if e['candidate_zone']==p['terminal_zone'])
            self.assertGreater(np.linalg.norm(np.array(seed['position_m'])-p['local']['position_m']),.9)

    def test_repeat_original_build_deterministic(self):
        self.assertEqual(json.dumps(self.catalog,sort_keys=True),json.dumps(ports.build_catalog(),sort_keys=True))


if __name__=='__main__':unittest.main()
