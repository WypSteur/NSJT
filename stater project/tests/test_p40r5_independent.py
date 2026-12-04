"""Independent physical-gradient and typed-cap fixtures for the R5 optimizer."""
import sys
import unittest
from pathlib import Path
import numpy as np
import shapely
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r5_constraints import gradient_matrix,solve_facets
from p40r5_adaptive import fixed_path_obstructions,shared_arrangement,topology_report


def physical_gradient(xy,faces,z):
    q=np.c_[xy,z][faces]
    n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
    return -n[:,:2]/n[:,2,None]


class IndependentConstraints(unittest.TestCase):
    def test_general_affine_gradient_and_winding_use_actual_world_axes(self):
        xy=np.array([[0,0],[2,1],[-1,3],[2,4]],float)+[120000,-87000]
        f=np.array([[0,1,2],[1,3,2],[2,1,0]])
        z=1000+.2*(xy[:,0]-120000)-.3*(xy[:,1]+87000)
        matrix=(gradient_matrix(xy,f)@z).reshape(-1,2)
        geometric=physical_gradient(xy,f,z)
        np.testing.assert_allclose(matrix,geometric,atol=2e-13)
        np.testing.assert_allclose(geometric,np.tile([.2,-.3],(3,1)),atol=2e-13)
    def test_diagonal_surface_is_not_accidentally_subject_to_L1_diamond(self):
        xy=np.array([[0,0],[1,0],[0,1]],float);f=np.array([[0,1,2]])
        z,r=solve_facets(xy,f,[0,.6,.6],{0:0,1:.6,2:.6})
        self.assertIsNotNone(z,r)
        self.assertGreater(abs(physical_gradient(xy,f,z)[0]).sum(),1.)
        self.assertLess(np.linalg.norm(physical_gradient(xy,f,z)[0]),1.)
    def test_actual_L2_feasible_gradient_can_fail_conservative_polygon(self):
        xy=np.array([[0,0],[1,0],[0,1]],float);f=np.array([[0,1,2]])
        radius=.997
        axis=[0,radius,0]
        z,r=solve_facets(xy,f,axis,dict(enumerate(axis)))
        self.assertIsNone(z)
        self.assertIn('Conservative',r['infeasibility_scope'])
        self.assertLess(np.linalg.norm(physical_gradient(xy,f,np.array(axis))[0]),1.)
        angle=np.pi/32;diagonal=[0,radius*np.cos(angle),radius*np.sin(angle)]
        z,r=solve_facets(xy,f,diagonal,dict(enumerate(diagonal)))
        self.assertIsNotNone(z,r)
        self.assertLess(np.linalg.norm(physical_gradient(xy,f,z)[0]),1.)
    def test_nonvertex_barycentric_cap_survives_altitude_origin_translation(self):
        xy=np.array([[0,0],[1,0],[0,1]],float);f=np.array([[0,1,2]])
        cap=np.array([[.2,.3,.5]])
        z,r=solve_facets(xy,f,[1000,1003,1003],{0:1000},extra_linear=(cap,[1000.2]))
        self.assertIsNotNone(z,r)
        self.assertLessEqual(float((cap@z)[0]),1000.2000001)
        self.assertEqual(z[0],1000.)
        self.assertLessEqual(np.linalg.norm(physical_gradient(xy,f,z)[0]),1.0000001)
    def test_empty_surface_cannot_pass_vacuously(self):
        with self.assertRaises(ValueError):
            solve_facets([[0,0],[1,0],[0,1]],np.empty((0,3),int),[0,0,0],{})
    def test_uniformly_tiny_but_well_conditioned_facet_is_not_degenerate(self):
        face=np.array([[0,1,2]])
        for scale in (1.,1e-4,1e-8):
            xy=scale*np.array([[0,0],[2,1],[-1,3]],float)
            z=.2*xy[:,0]-.3*xy[:,1]
            np.testing.assert_allclose((gradient_matrix(xy,face)@z).reshape(-1,2),[[.2,-.3]],atol=2e-15)
    def test_connected_path_detects_nonadjacent_control_contradiction(self):
        xy=np.array([[0,0],[1,0],[2,0],[0,1],[1,1],[2,1]],float)
        face=np.array([[0,1,3],[1,4,3],[1,2,4],[2,5,4]])
        report=fixed_path_obstructions(xy,face,{0:0,2:3},
            {0:'protected_road',2:'retained_generated_boundary'})
        self.assertEqual(report['violating_pairs'],1)
        self.assertEqual(report['generated_controls_to_release'],[2])
        self.assertEqual(report['immutable_conflicts'],[])
        self.assertEqual(report['witnesses'][0]['path_indices'],[0,1,2])
        self.assertEqual(report['witnesses'][0]['necessary_path_grade'],1.5)
    def test_connected_path_does_not_invent_shortcut_across_finite_sheet_void(self):
        # A long U-shaped strip: spatially close ends are not adjacent.
        xy=np.array([[0,0],[0,5],[1,0],[1,5],[2,5],[2,.1],[3,5],[3,.1]],float)
        face=np.array([[0,2,1],[2,3,1],[1,3,4],[3,6,4],[4,6,5],[6,7,5]])
        report=fixed_path_obstructions(xy,face,{0:0,5:4},
            {0:'protected_road',5:'finite_P33'})
        self.assertEqual(report['violating_pairs'],0)
        self.assertGreater(4,np.linalg.norm(xy[5]-xy[0]))
    def test_connected_path_never_releases_protected_conflicting_controls(self):
        xy=np.array([[0,0],[1,0],[0,1]],float)
        report=fixed_path_obstructions(xy,np.array([[0,1,2]]),{0:0,1:2},
            {0:'protected_road',1:'finite_P33'})
        self.assertEqual(report['generated_controls_to_release'],[])
        self.assertEqual(report['immutable_conflicts'],[[0,1]])
    def test_shared_arrangement_nodes_numerically_different_finite_boundaries_once(self):
        # This reproduces the category of independently clipped ring/inset
        # boundaries differing by one generated 0.1-micrometre grid step.
        ring=[shapely.box(0,0,1.00000005,2)]
        inset=[shapely.box(1,0,2,1.00000005),shapely.box(1,1,2,2)]
        refs=[np.array([[1,0,0],[2,0,0],[1,1,0]],float),
              np.array([[1,1,0],[2,1,0],[1,2,0]],float)]
        r,i,rr,p,report=shared_arrangement(ring,inset,refs,[11,12])
        cells=r+i
        expected=shapely.union_all([shapely.set_precision(q,1e-7)for q in ring+inset])
        self.assertLess(shapely.union_all(cells).symmetric_difference(expected).area,1e-13)
        self.assertLess(sum(q.area for q in cells)-shapely.union_all(cells).area,1e-13)
        for parent,ref in zip(p,rr):
            np.testing.assert_array_equal(ref,refs[parent-11])
        self.assertEqual(set(p),{11,12})
        self.assertEqual(report['coverage_difference_m2'],0.)
    def test_topology_screen_rejects_internal_free_and_three_face_edges(self):
        xy=np.array([[0,0],[1,0],[1,1],[0,1]],float)
        domain=shapely.box(0,0,1,1)
        self.assertTrue(topology_report(xy,np.array([[0,1,2],[0,2,3]]),domain)['passed'])
        self.assertFalse(topology_report(xy,np.array([[0,1,2]]),domain)['passed'])
        report=topology_report(xy,np.array([[0,1,2],[0,2,3],[0,1,2]]),domain)
        self.assertFalse(report['passed'])
        self.assertEqual(report['overincident_edges'],[[0,2]])


if __name__=='__main__':unittest.main()
