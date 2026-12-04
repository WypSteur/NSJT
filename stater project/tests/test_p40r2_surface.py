from pathlib import Path
import sys,unittest
import numpy as np
from shapely.geometry import box
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r2_surface import HybridSampler,exact_boundary_snap

class HybridSoilTests(unittest.TestCase):
    def test_explicit_multilayer_soil_ownership_and_hole_rejection(self):
        v=np.array([[0,0,0],[1,0,0],[0,1,0],[0,0,4],[1,0,4],[0,1,4.]])
        s=HybridSampler(v,[[0,1,2],[3,4,5]],roles=[0,1])
        self.assertEqual(s.sample([[.2,.2]])['z'][0],0)
        s=HybridSampler(v,[[0,1,2],[3,4,5]],roles=[0,2])
        r=s.sample([[.2,.2],[5,5]]);self.assertEqual(r['z'][0],4);self.assertFalse(r['valid'][1]);self.assertEqual(r['candidate_count'][0],2)
    def test_vertical_faces_are_retained_but_not_vegetation_surfaces(self):
        s=HybridSampler([[0,0,0],[0,1,0],[0,0,2]],[[0,1,2]],roles=[2])
        self.assertFalse(s.sample([[0,.2]])['valid'][0])
    def test_only_submicrometre_quantization_moves(self):
        v=np.array([[0,-1e-8,0],[1,-1e-8,0],[0,-1,0.]])
        # Reverse to upward triangle orientation.
        corrected,r=exact_boundary_snap(v,[[0,2,1]],box(0,0,1,1))
        self.assertEqual(corrected[0,1],0);self.assertEqual(corrected[2,1],-1);self.assertLessEqual(r['maximum_xy_displacement_m'],1e-6)
    def test_degenerate_geometry_rejects(self):
        with self.assertRaises(ValueError):HybridSampler([[0,0,0],[1,0,0],[2,0,0]],[[0,1,2]])

if __name__=='__main__':unittest.main()
