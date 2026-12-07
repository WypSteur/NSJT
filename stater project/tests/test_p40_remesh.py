from pathlib import Path
import sys,unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40_remesh import (remesh_generated,edge_incidence,precision_faces,
                       finite_surface_deviation,choose_common_origin)


class GeneratedRemesh(unittest.TestCase):
    def mesh(self):
        v=np.array([[0,0,0],[4,0,0],[4,4,0],[0,4,0],[2,2,0],[2+1e-8,2,0]],float)
        t=np.array([[0,1,5],[0,5,4],[1,2,5],[2,3,4],[2,4,5],[3,0,4]])
        return v,t,['vertex_'+str(i)for i in range(len(v))]

    def test_disposable_star_retriangulates_without_welding_or_boundary_change(self):
        v,t,ids=self.mesh();before=v.copy();boundary=[(ids[a],ids[b])for(a,b),fs in edge_incidence(t).items()if len(fs)==1]
        w,f,r=remesh_generated(v,t,ids,protected_vertex_ids=ids[:4],required_edges=boundary,
            origin=[0,0,0],maximum_grade=1,maximum_design_deviation_m=0)
        np.testing.assert_array_equal(w,before);np.testing.assert_array_equal(v,before)
        self.assertLess(len(f),len(t));self.assertTrue(r['steps']);self.assertFalse(r['remaining_precision_faces'])
        self.assertEqual(finite_surface_deviation(v,t,f),0)
        self.assertEqual({e for e,a in edge_incidence(t).items()if len(a)==1},{e for e,a in edge_incidence(f).items()if len(a)==1})

    def test_required_edge_is_not_collapsed_or_deleted_to_make_export_pass(self):
        v=np.array([[0,0,0],[1,0,0],[1+1e-8,0,0],[0,2,0]],float)
        t=np.array([[0,1,3],[1,2,3]]);ids=['a','b','c','d']
        w,f,r=remesh_generated(v,t,ids,protected_vertex_ids=ids,required_edges=[('b','c')],
            origin=[0,0,0],maximum_grade=1,maximum_design_deviation_m=.001)
        np.testing.assert_array_equal(w,v);np.testing.assert_array_equal(f,t)
        self.assertEqual(len(r['immutable_precision_obstructions']),1)
        self.assertFalse(r['production_ready'])

    def test_common_frame_preserves_microedge_without_moving_protected_anchors(self):
        v=np.array([[10000,3000,675],[10001,3000,675],[10001+1e-8,3000,675],[10000,3002,675]],float)
        t=np.array([[0,1,3],[1,2,3]]);before=v.copy()
        o,r=choose_common_origin(v,t,required_edges=[(1,2)],baseline_origin=[10000,3000,675])
        self.assertEqual(len(precision_faces(v,t,o)[0]),0)
        self.assertEqual(r['initial_precision_failures'],1)
        np.testing.assert_array_equal(v,before)

    def test_protected_generated_points_cannot_be_removed_as_disposable(self):
        v,t,ids=self.mesh();w,f,r=remesh_generated(v,t,ids,protected_vertex_ids=ids,
            origin=[0,0,0],maximum_grade=1,maximum_design_deviation_m=.001)
        np.testing.assert_array_equal(f,t);self.assertTrue(r['remaining_precision_faces'])

    def test_remesh_determinism_and_finite_design_error_are_independent_gates(self):
        v,t,ids=self.mesh();v[4:,2]=[0,.01]
        _,f,r=remesh_generated(v,t,ids,origin=[0,0,0],maximum_grade=1,maximum_design_deviation_m=0)
        # Height separation makes the vertices distinct in declared XYZ float32;
        # no coordinate/height weld can be nominated by XY proximity alone.
        np.testing.assert_array_equal(f,t)
        v,t,ids=self.mesh()
        a=remesh_generated(v,t,ids,origin=[0,0,0],maximum_grade=1,maximum_design_deviation_m=0)
        b=remesh_generated(v,t,ids,origin=[0,0,0],maximum_grade=1,maximum_design_deviation_m=0)
        np.testing.assert_array_equal(a[1],b[1]);self.assertEqual(a[2],b[2])


if __name__=='__main__':unittest.main()
