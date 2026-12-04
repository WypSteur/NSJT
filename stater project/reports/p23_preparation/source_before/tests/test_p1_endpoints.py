import math
from pathlib import Path
import sys
import unittest
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p1_endpoints import boundary_edges, cross_section, measure_candidate, probe_boundary, unit, validate_candidate, vertical_hits


def rectangle(z=lambda x,y: 0):
    p=np.array([[x,y,z(x,y)] for x,y in [(0,-4),(20,-4),(20,4),(0,4)]],float)
    return p[[[0,1,2],[0,2,3]]]


class EndpointTests(unittest.TestCase):
    def test_barycentric_rejects_outside_and_degenerate(self):
        self.assertEqual(vertical_hits(rectangle(),[-1,0]),[])
        self.assertEqual(vertical_hits(np.zeros((1,3,3)),[0,0]),[])
        self.assertAlmostEqual(vertical_hits(rectangle(lambda x,y: x*.1+y*.02),[10,1])[0]['point'][2],1.02)

    def test_measured_grade_bank_width_and_direction(self):
        tri=rectangle(lambda x,y: x*.1+y*.02)
        nodes=[[1,0,.1,5.5],[5,0,.5,5.5],[10,0,1,5.5],[19,0,1.9,5.5]]
        start=measure_candidate(tri,nodes,'start'); end=measure_candidate(tri,nodes,'end')
        self.assertTrue(validate_candidate(start,tri)); self.assertTrue(validate_candidate(end,tri))
        self.assertAlmostEqual(start['semantic_surface_horizontal_width_m'],8)
        self.assertAlmostEqual(start['grade_percent'],-10)
        self.assertAlmostEqual(end['grade_percent'],10)
        self.assertAlmostEqual(start['crossfall_percent'],-2)
        self.assertAlmostEqual(end['crossfall_percent'],2)
        self.assertIsNone(start['drivable_width_m'])

    def test_ai_without_geometry_never_fabricates_endpoint(self):
        c=measure_candidate(rectangle(),[[50,50,0,6],[60,60,0,6]],'start')
        self.assertEqual(c['status'],'Unknown'); self.assertIsNone(c['position_m'])

    def test_cross_section_does_not_bridge_separate_decks(self):
        tri=np.concatenate([rectangle(),rectangle(lambda x,y:10)])
        s=cross_section(tri,[10,0,0],[1,0])
        self.assertAlmostEqual(s['horizontal_width_m'],8)
        self.assertAlmostEqual(s['left_edge'][2],0)

    def test_interleaved_nearby_decks_preserve_full_lower_span(self):
        # Regression found by independent QA: sorted intervals interleave by deck.
        for height in (1,4):
            tri=np.concatenate([rectangle(),rectangle(lambda x,y:height)])
            s=cross_section(tri,[10,0,0],[1,0])
            self.assertAlmostEqual(s['horizontal_width_m'],8)
            self.assertAlmostEqual(s['left_edge'][2],0)
            self.assertEqual(s['disconnected_span_count'],2)

    def test_invalid_vectors_and_candidate_rejected(self):
        with self.assertRaises(ValueError):unit([0,0,0])
        tri=rectangle(); c=measure_candidate(tri,[[1,0,0],[10,0,0]],'start')
        c['position_m'][2]=1
        self.assertFalse(validate_candidate(c,tri))

    def test_boundary_probe_reports_mesh_edge_without_clearance_claim(self):
        hit=probe_boundary(boundary_edges(rectangle()),[1,0,0],[-1,0,0])
        self.assertAlmostEqual(hit['distance_along_outward_xy_m'],1)
        self.assertEqual(hit['classification'],'transverse geometric boundary candidate')
        self.assertFalse(hit['external_clearance_verified'])


if __name__=='__main__':unittest.main()
