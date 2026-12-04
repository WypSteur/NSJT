from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r2_verify import MANDATORY,readiness

class Readiness(unittest.TestCase):
    def test_test_success_cannot_replace_missing_geometry_gate(self):
        gates={k:{'status':'Passed'}for k in MANDATORY};gates.pop('domain_accuracy')
        self.assertFalse(readiness(gates)['native_candidate_ready'])
    def test_explicit_unknown_is_not_native_ready(self):
        gates={k:{'status':'Passed'}for k in MANDATORY};gates['source_intersections']={'status':'Unknown'}
        self.assertEqual(readiness(gates)['unpassed_gates'],['source_intersections'])
    def test_passed_offline_still_does_not_authorize_native_actions(self):
        r=readiness({k:{'status':'Passed'}for k in MANDATORY})
        self.assertTrue(r['native_candidate_ready']);self.assertFalse(r['staging_authorized']);self.assertFalse(r['launch_authorized'])

if __name__=='__main__':unittest.main()
