"""Exercise actual retained log and collection paths, never launch a process."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p35r_runtime as r


class Gates(unittest.TestCase):
    def test_scope_approval_is_exact_and_one_start(self):
        with tempfile.TemporaryDirectory() as d,patch.object(r,'EVIDENCE',Path(d)):
            r.dump(Path(d)/'scope.local.json',{'fixed':'scope'})
            p={'authorization':{k:False for k in r.PHASES},'launch_budget':{k:0 for k in r.PHASES},'approval':None}
            r.approval(p,'Bootstrap')
            with self.assertRaisesRegex(ValueError,'explicit approval'):r.approval(p,'Bootstrap',True)
            a=Path(d)/'approval.json';r.dump(a,{'approved':True,'scope_sha256':r.sha(Path(d)/'scope.local.json'),'phases':['Bootstrap','Witness']})
            p['approval']={'path':str(a),'sha256':r.sha(a)};p['authorization']['Bootstrap']=True;p['launch_budget']['Bootstrap']=1
            r.approval(p,'Bootstrap',True)
            r.dump(Path(d)/'scope.local.json',{'changed':True})
            with self.assertRaisesRegex(ValueError,'outside exact scope'):r.approval(p,'Bootstrap',True)
            p['launch_budget']['Bootstrap']=True
            with self.assertRaisesRegex(ValueError,'Invalid start budget'):r.approval(p,'Bootstrap',True)

    def test_consumed_attempt_rejected_without_mutation(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);session=root/'consumed';session.mkdir();plan=root/'plan.json'
            r.dump(plan,{'sessions':{'Bootstrap':str(session)}})
            with patch.object(r,'PLAN',plan.resolve()),patch.object(r,'scope') as scope:
                with self.assertRaisesRegex(ValueError,'Consumed session'):r.preflight(plan,'Bootstrap')
                scope.assert_not_called()
            self.assertEqual(list(session.iterdir()),[])

    def test_witness_requires_reviewed_bootstrap(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);plan=root/'plan.json';ref=root/'ref.json';r.dump(ref,{'files':[]})
            p={'sessions':{'Witness':str(root/'absent')},'authorization':{k:False for k in r.PHASES},
               'launch_budget':{k:0 for k in r.PHASES},'preparation_protected_snapshot':str(ref),
               'reviews':{'Bootstrap':{'verified':False,'log_sha256':None}}}
            r.dump(plan,p)
            with patch.object(r,'PLAN',plan.resolve()),patch.object(r,'scope'),patch.object(r,'capacity'):
                with self.assertRaisesRegex(ValueError,'coordinator evidence review'):r.preflight(plan,'Witness')
            self.assertFalse((root/'absent').exists())

    def test_actual_menu_and_world_logs_discriminate_context(self):
        menu=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p35i_runtime01\session_bootstrap01\runtime\beamng.log')
        text=r.read_runtime_log(menu)
        profile=r'D:\NotSoJapanToge_Runtime\rural_integrated01\current'
        self.assertEqual(r.evaluate_log(text,'Bootstrap',profile),[])
        self.assertTrue(r.evaluate_log(text,'Witness',profile))
        self.assertTrue(r.evaluate_log(text.replace('d3d12 render initialized','wrong'),'Bootstrap',profile))

    def test_capacity_accounts_for_both_drives_and_staging(self):
        p={'package':{'size_bytes':7_000_000}}
        with patch.object(r.shutil,'disk_usage',return_value=type('D',(),{'free':1024})()):
            with self.assertRaisesRegex(ValueError,'capacity reserves'):r.capacity(p)
        with patch.object(r.shutil,'disk_usage',return_value=type('D',(),{'free':10*1024**3})()):
            self.assertEqual(r.capacity(p)['required_free_bytes']['D:']-r.capacity(p,True)['required_free_bytes']['D:'],7_000_000)

    def test_collection_exercises_real_branch_and_cannot_launder_unknown(self):
        # Actual accepted log supplies isolation tokens. Forest result is varied,
        # retaining native exit0 independently of failed diagnostic acceptance.
        log=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p35i_runtime01\session_integrated01\runtime\beamng.log')
        for verdict in ('Passed','Unknown'):
            with self.subTest(verdict=verdict),tempfile.TemporaryDirectory() as d:
                root=Path(d);profile=root/'profile';session=root/'session';session.mkdir()
                mods=profile/'current/mods';mods.mkdir(parents=True);package=mods/'nsjt_p35r_forest.zip';package.write_bytes(b'witness')
                r.dump(mods/'db.json',{'mods':{'nsjt_p35r_forest':{'active':True}}})
                r.dump(session/'exit.local.json',{'ExitCode':0})
                for name in ('protected_before.local.json','protected_after.local.json'):r.dump(session/name,{'files':[]})
                (session/'runtime').mkdir()
                text=r.read_runtime_log(log).replace(r'D:\NotSoJapanToge_Runtime\rural_integrated01\current',str(profile/'current'))
                (session/'runtime/beamng.log').write_text(text,encoding='utf-8')
                p={'sessions':{'Witness':str(session)},'effective_userpath':str(profile/'current'),'allowed_identical_byte_ini':'none',
                   'contract':'test-contract','package':{'destination':str(package),'sha256':r.sha(package)}}
                plan=root/'plan.json';r.dump(plan,p)
                with patch.object(r,'PLAN',plan.resolve()),patch.object(r,'PROFILE',profile),patch.object(r,'scope'),\
                     patch.object(r.p35r_forest,'collect',return_value={'status':verdict,'failures':[]}):
                    result=r.collect(plan,'Witness')
                self.assertEqual(result['native_exit_code'],0)
                self.assertEqual(bool(result['test_failures']),verdict!='Passed')
                self.assertTrue((session/'forest_result.local.json').exists())

    def test_powershell_parses_without_execution_and_exit_saved_before_collection(self):
        import subprocess
        path=r.ROOT/'tools/p35r_native.ps1'
        command="$t=$null;$e=$null;[Management.Automation.Language.Parser]::ParseFile('"+str(path)+"',[ref]$t,[ref]$e)|Out-Null;if($e.Count){$e|Out-String;exit 1}"
        result=subprocess.run([r.discovery_shell(),'-NoProfile','-Command',command],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        text=path.read_text()
        self.assertLess(text.index("'exit.local.json'"),text.index('} finally {'))
        self.assertIn('TestFailures=$testFailures',text)
        self.assertIn('if ($ValidateOnly)',text)


if __name__=='__main__':unittest.main()
