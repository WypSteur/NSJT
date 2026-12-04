from pathlib import Path
import sys,unittest,copy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r2_build import IncrementalCompiler,collision_partitions,source_collision_overrides
from p22_registry import CanonicalRegistry,fingerprint

class IncrementalRegistry(unittest.TestCase):
    def compiler(self):
        c=IncrementalCompiler.__new__(IncrementalCompiler);c.registry=CanonicalRegistry();c.reused=[];return c
    def test_exact_payload_and_semantics_reuse_preserves_source_aliases(self):
        c=self.compiler();a=c.register('generated_landscape_mesh','chunkA',b'mesh',{'collisionType':'None'},extension='.dae');before=copy.deepcopy(c.registry.to_dict())
        b=c.register('generated_landscape_mesh','another_equivalent_role',b'mesh',{'collisionType':'None'},extension='.dae')
        self.assertEqual(a,b);self.assertEqual(c.registry.to_dict(),before)
        b['identity'].clear();self.assertEqual(c.registry.to_dict(),before)
    def test_changed_payload_is_versioned_without_changing_old_resource(self):
        c=self.compiler();old=c.register('generated_landscape_mesh','same_role',b'old',{'role':'same_role'},extension='.dae');before=copy.deepcopy(c.registry.resources[old['canonical_id']])
        new=c.register('generated_landscape_mesh','same_role',b'new',{'role':'same_role'},extension='.dae')
        self.assertNotEqual(old['canonical_id'],new['canonical_id']);self.assertEqual(c.registry.resources[old['canonical_id']],before);c.registry.validate()
    def test_collision_semantics_are_not_deduplicated_by_bytes_alone(self):
        c=self.compiler();a=c.register('generated_landscape_mesh','visual',b'same_payload',{'collisionType':'None'},extension='.dae');b=c.register('generated_landscape_mesh','physical',b'same_payload',{'collisionType':'Visible Mesh Final'},extension='.dae')
        self.assertNotEqual(a['canonical_id'],b['canonical_id'])
    def test_source_owned_collision_patch_keeps_render_faces(self):
        parts=collision_partitions([[0,1,2],[2,1,3]],['grass','grass'],'Visible Mesh Final',[True,False])
        self.assertEqual(sum(len(p[1])for p in parts),2);self.assertEqual([p[2]for p in parts],['Visible Mesh Final','None']);self.assertEqual(parts[1][0],'grass_source_collision_owned')
    def test_inherited_far_visual_only_mask_is_not_a_source_collision_override(self):
        c=[{'triangle_range':[0,2],'collisionType':'None'},{'triangle_range':[2,4],'collisionType':'Visible Mesh Final'}]
        self.assertEqual(source_collision_overrides(c,[False,False,True,False]).tolist(),[False,False,False,True])

if __name__=='__main__':unittest.main()
