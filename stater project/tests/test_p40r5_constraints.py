import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r5_constraints import solve_facets

class FacetConstraints(unittest.TestCase):
    xy=np.array([[0,0],[1,0],[0,1],[1,1]],float)
    faces=np.array([[0,1,2],[1,3,2]])
    def test_constraints_reconstruct_a_spike_instead_of_posthoc_acceptance(self):
        z,r=solve_facets(self.xy,self.faces,[0,0,20,0],{0:0,1:0,3:0})
        self.assertIsNotNone(z);self.assertLessEqual(r['maximum_actual_gradient'],1.0000001);self.assertLess(z[2],1)
    def test_edge_feasibility_is_not_facet_feasibility(self):
        z,r=solve_facets(self.xy[:3],self.faces[:1],[0,.8,.8],{0:0,1:.8,2:.8})
        self.assertIsNone(z);self.assertIn('L2-infeasible',r['status'])
    def test_exact_fixed_controls_and_caps(self):
        z,r=solve_facets(self.xy,self.faces,[5,6,6,7],{0:5},upper=[5,5.3,5.3,5.5])
        self.assertIsNotNone(z);self.assertEqual(z[0],5);self.assertLessEqual(z[3],5.5000001)
    def test_infeasible_and_invalid_are_not_success(self):
        z,r=solve_facets(self.xy,self.faces,[0]*4,{0:2},upper=[1]*4);self.assertIsNone(z)
        with self.assertRaises(ValueError):solve_facets(self.xy,self.faces,[float('nan')]*4,{})
        with self.assertRaises(ValueError):solve_facets(self.xy,self.faces,[0]*4,{},maximum_grade=float('nan'))
        with self.assertRaises(ValueError):solve_facets([[0,0],[1,0],[2,0]],[[0,1,2]],[0]*3,{})
        with self.assertRaises(ValueError):solve_facets(self.xy,np.empty((0,3),int),[0]*4,{})
    def test_deterministic_repeat(self):
        a,_=solve_facets(self.xy,self.faces,[0,2,2,0],{0:0})
        b,_=solve_facets(self.xy,self.faces,[0,2,2,0],{0:0});np.testing.assert_array_equal(a,b)
    def test_finite_footprint_cap_is_a_hard_barycentric_constraint(self):
        z,r=solve_facets(self.xy,self.faces,[10]*4,{},extra_linear=(np.array([[.25,.25,.5,0]]),[3.]))
        self.assertIsNotNone(z);self.assertLessEqual(np.array([.25,.25,.5,0])@z,3.0000001)

if __name__=='__main__':unittest.main()
