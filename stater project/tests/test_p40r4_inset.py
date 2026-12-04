import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r4_inset import construct,finite_heights,solve_ring,fixed_edge_obstructions


class FiniteInset(unittest.TestCase):
    def fixture(self):
        xy=np.array([(x,y)for x in range(-3,4)for y in range(-3,4)],float);v=np.c_[xy,np.zeros(len(xy))];t=[]
        for i in range(6):
            for j in range(6):
                a=i*7+j;t.extend([[a,a+7,a+8],[a,a+8,a+1]])
        t=np.array(t);prior=dict(vertices=v,triangles=t,owners=np.zeros(len(t),int),roles=np.zeros(len(t),int),parent_triangle=np.arange(len(t)))
        frozen=np.array([[[-2,-2,0],[2,-2,0],[2,2,0]],[[-2,-2,0],[2,2,0],[-2,2,0]]],float)
        source=np.array([[0,0,1],[0,1,1],[1,0,1]],float);road=np.array([[[-2,-2,0],[2,-2,0]]],float)
        cfg=dict(center_xy=[0,0],outer_uv=[-2,-2,2,2],inner_uv=[-1,-1,1,1],grid_m=1.)
        return prior,frozen,source,road,cfg

    def test_explicit_flat_inset_and_new_ring_preserve_old_vertices(self):
        args=self.fixture();answer,r=construct(*args)
        self.assertIsNotNone(answer);result,aux=answer
        self.assertEqual(r['construction_gate'],'Passed bounded construction')
        self.assertGreater(r['finite_inset_triangles'],0);self.assertGreater(r['ring_triangles'],0)
        np.testing.assert_array_equal(result['vertices'][:len(args[0]['vertices'])],args[0]['vertices'])
        self.assertEqual(fixed_edge_obstructions(aux),[])

    def test_frozen_inset_really_uses_original_finite_planes(self):
        args=list(self.fixture());args[1][:,:,2]=-2.
        answer,r=construct(*args);self.assertIsNotNone(answer)
        _,a=answer;n=int(a['ring_face_count']);q=a['new_world_vertices'][a['new_faces'][n:]]
        np.testing.assert_allclose(q[:,:,2],-2,atol=1e-12)

    def test_finite_support_never_extrapolates(self):
        q=np.array([[[0,0,4],[1,0,4],[0,1,4]]],float)
        z,ambiguous=finite_heights([[.2,.2],[2,2]],q)
        self.assertEqual(z[0],4);self.assertTrue(np.isnan(z[1]));self.assertFalse(ambiguous)

    def test_missing_frozen_inset_is_rejected(self):
        args=list(self.fixture());args[1][:,:,:2]+=50
        with self.assertRaises(ValueError):construct(*args)

    def test_invalid_budget_or_nan_cannot_create_geometry(self):
        args=list(self.fixture());args[-1]=dict(args[-1],grid_m=float('nan'))
        with self.assertRaises(ValueError):construct(*args)
        for field,value in [('maximum_slope_degrees',float('nan')),('maximum_slope_degrees',90),('maximum_slope_degrees',0),
                            ('maximum_triangles',float('nan')),('maximum_triangles',2.5),('maximum_triangles',-1)]:
            args=list(self.fixture());args[-1]=dict(args[-1],**{field:value})
            with self.subTest(field=field,value=value),self.assertRaises(ValueError):construct(*args)
        with self.assertRaises(ValueError):finite_heights([[0,0]],np.zeros((1,3,3)),tolerance=float('nan'))
        with self.assertRaises(ValueError):solve_ring([[0,0],[1,0],[0,1]],[[0,1,2]],{-1:3.})

    def test_fixed_outer_edge_obstruction_is_not_solver_residual(self):
        a={'new_world_vertices':np.array([[0,0,0],[.15,0,.54],[0,1,0]],float),'new_faces':np.array([[0,1,2]]),
           'ring_face_count':np.array(1),'outer_control_indices':np.array([0,1]),'road_control_indices':np.array([],int)}
        r=fixed_edge_obstructions(a);self.assertEqual(len(r),1);self.assertAlmostEqual(r[0]['required_edge_grade'],3.6)
        self.assertAlmostEqual(r[0]['required_horizontal_run_m'],.54)

if __name__=='__main__':unittest.main()
