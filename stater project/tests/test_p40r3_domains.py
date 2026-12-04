import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
from p40r3_domains import BranchSoilSampler, construction_contract
from p40r3_refine import refine_local


class BranchContracts(unittest.TestCase):
    def test_exact_crossing_heights_are_not_averaged(self):
        a = np.array([[0,0,666.693899624],[1,0,666.693899624],[0,1,666.693899624]])
        b = a.copy(); b[:,2] = 675.841742443
        sampler = BranchSoilSampler(np.r_[a,b], [[0,1,2],[3,4,5]], ['lower','upper'])
        unknown = sampler.sample([[.2,.2]])
        self.assertTrue(unknown['ambiguous'][0]); self.assertFalse(unknown['valid'][0])
        self.assertEqual(sampler.sample([[.2,.2]], ['lower'])['z'][0], a[0,2])
        self.assertEqual(sampler.sample([[.2,.2]], ['upper'])['z'][0], b[0,2])
        self.assertFalse(sampler.sample([[.2,.2]], ['missing'])['valid'][0])

    def test_same_height_boundary_is_not_ambiguous(self):
        s = BranchSoilSampler([[0,0,2],[1,0,2],[1,1,2],[0,1,2]], [[0,1,2],[0,2,3]], ['a','a'])
        q = s.sample([[.5,.5]])
        self.assertTrue(q['valid'][0]); self.assertEqual(q['candidate_count'][0], 2)

    def test_vertical_wall_is_not_plantable_soil(self):
        s = BranchSoilSampler([[0,0,0],[1,0,0],[0,0,25]], [[0,1,2]], ['wall'])
        self.assertFalse(s.sample([[.2,0]], ['wall'])['valid'][0])

    def test_nonfinite_tolerance_cannot_bypass_branch_check(self):
        for tolerance in (float('nan'),float('inf')):
            with self.assertRaises(ValueError):
                BranchSoilSampler([[0,0,0],[1,0,0],[0,1,0]],[[0,1,2]],['a'],height_tolerance=tolerance)
            with self.assertRaises(ValueError):
                refine_local([[0,0,0],[1,0,0],[0,1,0]],[[0,1,2]],[0],[[0,0,1,1]],lambda xy:np.zeros(len(xy)),tolerance=tolerance)

    def test_steep_role_requires_source_references_and_stays_unqualified(self):
        with self.assertRaises(ValueError):
            construction_contract('rocky_boundary', physical_policy='generated_collision')
        q = construction_contract('rocky_boundary', source_facets=[{'consumer':'source','facet':44439}], physical_policy='source_collision')
        self.assertTrue(q['qualification'].startswith('Unknown'))
        self.assertIsNone(q['maximum_slope_degrees'])
        self.assertEqual(construction_contract('ordinary_terrain', physical_policy='generated_collision')['maximum_slope_degrees'],45.)

    def test_local_refinement_preserves_vertices_and_rejects_budget_failure(self):
        v=np.array([[0,0,0],[4,0,0],[4,4,0],[0,4,0],[2,2,0]],float)
        t=np.array([[0,1,4],[1,2,4],[2,3,4],[3,0,4]])
        f=lambda xy: np.sin(xy[:,0]*np.pi/4)*np.sin(xy[:,1]*np.pi/4)
        a,r=refine_local(v,t,np.zeros(4,int),[[0,0,4,4]],f,tolerance=.2,maximum_added_triangles=0)
        self.assertEqual(r['local_accuracy_gate'],'Blocked')
        np.testing.assert_array_equal(a['vertices'],v)
        self.assertIn('budget',r['history'][-1]['stop_reason'])

    def test_no_demand_means_no_geometry_change(self):
        v=np.array([[0,0,2],[1,0,2],[0,1,2]],float);t=np.array([[0,1,2]])
        a,r=refine_local(v,t,[0],[[-1,-1,2,2]],lambda xy:np.full(len(xy),2.))
        self.assertEqual(r['local_accuracy_gate'],'Passed')
        np.testing.assert_array_equal(a['vertices'],v);np.testing.assert_array_equal(a['triangles'],t)

    def test_empty_domain_cannot_pass_vacuously(self):
        v=np.array([[0,0,2],[1,0,2],[0,1,2]],float)
        _,r=refine_local(v,[[0,1,2]],[0],[[4,4,5,5]],lambda xy:np.full(len(xy),2.))
        self.assertEqual(r['local_accuracy_gate'],'Blocked')

if __name__=='__main__': unittest.main()
