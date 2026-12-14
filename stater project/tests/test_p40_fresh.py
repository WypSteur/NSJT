import sys
import unittest
from pathlib import Path
import numpy as np
from shapely.geometry import box

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40_hybrid import (fresh_boundary_graph,finite_transition_strip,fresh_source_contacts,
                        finite_clearance_limits,bounded_geographic_design)
from p40r_terrain import construct_from_boundaries
from p40_surfaces import SurfaceRegistry


class FreshLandscape(unittest.TestCase):
    def test_new_shared_cells_preserve_finite_road_and_repeat_without_old_mesh(self):
        road=np.array([[0,0,0],[1,0,.1],[1,1,.1],[0,1,0],[0,0,0]],float)
        target=lambda branch,p:p[:,0]*.1
        graph,report,soil=fresh_boundary_graph(box(-2,-2,3,3),road,target,'7'*64,cell_size=1)
        repeat,_,_=fresh_boundary_graph(box(-2,-2,3,3),road,target,'7'*64,cell_size=1)
        self.assertEqual(graph.seal(),repeat.seal())
        self.assertEqual(report['historical_generated_faces_used'],0)
        self.assertAlmostEqual(soil.area,24)
        mesh,proof=construct_from_boundaries(graph,target,config={'soft_fit_is_acceptance':False})
        self.assertTrue(proof['construction_qualified'])
        self.assertTrue(proof['protected_vertices_exact'])
        self.assertEqual(proof['missing_required_edges'],[])
        self.assertLess(np.max(abs(mesh['vertices'][:,2]-.1*mesh['vertices'][:,0])),1e-7)

    def test_finite_3d_strip_does_not_flatten_two_heights_at_same_xy(self):
        first=np.array([[0,0,0],[0,1,1],[0,2,0]],float)
        second=first+[0,0,2]
        component=finite_transition_strip(first,second,['a','b','c'],['d','e','f'],identity='bank')
        self.assertEqual(len(component.triangles),4)
        self.assertFalse(component.contract()['scalar_heightfield_required'])
        self.assertTrue(np.array_equal(component.vertices[:3],first))
        self.assertTrue(np.array_equal(component.vertices[3:],second))
        self.assertNotEqual(component.local_qualification['clearance'],'Passed')

    def test_folded_road_chart_and_unmatched_transition_stations_reject(self):
        folded=np.array([[0,0,0],[1,1,0],[0,1,1],[1,0,1],[0,0,0]],float)
        with self.assertRaises(ValueError):
            fresh_boundary_graph(box(-2,-2,3,3),folded,lambda b,p:p[:,0]*0,'7'*64)
        with self.assertRaises(ValueError):
            finite_transition_strip(np.zeros((2,3)),np.zeros((3,3)),['a','b'],['c','d','e'],identity='bad')

    def test_inactive_reference_never_excludes_or_supplies_soil_but_raised_obstacle_blocks(self):
        r=SurfaceRegistry(activation_review={'reviewed':True})
        source=np.array([[[0,.5,-1],[1,.5,1],[0,.5,1]]],float)
        evidence={'reviewed':True,'basis':'Fixture finite obstacle','reference':'fixture'}
        r.register('inactive',source,branch_id='inactive',role='ground',
            record={'collisionType':'None','isRenderEnabled':False},evidence=evidence)
        mesh={'vertices':np.array([[0,0,0],[2,0,0],[0,2,0]],float),'triangles':np.array([[0,1,2]])}
        self.assertEqual(fresh_source_contacts(mesh,r)['physical_critical'],0)
        r.register('raised',source,branch_id='raised',role='obstacle',
            record={'collisionType':'Visible Mesh Final','isRenderEnabled':True},evidence=evidence)
        report=fresh_source_contacts(mesh,r)
        self.assertGreater(report['physical_critical'],0)
        self.assertFalse(report['inactive_geometry_used_as_support'])
        self.assertTrue(np.array_equal(mesh['vertices'][:,2],[0,0,0]))

    def test_exact_finite_caps_constrain_folded_raised_obstacles_and_ignore_disabled_mesh(self):
        r=SurfaceRegistry(activation_review={'reviewed':True})
        # A downward-facing surface plus a vertical surface: neither may be
        # discarded because it is not role0/upward soil.
        obstacle=np.array([[[0,0,2],[0,2,2],[2,0,2]],[[.5,0,1],[.5,1,1],[.5,0,4]]],float)
        r.register('obstacle',obstacle,branch_id='obstacle',role='obstacle',
            record={'collisionType':'Visible Mesh Final','isRenderEnabled':False},
            evidence={'reviewed':True,'basis':'Finite fixture obstacle','reference':'fixture'})
        v=np.array([[0,0,0],[2,0,0],[0,2,0]],float);t=np.array([[0,1,2]])
        (matrix,caps),proof=finite_clearance_limits(v,t,r,clearance_m=.025)
        self.assertGreater(proof['vertical_obstacle_constraints'],0)
        self.assertTrue(np.all(matrix@np.zeros(3)<=caps))
        self.assertTrue(np.any(matrix@np.full(3,3)>caps))
        self.assertTrue(np.allclose(matrix.sum(1),1))
        disabled=SurfaceRegistry(activation_review={'reviewed':True})
        disabled.register('inactive',obstacle,branch_id='inactive',role='ground',record={'collisionType':'None'})
        (empty,_),_=finite_clearance_limits(v,t,disabled)
        self.assertEqual(empty.shape,(0,3))

    def test_generated_design_halo_is_explicit_bounded_and_preserves_finite_reference(self):
        def reference(branch,p):
            z=p[:,0]*.1+p[:,1]*.2
            return np.where(p[:,0]<=2,z,np.nan)
        target,evidence=bounded_geographic_design(reference,box(-2,-2,4,4),spacing_m=1,maximum_extension_m=1.5)
        p=np.array([[1,1,0],[3,1,0]],float)
        self.assertTrue(np.allclose(target('soil',p),[.3,.5]))
        self.assertTrue(evidence['used'])
        with self.assertRaises(ValueError):target('soil',np.array([[7,1,0]],float))

    def test_explicit_upper_branch_preserves_separate_lower_plane_and_does_not_infer_ownership(self):
        r=SurfaceRegistry(activation_review={'reviewed':True})
        q=np.array([[[0,0,2],[2,0,2],[0,2,2]]],float)
        r.register('plane',q,branch_id='lower-plane',role='ground',record={'collisionType':'Visible Mesh Final'})
        v=q[0].copy();v[:,2]=0;t=np.array([[0,1,2]])
        (a,b),_=finite_clearance_limits(v,t,r,branch_orders={'lower-plane':'above'})
        self.assertTrue(np.all(a@np.full(3,3)<=b))
        self.assertTrue(np.any(a@np.full(3,1)>b))
        with self.assertRaises(ValueError):finite_clearance_limits(v,t,r,branch_orders={'lower-plane':'nearest'})

    def test_overlapping_xy_ground_branches_do_not_automatically_clip_or_cap_new_soil(self):
        r=SurfaceRegistry(activation_review={'reviewed':True})
        q=np.array([[[0,0,0],[2,0,0],[0,2,0]]],float)
        for name,z in [('lower',0),('upper',100)]:
            original=q+[0,0,z]
            r.register(name,original,branch_id=name,role='ground',record={'collisionType':'Visible Mesh Final'})
        v=q[0]+[0,0,50];t=np.array([[0,1,2]])
        (a,_),proof=finite_clearance_limits(v,t,r)
        self.assertEqual(a.shape,(0,3))
        self.assertEqual(len(proof['interfaces_without_implicit_height_order']),2)
        self.assertEqual(fresh_source_contacts({'vertices':v,'triangles':t},r)['physical_critical'],0)

    def test_clearance_margin_tapers_to_exact_immutable_road_edge_without_welding(self):
        r=SurfaceRegistry(activation_review={'reviewed':True})
        q=np.array([[[0,0,1],[1,0,1],[0,1,1]]],float)
        r.register('surface',q,branch_id='surface',role='ground',record={'collisionType':'Visible Mesh Final'})
        (a,b),report=finite_clearance_limits(q[0],np.array([[0,1,2]]),r,road_interface=q[0,:2],clearance_ramp_m=1.,branch_orders={'surface':'below'})
        self.assertTrue(np.all(a@np.array([1,1,.975])<=b+1e-12))
        self.assertEqual(report['road_margin_ramp_m'],1.)

    def test_linear_constraints_receive_original_protected_anchor_coordinates(self):
        road=np.array([[.1234567890123,0,0],[1,0,0],[1,1,0],[.1234567890123,1,0],[.1234567890123,0,0]])
        target=lambda branch,p:p[:,0]*0
        graph,_,_=fresh_boundary_graph(box(-1025,-2,3,3),road,target,'7'*64,cell_size=512)
        expected={tuple(r['xyz'])for r in graph.seal()['vertices']if r['protected']}
        observed=set()
        def limits(branch,p,t):
            from scipy.sparse import csr_matrix
            observed.update(map(tuple,p));return csr_matrix((0,len(p))),np.empty(0)
        _,proof=construct_from_boundaries(graph,target,config={'soft_fit_is_acceptance':False},linear_constraints=limits)
        self.assertTrue(proof['construction_qualified']);self.assertTrue(expected<=observed)


if __name__=='__main__':unittest.main()
