"""Finite cap construction and active-source ownership regression tests."""
import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r5_infrastructure import finite_cap_rows,reconstruct_support_patch,inspect_active_source


def plane(z=0.):
    v=np.array([[0,0,z],[4,0,z],[4,4,z],[0,4,z]],float)
    t=np.array([[0,1,2],[0,2,3]])
    return v,t


class SupportConformance(unittest.TestCase):
    def test_finite_cap_rows_include_interior_clip_vertices(self):
        v,t=plane(.1);src=np.array([[[1,1,0],[3,1,0],[1,3,0]]],float)
        a,cap,w=finite_cap_rows(v,t,src)
        self.assertGreater(len(w),0)
        self.assertGreater(float(np.max(a@v[:,2]-cap)),.09)
        self.assertTrue(any(sum(abs(x)>.01 for x in a[i].toarray()[0])>1 for i in range(len(cap))))
        self.assertTrue(all(1-1e-10<=p['xy'][0]<=3+1e-10 and 1-1e-10<=p['xy'][1]<=3+1e-10 for p in w))

    def test_micro_support_overshoot_is_actually_reconstructed(self):
        v,t=plane(.0002);src=plane(0)[0][t]
        out=reconstruct_support_patch(v,t,src,[0,1],collision_enabled=np.ones(2,bool))
        self.assertTrue(out['report']['candidate_passed'],out['report'])
        self.assertGreater(len(out['changed_vertices']),0)
        self.assertLessEqual(out['vertices'][:,2].max(),1e-7)
        self.assertTrue(np.array_equal(out['vertices'][:,:2],v[:,:2]))
        self.assertTrue(np.array_equal(out['triangles'],t))
        self.assertFalse(out['report']['collision_disabled'])

    def test_fixed_source_or_road_control_makes_real_cap_conflict_infeasible(self):
        v,t=plane(.1);src=plane(0)[0][t]
        out=reconstruct_support_patch(v,t,src,[0,1],collision_enabled=np.ones(2,bool),protected_vertices=np.ones(4,bool))
        self.assertFalse(out['report']['candidate_passed'])
        self.assertTrue(np.array_equal(out['vertices'],v))
        self.assertIn('Rejected before LP',out['report']['solver']['status'])
        self.assertTrue(out['report']['finite_cap_conflicts'])
        self.assertAlmostEqual(max(r['necessary_cap_or_fixed_height_relaxation_m']for r in out['report']['finite_cap_conflicts']),.1)

    def test_vertical_or_degenerate_source_is_not_support_cap(self):
        v,t=plane(0)
        for source in [np.array([[[0,0,0],[0,0,2],[0,2,0]]]),np.zeros((1,3,3)),np.empty((0,3,3))]:
            with self.assertRaises(ValueError):finite_cap_rows(v,t,source)

    def test_collision_policy_is_explicit_and_never_waives_source_geometry(self):
        v,t=plane(.2);src=plane(0)[0][t]
        a,b,w=finite_cap_rows(v,t,src,np.zeros(2,bool));self.assertEqual(a.shape[0],0)
        with self.assertRaises(ValueError):finite_cap_rows(v,t,src,np.ones(1,bool))
        for render,collision,expected in [(False,'Visible Mesh Final','collision-only source support'),(False,'None','inactive source'),(True,'Visible Mesh Final','Controller/default activation needs separate evidence')]:
            x=inspect_active_source({'record':{'isRenderEnabled':render,'collisionType':collision},'shape':'source','kind':'original_scene'})
            self.assertEqual(x['ownership'],expected)

    def test_finite_domain_and_negative_budget_guard(self):
        v,t=plane(.1);src=plane(0)[0][t]
        for budget in [0,-1,float('nan')]:
            with self.assertRaises(ValueError):reconstruct_support_patch(v,t,src,[0],collision_enabled=np.ones(2,bool),maximum_downward_m=budget)
        with self.assertRaises(ValueError):reconstruct_support_patch(v,t,src,[],collision_enabled=np.ones(2,bool))
        with self.assertRaises(ValueError):finite_cap_rows(v*np.nan,t,src)

    def test_no_finite_active_overlap_never_passes_vacuously(self):
        v,t=plane(.1);src=plane(0)[0][t]+np.array([100,100,0])
        r=reconstruct_support_patch(v,t,src,[0,1],collision_enabled=np.ones(2,bool))
        self.assertFalse(r['report']['candidate_passed'])
        self.assertTrue(np.array_equal(r['vertices'],v))

    def test_source_geometry_arrays_are_not_changed(self):
        v,t=plane(.1);src=plane(0)[0][t];original=src.copy();vv=v.copy()
        reconstruct_support_patch(v,t,src,[0,1],collision_enabled=np.ones(2,bool))
        self.assertTrue(np.array_equal(src,original));self.assertTrue(np.array_equal(v,vv))

    def test_inherited_steep_interface_is_not_proclaimed_ordinary(self):
        v,t=plane(0);v[:,2]=2*v[:,0]+.1;src=plane(0)[0][t]
        r=reconstruct_support_patch(v,t,src,[0,1],collision_enabled=np.ones(2,bool),maximum_downward_m=10.)
        self.assertTrue(r['report']['candidate_passed'],r['report'])
        self.assertEqual(r['report']['ordinary_facets'],0)
        self.assertEqual(r['report']['inherited_steep_interface_facets'],2)
        self.assertLessEqual(r['report']['maximum_old_steep_gradient_growth'],1e-7)
        self.assertIn('Not established',r['report']['steep_interface_acceptance'])


if __name__=='__main__':unittest.main()
