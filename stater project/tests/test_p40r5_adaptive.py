import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r5_adaptive import edge_index,frontier,triangulate_patch,compose,build,fixed_path_obstructions
from p40r5_constraints import solve_facets

class AdaptiveTerrain(unittest.TestCase):
    def test_frontier_follows_actual_incident_facets_not_radius(self):
        v=np.array([[0,0,0],[1,0,2],[0,1,0],[1,1,2]],float);t=np.array([[0,1,2],[1,3,2]])
        outer,bad,grow=frontier(v,t,{0},edge_index(t),np.ones(2,bool))
        self.assertEqual(len(outer),1);self.assertEqual(len(bad),1);self.assertEqual(grow,{1})
        _,_,grow=frontier(v,t,{0},edge_index(t),np.array([True,False]));self.assertEqual(grow,set())
    def test_actual_flat_patch_and_mask_preservation(self):
        xy=np.array([(x,y)for x in range(-2,3)for y in range(-2,3)],float);v=np.c_[xy,np.zeros(25)];t=[]
        for i in range(4):
            for j in range(4):
                a=i*5+j;t.extend([[a,a+5,a+6],[a,a+6,a+1]])
        t=np.array(t);select={i for i,f in enumerate(t)if np.all(abs(xy[f])<=1)}
        p={'vertices':v,'triangles':t,'owners':np.zeros(len(t),int),'roles':np.zeros(len(t),int),
           'parent_triangle':np.arange(len(t)),'collision_enabled':np.zeros(len(t),bool)}
        inset=np.array([[[-.5,-.5,0],[.5,-.5,0],[.5,.5,0]],[[-.5,-.5,0],[.5,.5,0],[-.5,.5,0]]])
        outer,_,_=frontier(v,t,select,edge_index(t),np.ones(len(t),bool))
        patch=triangulate_patch(p,select,inset,outer,np.array([[[-5,-5,0],[-4,-5,0]]]),.4)
        z,r=solve_facets(patch['xy'],patch['faces'],patch['target'],patch['fixed'])
        self.assertIsNotNone(z);result,proof=compose(p,select,patch,z)
        self.assertTrue(proof['old_vertices_unchanged']);self.assertTrue(np.all(~result['collision_enabled'][result['input_triangle']>=0]))
        self.assertTrue(np.all(result['collision_enabled'][result['input_triangle']<0]))
    def test_invalid_budget_rejects_before_output(self):
        with self.assertRaises(ValueError):build('this_directory_must_not_be_created',{'maximum_area_m2':float('nan')})
    def test_nonlocal_fixed_height_conflict_has_an_actual_path(self):
        xy=np.array([[0,0],[1,0],[0,1],[1,1]],float);t=np.array([[0,1,2],[1,3,2]])
        r=fixed_path_obstructions(xy,t,{0:0,3:3},{0:'protected_road',3:'retained_generated_boundary'})
        self.assertEqual(r['violating_pairs'],1);self.assertEqual(r['generated_controls_to_release'],[3])
        self.assertAlmostEqual(r['witnesses'][0]['plan_path_length_m'],2.)
        r=fixed_path_obstructions(np.r_[xy,xy+10],np.r_[t,t+4],{0:0,7:100},{0:'protected_road',7:'finite_P33'})
        self.assertEqual(r['violating_pairs'],0)

if __name__=='__main__':unittest.main()
