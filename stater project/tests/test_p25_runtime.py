import copy
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import p25_runtime as runtime


class P25PreparedRuntimeTests(unittest.TestCase):
    def test_real_native_contracts_cover_both_terrains_forest_spawns_and_default(self):
        c=runtime.diagnostic_contracts()
        self.assertEqual(len(c['terrains']),2);self.assertEqual(len(c['forestTypes']),35)
        self.assertEqual(len(c['allSpawns']),4);self.assertEqual(len(c['positions']),3)
        self.assertEqual(set(c['placements']),{'akina_parking','akagi_default','akagi_himeyuri'})
        self.assertEqual(c['positions']['p25_omitted_position_witness'],[0,0,0])
        self.assertEqual(len({x['internalName'] for x in c['terrains'].values()}),2)

    def test_helper_failures_latch_stop_and_production_controller_has_no_placement(self):
        source=runtime.LOGGER.read_text(encoding='utf-8')
        self.assertIn('stopped=true;passed=false',source)
        self.assertIn('if stopped or not passed or captured',source)
        self.assertIn('used[key]=true',source)
        self.assertEqual(source.count('spawn.safeTeleport('),1)
        production=(runtime.BUILD/'engineering_tree/levels/not_so_japan_toge/mainLevel.lua').read_text()
        self.assertNotIn('safeTeleport',production);self.assertNotIn('nsjtP25Diagnostic',production)

    def test_wrapper_refuses_without_approval_before_any_mutation(self):
        shell=shutil.which('powershell') or shutil.which('pwsh')
        if shell is None:raise unittest.SkipTest('PowerShell unavailable')
        root_before=runtime.target_profile().exists()
        result=subprocess.run([shell,'-NoProfile','-File',str(ROOT/'tools/p25_native.ps1'),'-Phase','Bootstrap'],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('Renewed explicit approval',result.stdout+result.stderr)
        self.assertEqual(runtime.target_profile().exists(),root_before)

    def test_frozen_integrity_scope_cannot_be_replaced_with_empty_lists(self):
        if not runtime.PLAN.exists():raise unittest.SkipTest('Prepared native plan unavailable')
        p=runtime.load(runtime.PLAN)
        for field in ('source_archives','engine_code','retention','toolchain','preparation_records'):
            changed=copy.deepcopy(p);changed[field]=[]
            with self.assertRaises(ValueError):runtime.verify_preparation_scope(changed)

    def test_read_only_bootstrap_preflight_never_authorizes_or_creates_profile(self):
        if not runtime.PLAN.exists():raise unittest.SkipTest('Prepared native plan unavailable')
        result=runtime.preflight(runtime.PLAN,'Bootstrap')
        self.assertFalse(result['authorized']);self.assertEqual(result['launch_budget'],0)
        self.assertFalse(result['staged_or_launched']);self.assertFalse(runtime.target_profile().exists())

    def test_no_candidate_before_reviewed_bootstrap(self):
        if not runtime.PLAN.exists():raise unittest.SkipTest('Prepared native plan unavailable')
        # Exercise the actual dependency gate without re-hashing unchanged GB
        # of retained evidence; the separate real preflight test covers hashes.
        with patch.object(runtime,'check_retention'),patch.object(runtime,'check_engine_records'),patch.object(runtime,'source_check'):
            with self.assertRaisesRegex(ValueError,'Bootstrap coordinator evidence review'):
                runtime.preflight(runtime.PLAN,'Candidate')


if __name__=='__main__':unittest.main()
