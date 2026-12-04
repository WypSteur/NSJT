"""Capacity regression backed by the actual failed 0.40.6 session."""
import json
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from p31_storage_gate import check_capacity,GIB


class StorageGateTests(unittest.TestCase):
    def context(self):
        p=ROOT/'reports/p31r0406_runtime01/session_crossing01/native_context.local.json'
        return json.loads(p.read_text(encoding='utf-8-sig'))

    def test_actual_low_capacity_session_would_be_blocked_before_game_start(self):
        c=self.context()
        result=check_capacity({'C:':c['CFreeBytes'],'D:':c['DFreeBytes']},'C:',578086629,staged=True)
        self.assertFalse(result['passed']);self.assertIn('C:',result['deficits_bytes'])

    def test_moving_profile_to_D_alone_does_not_fix_nearly_full_system_drive(self):
        c=self.context()
        result=check_capacity({'C:':c['CFreeBytes'],'D:':c['DFreeBytes']},'D:',578086629)
        self.assertFalse(result['passed']);self.assertEqual(set(result['deficits_bytes']),{'C:'})

    def test_declared_sufficient_headroom_accepts_new_D_profile_without_writes(self):
        result=check_capacity({'C:':4*GIB,'D:':10*GIB},'D:',578086629)
        self.assertTrue(result['passed']);self.assertFalse(result['staged_or_launched'])
        with self.assertRaises(ValueError):check_capacity({'D:':10*GIB},'D:',578086629)
        with self.assertRaises(ValueError):check_capacity({'C:':-1},'C:',578086629)


if __name__=='__main__':unittest.main()
