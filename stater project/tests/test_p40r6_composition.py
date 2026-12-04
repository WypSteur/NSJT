import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r6_composition import compose_generated,finite_collision_ledger,chunk_manifest

def fixture():
    return {'vertices':np.array([[0,0,0],[1,0,0],[0,1,0],[1,1,0]],float),
        'triangles':np.array([[0,1,2],[1,3,2]]),'owners':np.array([2,2]),'roles':np.zeros(2,int),
        'parent_triangle':np.arange(2),'collision_enabled':np.array([True,False])}

def copy(a):return {k:v.copy()for k,v in a.items()}

def added(a):
    x=copy(a);x['vertices']=np.r_[x['vertices'],[[0,0,1]]];x['triangles']=np.r_[x['triangles'],[[0,1,4]]]
    for k,value in [('owners',3),('roles',7),('parent_triangle',-1),('collision_enabled',True)]:x[k]=np.r_[x[k],value]
    return x

class GeneratedComposition(unittest.TestCase):
    def test_xyz_edits_propagate_to_retained_faces_without_changing_original_input(self):
        a=fixture();x=copy(a);x['vertices'][1]=[1.1,.1,.2]
        out,r=compose_generated(a,[('fit',x),('unchanged',copy(a))])
        np.testing.assert_array_equal(out['vertices'][1],[1.1,.1,.2])
        np.testing.assert_array_equal(out['triangles'],a['triangles'])
        np.testing.assert_array_equal(out['collision_enabled'],a['collision_enabled'])
        np.testing.assert_array_equal(a['vertices'][1],[1,0,0])
        self.assertEqual(r['shared_generated_vertices_changed'],1)
    def test_conflicting_xyz_rejected(self):
        a=fixture();x=copy(a);y=copy(a);x['vertices'][1,0]=1.1;y['vertices'][1,0]=1.2
        with self.assertRaisesRegex(ValueError,'Conflicting'):compose_generated(a,[('x',x),('y',y)])
    def test_new_independent_geometry_cannot_be_deformed_by_another_branch(self):
        a=fixture();x=added(a);y=copy(a);y['vertices'][1,2]=.2
        with self.assertRaisesRegex(ValueError,'independently constructed'):compose_generated(a,[('x',x),('y',y)])
    def test_duplicate_ids_cannot_bypass_new_geometry_guard(self):
        a=fixture();x=added(a);y=copy(a);y['vertices'][1,2]=.2
        with self.assertRaisesRegex(ValueError,'Unique branch'):compose_generated(a,[('same',x),('same',y)])
    def test_retained_source_lineage_must_not_silently_disappear(self):
        a=fixture();x=copy(a);x['parent_triangle'][0]=100
        with self.assertRaisesRegex(ValueError,'lineage'):compose_generated(a,[('x',x)])
    def test_inherited_collision_flags_and_ownership_cannot_change(self):
        a=fixture()
        for field in ('collision_enabled','owners','roles'):
            x=copy(a);x[field][0]=(not x[field][0])if field=='collision_enabled'else 99
            with self.assertRaisesRegex(ValueError,field):compose_generated(a,[('x',x)])
    def test_chunk_sort_keeps_per_face_lineage_and_typed_collision_together(self):
        a=fixture();a['owners']=np.array([3,2]);out,chunks=chunk_manifest(a,[{'owner':2,'collisionType':'None'}])
        np.testing.assert_array_equal(out['triangles'],a['triangles'][::-1])
        np.testing.assert_array_equal(out['collision_enabled'],[False,True])
        self.assertEqual(chunks[0]['triangle_range'],[0,1]);self.assertEqual(chunks[0]['collisionType'],'None')
        self.assertEqual(chunks[1]['collisionType'],'Visible Mesh Final')
    def test_collision_delegation_requires_finite_coplanar_support_not_plane_or_disabled_chunk(self):
        a=fixture();a['collision_enabled'][:]=False
        chunks=[{'triangle_range':[0,2],'collisionType':'Visible Mesh Final'}]
        source=np.array([[[-1,-1,0],[4,-1,0],[-1,4,0]]],float)
        out=finite_collision_ledger(a,chunks,source,'actual-source',[507])
        self.assertEqual(out['source_owned_patches'][0]['generated_triangles'],[0,1])
        with self.assertRaisesRegex(ValueError,'finite coplanar'):finite_collision_ledger(a,chunks,source+np.array([10,0,0]),'actual-source',[507])
        a['vertices'][0,2]=.01
        with self.assertRaisesRegex(ValueError,'finite coplanar'):finite_collision_ledger(a,chunks,source,'actual-source',[507])
        chunks[0]['collisionType']='None'
        self.assertEqual(finite_collision_ledger(a,chunks,source,'actual-source',[507])['source_owned_patches'],[])

if __name__=='__main__':unittest.main()
