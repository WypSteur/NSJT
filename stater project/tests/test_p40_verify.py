from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40_verify import native_records,preservation_policy,readiness
from p40_context import DATA,load

class AuditTests(unittest.TestCase):
    def test_native_multiline_regression_rejected(self):
        with self.assertRaises(ValueError):native_records(b'{\n"name":"x"\n}\n')
        self.assertEqual(native_records(b'{"name":"x"}\n'),[{'name':'x'}])
    def test_protected_mesh_and_forest_overrides_rejected(self):
        for p in ['art/canonical/mesh/example.dae','forest/original.forest4.json','main.level.json']:
            with self.assertRaises(ValueError):preservation_policy(['levels/not_so_japan_toge/'+p])
        preservation_policy(['levels/not_so_japan_toge/art/forest/managedItemData.json'])
    def test_actual_failed_terrain_detected_as_floor_intrusion(self):
        d=DATA/'p40'
        q=load(d/'independent_terrain_qa01/result.json')
        issues=readiness(q,load(d/'source_conflicts02/source_boundary_conflicts.json'),load(d/'previews03/driver_coverage_risks.json'))
        self.assertIn('Generated terrain intrudes into protected road lane',issues)
    def test_actual_corrected_terrain_still_blocked_for_real_seams(self):
        d=DATA/'p40';q=load(d/'independent_terrain_qa02/result.json')
        issues=readiness(q,load(d/'source_conflicts02/source_boundary_conflicts.json'),load(d/'previews03/driver_coverage_risks.json'))
        self.assertNotIn('Generated terrain intrudes into protected road lane',issues)
        self.assertIn('Source-boundary height conflicts: 21',issues)
        self.assertIn('Conservative view coverage remains incomplete',issues)

if __name__=='__main__':unittest.main()
