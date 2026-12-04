from pathlib import Path
import sys,unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r2_refine import refine,screen
from p40r_terrain import SegmentConstraints

class DomainRefinement(unittest.TestCase):
    def setUp(self):
        self.v=np.array([[0,0,0],[4,0,0],[4,4,0],[0,4,0]],float);self.t=np.array([[0,1,2],[0,2,3]])
        self.constraint=SegmentConstraints(np.array([[[1000,0,0],[1000,1,0]]],float))
        self.field=lambda xy:np.sin(xy[:,0])*np.sin(xy[:,1])
    def test_role_zero_errors_cannot_be_relabelled(self):
        a,r=refine(self.v,self.t,[0,1],[0,1],[20,21],self.field,self.constraint,self.constraint,{'far_error_m':.01,'maximum_passes':1})
        self.assertEqual(set(a['roles']),{0,1});self.assertTrue(np.all(a['parent_triangle'][a['roles']==1]==21));self.assertFalse(r['roles_changed'])
        np.testing.assert_array_equal(a['vertices'][:4],self.v)
    def test_budget_is_not_raised_to_force_acceptance(self):
        a,r=refine(self.v,self.t,[0,0],[0,0],[20,21],self.field,self.constraint,self.constraint,{'far_error_m':.01,'maximum_triangles':2})
        self.assertEqual(len(a['triangles']),2);self.assertEqual(r['ordinary_error_gate'],'Blocked');self.assertIn('cap',r['history'][-1]['stop_reason'])
    def test_no_scalar_claim_for_3d_only_domain(self):
        _,r=screen(self.v,self.t,[1,2],self.field,self.constraint,self.constraint)
        self.assertEqual(r['samples'],0);self.assertIn('separate',r['excluded_roles'])

if __name__=='__main__':unittest.main()
