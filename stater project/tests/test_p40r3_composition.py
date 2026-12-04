import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r3_composition import review,finite_distance,append_coverage


class CompositionRegression(unittest.TestCase):
    def fixture(self):
        v=np.array([[0,0,0],[1,0,0],[0,1,0],[3,0,0],[4,0,0],[3,1,0]],float)
        r=dict(vertices=v,triangles=np.array([[0,1,2],[3,4,5]]),roles=np.array([0,3]),input_triangle=np.array([0,0]))
        return r,v[:3].copy(),np.array([[0,1,2]]),v[3:].copy(),np.array([[0,1,2]])
    def test_exact_parent_and_coverage(self):
        self.assertEqual(review(*self.fixture())['component_regression_gate'],'Passed')
    def test_small_vertical_change_fails(self):
        r,*args=self.fixture();r['vertices'][0,2]=.001
        self.assertEqual(review(r,*args)['component_regression_gate'],'Blocked')
    def test_missing_inherited_surface_fails(self):
        r,*args=self.fixture();r['triangles']=r['triangles'][1:];r['roles']=r['roles'][1:];r['input_triangle']=r['input_triangle'][1:]
        self.assertEqual(review(r,*args)['missing_inherited_parents'],[0])
    def test_winding_regression_fails(self):
        r,*args=self.fixture();r['triangles'][0]=r['triangles'][0,::-1]
        self.assertEqual(review(r,*args)['reversed_faces'],1)

    def test_negative_parent_cannot_alias_last_reference(self):
        r,*args=self.fixture();r['input_triangle'][0]=-1
        with self.assertRaises(ValueError):review(r,*args)
    def test_finite_vertical_wall_distance(self):
        q=np.array([[[0,0,0],[1,0,0],[0,0,25]]],float)
        self.assertAlmostEqual(finite_distance([[.2,.08,4]],q)[0],.08)
        self.assertGreater(finite_distance([[2,0,4]],q)[0],1.)

    def test_append_preserves_nearby_distinct_internal_vertices(self):
        v=np.array([[0,0,0],[1,0,0],[0,1,0],[.2,.2,1],[.2+1e-9,.2,1],[.2,.2+1e-9,1.001]],float)
        old=dict(vertices=v,triangles=np.array([[0,1,2],[3,4,5]]),owners=np.array([0,0]),roles=np.array([0,0]),parent_triangle=np.array([0,1]))
        cv=np.array([[1,0,0],[2,0,0],[1,1,0]],float)
        a,_=append_coverage(old,cv,[[0,1,2]])
        np.testing.assert_array_equal(a['vertices'][:len(v)],v)
        self.assertTrue(any(np.array_equal(f,[3,4,5]) for f in a['triangles']))

    def test_new_boundary_point_splits_only_incident_old_parent(self):
        v=np.array([[0,0,0],[2,0,0],[0,2,0]],float)
        old=dict(vertices=v,triangles=np.array([[0,1,2]]),owners=np.array([0]),roles=np.array([0]),parent_triangle=np.array([0]))
        cv=np.array([[0,0,0],[1,0,0],[2,0,0],[1,-1,0]],float);ct=np.array([[0,3,1],[1,3,2]])
        a,r=append_coverage(old,cv,ct)
        self.assertEqual(r['subdivided_boundary_edges'],1)
        self.assertEqual(review(a,v,old['triangles'],cv,ct)['component_regression_gate'],'Passed')

    def test_external_coverage_rejects_actual_interior_overlap(self):
        v=np.array([[0,0,0],[1,0,0],[0,1,0]],float)
        old=dict(vertices=v,triangles=np.array([[0,1,2]]),owners=np.array([0]),roles=np.array([0]),parent_triangle=np.array([0]))
        with self.assertRaises(ValueError):append_coverage(old,v,[[0,1,2]])

if __name__=='__main__':unittest.main()
