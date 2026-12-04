"""Actual revised-fixture preservation and launch-boundary regressions; no game."""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import p25r_runtime as r

class VisualRuntimeTests(unittest.TestCase):
    def test_real_revised_build_retains_accepted_payloads_and_registry(self):
        pkg=r.validate_build()
        self.assertEqual(pkg['registry_sha256'],r.scene.REGISTRY_SHA)
        self.assertFalse(pkg['runtime_authorized'])

    def test_read_only_preflight_does_not_create_or_authorize_profile(self):
        self.assertFalse(r.target_profile().exists())
        p=r.preflight(r.PLAN,'Bootstrap')
        self.assertFalse(p['authorized']);self.assertEqual(p['launch_budget'],0)
        self.assertFalse(p['staged_or_launched']);self.assertFalse(r.target_profile().exists())

    def test_observation_requires_reviewed_bootstrap(self):
        with patch.object(r,'verify_scope'),patch.object(r,'validate_build',return_value=r.load(r.BUILD/'package.local.json')):
            with self.assertRaisesRegex(ValueError,'Bootstrap coordinator evidence review'):
                r.preflight(r.PLAN,'Observation')
        self.assertFalse(r.target_profile().exists())

    def test_integrity_scope_cannot_be_shortened(self):
        p=r.load(r.PLAN)
        for field in ['source_archives','engine_code','retention','toolchain','preparation_records']:
            bad=copy.deepcopy(p);bad[field]=[]
            with self.assertRaises(ValueError):r.verify_scope(bad)

    def test_old_phase_approval_and_unapproved_placement_are_rejected(self):
        p=r.load(r.PLAN);p['authorization']['Bootstrap']=True;p['launch_budget']['Bootstrap']=1
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'approval.json'
            a={'schema':'nsjt-p25r-approval-1','approved':True,'phases':list(r.PHASES),'profile':str(r.target_profile()),
               'package_sha256':p['package']['sha256'],'diagnostic_sha256':p['logger']['sha256'],'diagnostic_placement_scope':[]}
            def save(value):
                path.write_text(json.dumps(value));p['approval_record']=str(path);p['approval_record_sha256']=r.sha(path)
            save(a);r.verify_approval(p,'Bootstrap')
            old=copy.deepcopy(a);old['schema']='nsjt-p25-approval-1';save(old)
            with self.assertRaises(ValueError):r.verify_approval(p,'Bootstrap')
            placed=copy.deepcopy(a);placed['diagnostic_placement_scope']=['akagi_default'];save(placed)
            with self.assertRaises(ValueError):r.verify_approval(p,'Bootstrap')
        self.assertFalse(r.target_profile().exists())

    def test_actual_native_wrapper_refuses_without_approval_before_mutation(self):
        shell=shutil.which('powershell') or shutil.which('pwsh')
        if shell is None:raise unittest.SkipTest('PowerShell unavailable')
        p=r.load(r.PLAN);before=(r.PLAN.read_bytes(),r.target_profile().exists())
        result=subprocess.run([shell,'-NoProfile','-File',str(ROOT/'tools/p25r_native.ps1'),'-Phase','Bootstrap'],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('Renewed explicit approval',result.stdout+result.stderr)
        self.assertEqual(before,(r.PLAN.read_bytes(),r.target_profile().exists()))
        self.assertFalse(Path(p['sessions']['Bootstrap']).exists())

    def test_logger_candidates_and_production_payload_are_separate(self):
        c=r.load(r.PREP/'visual_contracts.local.json')
        self.assertEqual(len(c['candidates']),11)
        self.assertEqual(c['cloudGroup'],r.scene.GROUP)
        source=r.LOGGER.read_text(encoding='utf-8')
        self.assertIn('P25R_CAPTURE_COMPLETE',source)
        self.assertIn('missing views stay Unknown',source)
        # Executable statements, rather than explanatory comments, must contain
        # no setter/placement or screenshot/upload calls in this read-only helper.
        code='\n'.join(l for l in source.splitlines() if not l.lstrip().startswith('--'))
        for forbidden in ['safeTeleport(','setField(','setPosition(','setHidden(','doScreenshot(','createObject(','setValue(','queueLuaCommand(']:
            self.assertNotIn(forbidden,code)
        production=(r.BUILD/'engineering_tree/levels/not_so_japan_toge/mainLevel.lua').read_text()
        self.assertNotIn('nsjtP25rVisual',production)

if __name__=='__main__':unittest.main()
