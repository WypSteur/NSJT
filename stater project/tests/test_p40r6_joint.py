import sys,unittest
from pathlib import Path
import numpy as np
import shapely
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r6_joint import conform_rim_to_supports,joined_root_function,standing_crease,curtain_section
from test_p40r6_independent import collision_box,rectangle

class FiniteJointConstruction(unittest.TestCase):
    def test_unrepresentable_subresolution_cut_rejects_without_moving_anchors(self):
        # A generated source-rim point sits1nm off a real support plane. This
        # must be reconstructed before export, rather than emit a collapsed
        # cut cell or move either retained generated anchor.
        a={'vertices':np.array([[0,0,-.00005],[1,0,-.00005],[0,0,.000100001],[1,0,.0001]]),
            'triangles':np.array([[0,1,2],[1,3,2]]),'collision_enabled':np.ones(2,bool)}
        floor=np.array([[-1,-1,0],[3,-1,0],[-1,1,0]],float)
        original=a['vertices'].copy()
        with self.assertRaisesRegex(ValueError,'coverage|degenerate'):
            conform_rim_to_supports(a,[0,1],np.array([floor,floor+[0,0,.0001]]),anchor_count=2)
        np.testing.assert_array_equal(a['vertices'],original)
    def test_remote_finite_support_does_not_extend_its_plane_into_rim(self):
        a={'vertices':np.array([[0,0,-1],[2,0,-1],[0,0,1]],float),'triangles':np.array([[0,1,2]])}
        remote=np.array([[[10,-1,0],[12,-1,0],[10,1,0]]],float)
        receipt={};out,new=conform_rim_to_supports(a,[0],remote,remesh_evidence=receipt)
        self.assertEqual(len(new),1);self.assertEqual(receipt['facets'][0]['actual_finite_segments'],0)
        np.testing.assert_array_equal(np.sort(out['vertices'][out['triangles'][new][0]],axis=0),np.sort(a['vertices'],axis=0))
    def test_actual_support_plane_splits_generated_rim_preserving_area_and_original_vertices(self):
        a={'vertices':np.array([[0,0,-1],[2,0,-1],[0,0,1]],float),'triangles':np.array([[0,1,2]]),
            'collision_enabled':np.array([True]),'roles':np.array([7]),'owners':np.array([280]),'parent_triangle':np.array([-1])}
        plane=np.array([[[-1,-1,0],[3,-1,0],[-1,1,0]]],float)
        out,new=conform_rim_to_supports(a,[0],np.r_[plane,plane+1e-10])
        np.testing.assert_array_equal(out['vertices'][:3],a['vertices'])
        tri=out['vertices'][out['triangles'][new]]
        self.assertTrue(all(q[:,2].min()>=-1e-7 or q[:,2].max()<=1e-7 for q in tri))
        self.assertAlmostEqual(np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1).sum()/2,2.)
        self.assertTrue(out['collision_enabled'].all());self.assertTrue((out['roles']==7).all())
    def test_submillimetre_root_gap_needs_actual_finite_join_not_dummy_remote_face(self):
        source=rectangle(0,2);soil=rectangle(-2,0,z=-.00015)
        rim=np.array([[[0,-2,-.00015],[0,2,-.00015],[0,2,0]],[[0,-2,-.00015],[0,2,0],[0,-2,0]]])
        args={'branch':'actual-source','access':shapely.box(10,10,20,20)}
        r=joined_root_function(collision_box(),source,soil,rim,**args)
        self.assertTrue(r['status'].startswith('Passed'),r)
        bad=joined_root_function(collision_box(),source,soil,rim+np.array([0,10,0]),**args)
        self.assertEqual(bad['status'],'Blocked')
    def test_finite_corner_proof_requires_shared_edge_buried_and_exposed_with_both_contact_sides(self):
        # Two actual finite vertical walls meet on the Z edge, neither is an
        # inferred infinite plane. Actual contact turns around that edge.
        v=np.array([[0,0,-1],[0,0,2],[1,0,-1],[1,0,2],[0,1,-1],[0,1,2]],float)
        source=v[np.array([[0,2,1],[2,3,1],[0,1,4],[1,5,4]])]
        neighbors=np.array([[.2,0,0],[0,.2,0]])
        r=standing_crease(source,[0,0,0],neighbors)
        self.assertTrue(r['qualified'],r);self.assertEqual(r['buried_extent_m'],1.)
        self.assertEqual(r['exposed_extent_m'],2.)
        for point,other in [([0,0,-1],neighbors),([0,0,3],neighbors),([.1,.1,0],neighbors),([0,0,0],[[.2,0,0],[.2,.2,0]])]:
            self.assertFalse(standing_crease(source,point,other)['qualified'])
    def test_finite_section_does_not_infer_closed_solid(self):
        source=np.array([[[0,-1,-1],[0,1,-1],[0,1,2]],[[0,-1,-1],[0,1,2],[0,-1,2]]],float)
        r=curtain_section(source,[0,0,0],[1,0])
        self.assertTrue(r['qualified'],r);self.assertTrue(r['no_global_solid_inferred'])
        self.assertFalse(curtain_section(source,[0,2,0],[1,0])['qualified'])

if __name__=='__main__':unittest.main()
