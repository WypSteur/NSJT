from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p34_runtime as runtime


class NativePlanGuards(unittest.TestCase):
    def test_read_only_discovery_uses_capability_checked_existing_host(self):
        from p31r0406_runtime import discovery_shell
        self.assertIs(runtime.discovery_shell,discovery_shell)
        import subprocess
        shell=runtime.discovery_shell()
        probe=subprocess.run([shell,'-NoProfile','-NonInteractive','-Command','Get-Command Get-FileHash -ErrorAction Stop | Out-Null'],capture_output=True)
        self.assertEqual(probe.returncode,0)

    def test_failed_capacity_is_exception_not_success_json(self):
        with patch.object(runtime.shutil,'disk_usage',return_value=SimpleNamespace(free=0)):
            with self.assertRaisesRegex(ValueError,'Capacity reserve failed'):runtime.capacity({'package':{'size_bytes':119637}})

    def test_authorization_cannot_be_rearmed_without_exact_record(self):
        p={'authorization':{'Bootstrap':True,'Diagnostic':False},'launch_budget':{'Bootstrap':1,'Diagnostic':0},'approval':None}
        with self.assertRaisesRegex(ValueError,'Exact renewed approval'):runtime.verify_approval(p,'Bootstrap')
        p['launch_budget']['Bootstrap']=True
        with self.assertRaisesRegex(ValueError,'values'):runtime.verify_approval(p,'Bootstrap')

    def test_consumed_session_stops_before_integrity_and_staging(self):
        p={'sessions':{'Bootstrap':str(Path(__file__).resolve().parent)}}
        with patch.object(runtime,'load',return_value=p),patch.object(runtime,'scope',side_effect=AssertionError('must not run')):
            with self.assertRaisesRegex(ValueError,'Consumed session'):runtime.preflight(runtime.PLAN,'Bootstrap')


if __name__=='__main__':unittest.main()
