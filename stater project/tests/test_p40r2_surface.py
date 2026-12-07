from pathlib import Path
import sys,unittest
import numpy as np
from shapely.geometry import box
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r2_surface import HybridSampler,exact_boundary_snap
from p40_export import mesh_fingerprint

def sampler(v,t,roles=None,branches=None):
    branches=branches or ['only']*len(t)
    contract={'schema':'nsjt-generated-soil-contract/2','geometry_fingerprint':mesh_fingerprint(v,t),
              'generated_branches':{key:{'qualified_soil':True}for key in branches}}
    return HybridSampler(v,t,roles=roles,branch_ids=branches,semantic_contract=contract)

class HybridSoilTests(unittest.TestCase):
    def test_explicit_multilayer_soil_ownership_and_hole_rejection(self):
        v=np.array([[0,0,0],[1,0,0],[0,1,0],[0,0,4],[1,0,4],[0,1,4.]])
        s=sampler(v,[[0,1,2],[3,4,5]],roles=[0,1])
        self.assertEqual(s.sample([[.2,.2]],['only'])['z'][0],0)
        s=sampler(v,[[0,1,2],[3,4,5]],roles=[0,2])
        r=s.sample([[.2,.2],[5,5]],['only','only']);self.assertTrue(r['ambiguous'][0]);self.assertFalse(r['valid'].any());self.assertEqual(r['candidate_count'][0],2)
        s=sampler(v,[[0,1,2],[3,4,5]],roles=[0,2],branches=['lower','upper'])
        r=s.sample([[.2,.2],[.2,.2]],['lower','upper']);np.testing.assert_equal(r['z'],[0,4])
    def test_vertical_faces_are_retained_but_not_vegetation_surfaces(self):
        s=sampler([[0,0,0],[0,1,0],[0,0,2]],[[0,1,2]],roles=[2])
        self.assertFalse(s.sample([[0,.2]],['only'])['valid'][0])
    def test_only_submicrometre_quantization_moves(self):
        v=np.array([[0,-1e-8,0],[1,-1e-8,0],[0,-1,0.]])
        # Reverse to upward triangle orientation.
        corrected,r=exact_boundary_snap(v,[[0,2,1]],box(0,0,1,1))
        self.assertEqual(corrected[0,1],0);self.assertEqual(corrected[2,1],-1);self.assertLessEqual(r['maximum_xy_displacement_m'],1e-6)
    def test_degenerate_geometry_rejects(self):
        with self.assertRaises(ValueError):sampler([[0,0,0],[1,0,0],[2,0,0]],[[0,1,2]])

if __name__=='__main__':unittest.main()
