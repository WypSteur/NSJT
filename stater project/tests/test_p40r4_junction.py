import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r4_junction import repair,repair_wall_fold,segment_triangle_interval,interval_union


class JunctionTests(unittest.TestCase):
    def fixture(self):
        # Two complete sheets cross. Only the below-plane exterior wedge trims.
        return {'vertices':np.array([[0,0,0],[1e-4,0,0],[0,1e-4,0],[0,-1e-4,0],[0,1e-5,-1e-5],[0,-1e-3,1e-3]],float),
                'triangles':np.array([[0,1,2],[1,0,3],[0,1,4],[1,0,5]]),
                'roles':np.array([1,1,0,0]),'owners':np.array([2,2,1,1])}
    def test_exact_exterior_trim_preserves_every_other_payload(self):
        d=self.fixture();out,r=repair(d,edge=(0,1))
        self.assertEqual(r['removed_input_face'],2)
        np.testing.assert_array_equal(out['vertices'],d['vertices'])
        np.testing.assert_array_equal(out['triangles'],d['triangles'][[0,1,3]])
        self.assertEqual(len(out['triangles']),3)
    def test_real_T_not_repaired_again(self):
        d,_=repair(self.fixture(),edge=(0,1))
        with self.assertRaises(ValueError):repair(d,edge=(0,1))
    def test_no_interior_hole(self):
        d=self.fixture();d['triangles']=np.r_[d['triangles'],[[0,4,2]]];d['roles']=np.r_[d['roles'],0];d['owners']=np.r_[d['owners'],1]
        with self.assertRaises(ValueError):repair(d,edge=(0,1))
    def test_large_protrusion_rejected(self):
        d=self.fixture();d['vertices'][4,2]=-1
        with self.assertRaises(ValueError):repair(d,edge=(0,1))
    def test_same_side_not_complete_collar(self):
        d=self.fixture();d['vertices'][3,1]=1e-3
        with self.assertRaises(ValueError):repair(d,edge=(0,1))
    def test_separated_collar_not_repaired(self):
        d=self.fixture();d['vertices'][3,2]=.1
        with self.assertRaises(ValueError):repair(d,edge=(0,1))
    def test_nonfinite_budget_rejected(self):
        with self.assertRaises(ValueError):repair(self.fixture(),edge=(0,1),maximum_depth_m=float('nan'))
    def test_finite_vertical_wall_segment_coverage(self):
        tri=np.array([[0,0,0],[0,2,0],[0,0,2]])
        self.assertIsNotNone(segment_triangle_interval([[0,.5,.5],[0,.5,1]],tri))
        self.assertIsNone(segment_triangle_interval([[.01,.5,.5],[.01,.5,1]],tri))
        self.assertIsNone(segment_triangle_interval([[0,3,3],[0,4,4]],tri))
    def test_point_crossing_cannot_close_wall_rim(self):
        tri=np.array([[0,0,0],[0,2,0],[0,0,2]])
        self.assertIsNone(segment_triangle_interval([[-1,.5,.5],[1,.5,.5]],tri))
    def test_interval_union_preserves_real_gap(self):
        self.assertEqual(interval_union([[0,.2],[.1,.4],[.6,1]]),[[0,.4],[.6,1]])
    def test_actual_retained_R3_finite_wedge(self):
        path=Path('D:/NotSoJapanToge_Geodata/p40r3/coverage_composition03/geometry.npz')
        if not path.exists():self.skipTest('Private retained source fixture unavailable')
        data=dict(np.load(path));out,r=repair(data)
        self.assertEqual(r['removed_input_face'],141624)
        self.assertAlmostEqual(r['removed_finite_area_m2'],1.431149366668226e-9,places=18)
        for key in ('owners','roles','parent_triangle','input_triangle'):
            np.testing.assert_array_equal(out[key],np.delete(data[key],141624,axis=0))
        self.assertEqual(set(map(tuple,out['triangles'][np.any(out['triangles']==80105,axis=1)&np.any(out['triangles']==80110,axis=1)])),
                         {(80110,80109,80105),(80106,80110,80105),(286878,80105,80110)})
    def actual_fold(self):
        d=Path('D:/NotSoJapanToge_Geodata')
        gp=d/'p40r3/coverage_composition03/geometry.npz';sp=d/'p40/context01/boundaries.npz'
        if not gp.exists() or not sp.exists():self.skipTest('Private actual source fixture unavailable')
        return dict(np.load(gp)),np.load(sp)['source_triangles'].copy()
    def test_actual_fold_preserves_vertices_and_follows_finite_source(self):
        data,source=self.actual_fold();out,r=repair_wall_fold(data,source)
        np.testing.assert_array_equal(out['vertices'][:len(data['vertices'])],data['vertices'])
        self.assertEqual(len(out['triangles']),len(data['triangles'])+2)
        for seam in r['seams']:self.assertEqual(seam['coverage'],[[0.,1.]])
        lineage=np.asarray(r['output_to_input_triangle']);new=set(r['new_face_indices'])
        untouched=[i for i in range(len(out['triangles']))if i not in new]
        np.testing.assert_array_equal(out['triangles'][untouched],data['triangles'][lineage[untouched]])
    def test_fold_rejects_missing_actual_upper_interface(self):
        data,source=self.actual_fold();source[43757,:,2]+=1
        with self.assertRaises(ValueError):repair_wall_fold(data,source)
    def test_fold_rejects_move_of_existing_middle_vertex(self):
        data,source=self.actual_fold();data['vertices'][68570,0]+=.001
        with self.assertRaises(ValueError):repair_wall_fold(data,source)


if __name__=='__main__':unittest.main()
