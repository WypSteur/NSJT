from pathlib import Path
import sys,unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r_terrain import split_edges,SegmentConstraints,ReconstructedField,refine,DEFAULT
from p40_terrain import boundary_edges

class ReconstructedTests(unittest.TestCase):
    def test_blended_segments_remove_artificial_nearest_medial_jump(self):
        s=SegmentConstraints([[[0,-10,0],[0,10,0]],[[2,-10,30],[2,10,30]]])
        p=np.array([[1-1e-8,0],[1+1e-8,0],[0,0],[2,0.]])
        z=s.blended_height(p,240.)
        self.assertLess(abs(z[0]-z[1]),1e-5)
        self.assertEqual(z[2],0);self.assertEqual(z[3],30)
        self.assertTrue(np.all((z>=0)&(z<=30)))
    def test_exact_segment_height_and_vertical_rejection(self):
        s=SegmentConstraints([[[0,0,2],[10,0,12]]]);d,z,i=s.nearest([[5,2]])
        self.assertAlmostEqual(d[0],2);self.assertAlmostEqual(z[0],7)
        with self.assertRaises(ValueError):SegmentConstraints([[[0,0,1],[0,0,5]]])
    def test_every_split_pattern_preserves_area_winding_and_shared_edges(self):
        xy=np.array([[0,0],[1,0],[0,1],[1,1.] ]);faces=np.array([[0,1,2],[1,3,2]])
        for marked in [{(1,2)},{(0,1),(1,2)},{(0,1),(1,2),(0,2)}]:
            v,t,o=split_edges(xy,faces,[0,1],marked);q=v[t];a=q[:,1]-q[:,0];b=q[:,2]-q[:,0];signed=a[:,0]*b[:,1]-a[:,1]*b[:,0];self.assertTrue((signed>0).all());self.assertAlmostEqual(signed.sum()/2,1)
            edge=boundary_edges(v,t);mids=v[edge].mean(1);self.assertTrue(np.all((mids[:,0]==0)|(mids[:,0]==1)|(mids[:,1]==0)|(mids[:,1]==1)))
    def test_adaptive_refinement_measures_actual_curved_function(self):
        class Field:
            def sample(self,p):return {'z':p[:,0]**2+p[:,1]**2,'distance_to_road':np.zeros(len(p))}
        cfg=dict(DEFAULT,near_error_m=.01,maximum_refinement_passes=5)
        v,t,o,h=refine(np.array([[0,0],[1,0],[0,1.]]),np.array([[0,1,2]]),np.array([0]),Field(),cfg)
        self.assertEqual(h[-1]['samples_over_tolerance'],0);self.assertGreater(len(t),1);self.assertLess(h[-1]['maximum_sample_error_m'],h[0]['maximum_sample_error_m'])
    def test_incompatible_colocated_source_and_road_not_silently_selected(self):
        class Base:
            def sample(self,p):return {'z':np.zeros(len(p))}
        f=ReconstructedField(Base(),[[[0,0,0],[1,0,0]]],[[[0,0,75],[1,0,75]]],DEFAULT)
        with self.assertRaises(ValueError):f.sample(np.array([[.5,0]]))
    def test_triangle_budget_retains_failed_error_screen(self):
        class Field:
            def sample(self,p):return {'z':p[:,0]**2,'distance_to_road':np.zeros(len(p))}
        cfg=dict(DEFAULT,near_error_m=.00001,maximum_triangles=1)
        v,t,o,h=refine(np.array([[0,0],[1,0],[0,1.]]),np.array([[0,1,2]]),np.array([0]),Field(),cfg)
        self.assertEqual(len(t),1);self.assertGreater(h[-1]['samples_over_tolerance'],0)
        self.assertIn('budget',h[-1]['stop_reason'])

if __name__=='__main__':unittest.main()
