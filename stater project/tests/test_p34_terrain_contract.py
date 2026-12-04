"""Native P34 evidence must block unsupported terrain placements."""
import copy
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
import p34_terrain_contract as terrain

CONTRACT = Path(r'D:\NotSoJapanToge_Geodata\p34\terrain_contract01\contract.json')
PLACEMENTS = Path(r'D:\NotSoJapanToge_Geodata\p33\engineering03\haruna_akagi_3_7500_3301\placements.json')


class NativeTerrainGate(unittest.TestCase):
    def setUp(self):
        self.contract = terrain.runtime.load(CONTRACT)
        self.placements = terrain.runtime.load(PLACEMENTS)

    def test_actual_candidate_is_rejected_without_mutation(self):
        before = copy.deepcopy(self.placements)
        result = terrain.gate(self.placements, self.contract)
        self.assertFalse(result['can_emit_native_terrain_transforms'])
        self.assertEqual({b['stage'] for b in result['blockers']}, {'akina', 'akagi'})
        self.assertEqual(self.placements, before)

    def test_zero_yaw_does_not_claim_collision_or_world_acceptance(self):
        for p in self.placements.values():
            p['yaw_degrees'] = 0
        result = terrain.gate(self.placements, self.contract)
        self.assertTrue(result['can_emit_native_terrain_transforms'])
        self.assertFalse(result['full_world_runtime_ready'])

    def test_tiny_nonzero_yaw_is_not_silently_rounded(self):
        for p in self.placements.values():
            p['yaw_degrees'] = 1e-12
        self.assertFalse(terrain.gate(self.placements, self.contract)['can_emit_native_terrain_transforms'])

    def test_unknown_engine_and_stage_fail_closed(self):
        self.contract['engine_sha256'] = '0'*64
        with self.assertRaisesRegex(ValueError, 'incompatible'):
            terrain.gate(self.placements, self.contract)
        self.contract = terrain.runtime.load(CONTRACT)
        self.placements['third_stage'] = self.placements['akina']
        with self.assertRaisesRegex(ValueError, 'two pilot'):
            terrain.gate(self.placements, self.contract)

    def test_real_geometry_is_scale_protected(self):
        self.placements['akagi']['scale'] = 0.5
        with self.assertRaises(ValueError):
            terrain.gate(self.placements, self.contract)

    def test_empty_or_extra_evidence_pins_rejected(self):
        for pins in ([], self.contract['inputs'][:-1], self.contract['inputs']*2):
            changed = copy.deepcopy(self.contract)
            changed['inputs'] = pins
            with self.assertRaisesRegex(ValueError, 'Exact reviewed evidence'):
                terrain.gate(self.placements, changed)

    def test_substituted_stage_list_rejected(self):
        changed = copy.deepcopy(self.contract)
        changed['inputs'] = []
        changed['observed_stages'] = ['third_stage']
        third = copy.deepcopy(self.placements['akina'])
        third['yaw_degrees'] = 0
        with self.assertRaisesRegex(ValueError, 'Exact reviewed evidence'):
            terrain.gate({'third_stage': third}, changed)

    def test_changed_derived_facts_rejected(self):
        changed = copy.deepcopy(self.contract)
        changed['default_witnesses'][0]['transform']['position'] = [1, 0, 0]
        with self.assertRaisesRegex(ValueError, 'Exact reviewed evidence'):
            terrain.gate(self.placements, changed)

    def test_source_flat_terrain_is_separate_from_primary_road(self):
        for stage in ('akina', 'akagi'):
            self.assertGreater(self.contract['road_terrain_separation'][stage]['source_y_separation_m'], 800)


if __name__ == '__main__':
    unittest.main()
