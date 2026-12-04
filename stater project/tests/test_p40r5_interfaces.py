import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r5_interfaces import active_surface_policy,append_active_ribbons,_conform_reference,query_patch
from p40r5_verify import boundary_support

class ActiveInterfaces(unittest.TestCase):
    def setUp(self):
        self.a={'vertices':np.array([[0,0,0],[1,0,0],[0,1,0]],float),'triangles':np.array([[0,1,2]]),
            'collision_enabled':np.ones(1,bool)}
    def test_five_explicit_activation_classes(self):
        for render,collision,expected in [(True,'Visible Mesh Final','Render and collision enabled'),(True,'None','Render only'),(False,'Visible Mesh Final','Collision only'),(False,'None','Disabled'),(None,None,'Unresolved serialized activation')]:
            p=active_surface_policy({'isRenderEnabled':render,'collisionType':collision},map_activation_reviewed=True)
            self.assertEqual(p['state'],expected)
        p=active_surface_policy({'isRenderEnabled':True,'hidden':True,'collisionType':'Visible Mesh Final'})
        self.assertFalse(p['render_enabled']);self.assertTrue(p['collision_enabled'])
    def test_disabled_or_unreviewed_source_cannot_close_a_seam(self):
        for render,col,review in [(False,'None',True),(False,'Visible Mesh Final',False)]:
            with self.assertRaises(ValueError):append_active_ribbons(self.a,[[0,1]],self.a['vertices'][self.a['triangles']],source_consumer='original',
                source_policy=active_surface_policy({'isRenderEnabled':render,'collisionType':col},map_activation_reviewed=review))
    def test_actual_active_full_seam_needs_no_duplicate_surface(self):
        b,r=append_active_ribbons(self.a,[[0,1]],self.a['vertices'][self.a['triangles']],source_consumer='original',
            source_policy=active_surface_policy({'isRenderEnabled':False,'collisionType':'Visible Mesh Final'},map_activation_reviewed=True))
        self.assertEqual(r['new_faces'],0);self.assertTrue(np.array_equal(b['triangles'],self.a['triangles']))
    def test_finite_support_omits_disabled_faces_and_the_new_patch_itself(self):
        self.assertEqual(boundary_support(self.a,[[0,1]])[0]['coverage'],[[0.,1.]])
        self.assertEqual(boundary_support(self.a,[[0,1]],[0])[0]['coverage'],[])
        self.a['collision_enabled'][:]=False
        self.assertEqual(boundary_support(self.a,[[0,1]])[0]['coverage'],[])
    def test_collapsed_reference_never_enters_contact_qualification(self):
        q=np.array([[[0,0,0],[1,0,0],[0,1e-8,0]]],float)
        with self.assertRaises(ValueError):_conform_reference(self.a,q,[0])
        self.a['triangles'][0]=[0,0,1]
        with self.assertRaisesRegex(ValueError,'Degenerate'):query_patch(self.a,[0],None,None,relevant_source_consumers=[])

if __name__=='__main__':unittest.main()
