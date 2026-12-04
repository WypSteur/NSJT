"""Actual generated mesh composition must share edges and preserve typed parents."""
from pathlib import Path
import sys,unittest
import numpy as np
import shapely
from shapely.geometry import box
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r2_composition import partition_patch,compose,actual_composition_review

def joined_patches(offset=0.):
    old=np.array([[0,0,0],[10,0,1],[10,10,3],[0,10,2]],float);ot=np.array([[0,1,2],[0,2,3]])
    new=np.array([[10,0,1+offset],[20,0,2],[20,10,4],[10,10,3+offset],[10,3,1.6+offset]],float);nt=np.array([[0,1,4],[1,2,4],[2,3,4]])
    return old,ot,new,nt

class CompositionTests(unittest.TestCase):
    def test_existing_edge_split_is_shared_and_old_role_parent_is_preserved(self):
        v,t,pv,pt=joined_patches();r=compose(v,t,[5,6],[0,2],[100,101],pv,pt)
        q=actual_composition_review(r,v,t,pv,pt,box(0,0,20,10))
        self.assertEqual(q['serialized_composition_gate'],'Passed bounded composition');self.assertEqual(q['unintended_interior_free_edges'],0);self.assertEqual(q['exact_shared_existing_to_coverage_edges'],2)
        self.assertEqual(set(r['roles']),{0,2,3});self.assertTrue(all(x in(100,101)for x in r['parent_triangle'][r['roles']!=3]));self.assertEqual(set(r['owners'][r['roles']==3]),{7})
        self.assertLess(q['maximum_actual_PL_parent_centroid_residual_m'],1e-12)

    def test_incompatible_seam_height_is_rejected_not_silently_sloped(self):
        v,t,pv,pt=joined_patches(1.)
        with self.assertRaises(ValueError):compose(v,t,[0,0],[0,0],[0,1],pv,pt)

    def test_cell_partition_preserves_real_facet_plane_and_total_area(self):
        v=np.array([[500,0,10],[530,0,40],[500,30,10]],float);t=np.array([[0,1,2]])
        pv,pt,parent,cells=partition_patch(v,t);tri=pv[pt];areas=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])[:,2]*.5
        self.assertAlmostEqual(areas.sum(),450);self.assertTrue(np.all(areas>0));self.assertEqual(set(map(tuple,cells)),{(0,0),(1,0)})
        np.testing.assert_allclose(pv[:,2],pv[:,0]-490,atol=1e-12);self.assertTrue((parent==0).all())
        for face,cell in zip(tri,cells):self.assertTrue(box(cell[0]*512,cell[1]*512,(cell[0]+1)*512,(cell[1]+1)*512).covers(shapely.Polygon(face[:,:2])))

    def test_inconsistent_per_face_owner_metadata_rejected(self):
        v,t,pv,pt=joined_patches()
        with self.assertRaises(ValueError):compose(v,t,[0],[0,0],[0,1],pv,pt)

if __name__=='__main__':unittest.main()
