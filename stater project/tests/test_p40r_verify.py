from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r_verify import readiness,preservation_policy,FOLDER

class SuccessorGates(unittest.TestCase):
    top={'road_lane_overlap_area_m2':0,'interior_open_edges':0,'finite':True,'positive_winding':True,'area_residual_m2':0,'terrain_sha256':'actual'}
    def test_only_exact_generated_foundation_scene_file_may_change(self):
        preservation_policy([FOLDER])
        with self.assertRaises(ValueError):preservation_policy(['levels/not_so_japan_toge/art/canonical/road.dae'])
        with self.assertRaises(ValueError):preservation_policy(['levels/not_so_japan_toge/forest/original.forest4.json'])
    def test_serialization_cannot_approve_missing_geometry_reviews(self):
        issues=readiness({'sampled_error_gate':'Passed'},self.top)
        self.assertEqual(len(issues),3)
    def test_multivalue_seed_never_silently_passes(self):
        passed={'gate':'Passed','terrain_sha256':'actual'}
        issues=readiness({'sampled_error_gate':'Passed','unresolved_multisurface_seed_conflicts':12},self.top,passed,passed,passed)
        self.assertEqual(len(issues),1);self.assertIn('3D',issues[0])
    def test_failed_error_screen_remains_blocker_with_other_reviews(self):
        passed={'gate':'Passed','terrain_sha256':'actual'}
        issues=readiness({'sampled_error_gate':'Blocked'},self.top,passed,passed,passed)
        self.assertEqual(len(issues),1);self.assertIn('interpolation',issues[0])
    def test_stale_passed_review_never_promotes_different_geometry(self):
        old={'gate':'Passed','terrain_sha256':'old'}
        issues=readiness({'sampled_error_gate':'Passed'},self.top,old,old,old)
        self.assertEqual(len(issues),3);self.assertTrue(all('hash'in i for i in issues))
    def test_nonfinite_or_inverted_mesh_blocks_even_passed_reviews(self):
        passed={'gate':'Passed','terrain_sha256':'actual'}
        issues=readiness({'sampled_error_gate':'Passed'},dict(self.top,finite=False),passed,passed,passed)
        self.assertEqual(len(issues),1)

if __name__=='__main__':unittest.main()
