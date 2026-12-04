from pathlib import Path
import sys,unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r2_harmonic import solve_band
from p40r_terrain import SegmentConstraints

class HarmonicBand(unittest.TestCase):
    def setUp(self):
        self.v=np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[.5,.5,20]],float);self.t=np.array([[0,1,4],[1,2,4],[2,3,4],[3,0,4]])
        self.source=SegmentConstraints(np.array([[[0,0,0],[0,1,0]]],float),upper_exterior_ownership=True);self.road=SegmentConstraints(np.array([[[100,0,0],[100,1,0]]],float))
    def test_actual_interior_fairing_preserves_outer_controls_and_topology(self):
        v,r,m=solve_band(self.v,self.t,[0]*4,self.source,self.road)
        self.assertAlmostEqual(v[4,2],0);np.testing.assert_array_equal(v[:4],self.v[:4]);self.assertEqual(m['triangles_added'],0);self.assertLess(m['maximum_discrete_weighted_mean_residual_m'],1e-12);self.assertEqual(set(r),{4})
    def test_incompatible_source_road_control_is_rejected_without_average(self):
        road=SegmentConstraints(np.array([[[0,0,50],[0,1,50]]],float));v,r,m=solve_band(self.v,self.t,[0]*4,self.source,road)
        self.assertEqual(m['construction_gate'],'Blocked');self.assertEqual(m['fixed_control_conflicts'],2);np.testing.assert_array_equal(v[[0,3]],self.v[[0,3]])
    def test_other_sheet_vertices_are_fixed(self):
        v,r,m=solve_band(self.v,self.t,[0,1,0,0],self.source,self.road)
        np.testing.assert_array_equal(v[self.t[1]],self.v[self.t[1]]);self.assertEqual(r[1],1)

if __name__=='__main__':unittest.main()
