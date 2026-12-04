"""Actual retained-log and fail-closed successor runtime gate checks; no game starts."""
import copy,json,sys,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p35ri_runtime as r

class RuntimeTests(unittest.TestCase):
    def test_actual_accepted_world_log_has_no_false_mission_failure(self):
        path=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p31s_runtime01\session_crossing01\runtime\beamng.log')
        text=r.read_runtime_log(path)
        profile=r'D:\NotSoJapanToge_Runtime\connector01\current'
        self.assertEqual(r.evaluate_log(text,'Integrated',profile),[])
        self.assertIn('Bootstrap loaded a level',r.evaluate_log(text,'Bootstrap',profile))
        self.assertIn('Another mission loaded',r.evaluate_log(text+'\nLevel loaded: /levels/gridmap_v2/main.level.json','Integrated',profile))
        self.assertTrue(any('NoMesh' in x for x in r.evaluate_log(text+'\nE|NoMesh fallback','Integrated',profile)))

    def test_actual_accepted_menu_log_passes_bootstrap_context(self):
        path=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p34_terrain02\session_bootstrap01\runtime\beamng.log')
        text=r.read_runtime_log(path)
        self.assertEqual(r.evaluate_log(text,'Bootstrap',r'D:\NotSoJapanToge_Runtime\terrain_transform01\current'),[])
        self.assertTrue(r.evaluate_log(text,'Integrated',r'D:\NotSoJapanToge_Runtime\terrain_transform01\current'))
        self.assertTrue(r.evaluate_log(text.replace('d3d12 render initialized','wrong renderer'),'Bootstrap',r'D:\NotSoJapanToge_Runtime\terrain_transform01\current'))

    def test_package_actual_bytes_and_duplicate_foreign_levels_reject(self):
        with tempfile.TemporaryDirectory() as d,patch.object(r,'BUILD',Path(d)):
            z=Path(d)/'not_so_japan_toge.zip';member='levels/not_so_japan_toge/main/items.level.json'
            members={member:b'{}','levels/not_so_japan_toge/main/MissionGroup/items.level.json':b'',
                     'levels/not_so_japan_toge/info.json':b'{}'}
            with zipfile.ZipFile(z,'w') as a:
                for n,p in members.items():a.writestr(n,p)
            def manifest(files):
                r.dump(Path(d)/'manifest.json',{'package_sha256':r.sha(z),'package_bytes':z.stat().st_size,'files':files})
            manifest({n:__import__('hashlib').sha256(p).hexdigest() for n,p in members.items()});r.validate_build()
            with zipfile.ZipFile(z,'a') as a:a.writestr('levels/other/main.level.json',b'{}')
            manifest({member:__import__('hashlib').sha256(b'{}').hexdigest()})
            with self.assertRaisesRegex(ValueError,'one authored'):r.validate_build()
            with zipfile.ZipFile(z,'w') as a:a.writestr(member,b'{"tampered":true}')
            manifest({member:__import__('hashlib').sha256(b'{}').hexdigest()})
            with self.assertRaisesRegex(ValueError,'member changed'):r.validate_build()

    def test_approval_requires_exact_scope_budget_and_new_explicit_record(self):
        with tempfile.TemporaryDirectory() as d,patch.object(r,'EVIDENCE',Path(d)):
            r.dump(Path(d)/'scope.local.json',{'fixed':'scope'})
            p={'authorization':{k:False for k in r.PHASES},'launch_budget':{k:0 for k in r.PHASES},'approval':None}
            r.validate_approval(p,'Bootstrap')
            with self.assertRaisesRegex(ValueError,'renewed'):r.validate_approval(p,'Bootstrap',True)
            p['authorization']['Bootstrap']=True;p['launch_budget']['Bootstrap']=1
            a=Path(d)/'approval.json';r.dump(a,{'approved':True,'scope_sha256':r.sha(Path(d)/'scope.local.json'),'phases':['Bootstrap','Integrated']})
            p['approval']={'path':str(a),'sha256':r.sha(a)};r.validate_approval(p,'Bootstrap',True)
            p['launch_budget']['Bootstrap']=True
            with self.assertRaisesRegex(ValueError,'Invalid'):r.validate_approval(p,'Bootstrap',True)
            p['launch_budget']['Bootstrap']=1;r.dump(Path(d)/'scope.local.json',{'changed':True})
            with self.assertRaisesRegex(ValueError,'exact one-start'):r.validate_approval(p,'Bootstrap',True)

    def test_consumed_gate_rejects_before_any_integrity_or_profile_mutation(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);session=root/'session_bootstrap01';session.mkdir();plan=root/'plan.local.json'
            r.dump(plan,{'sessions':{'Bootstrap':str(session)}})
            with patch.object(r,'PLAN',plan.resolve()),patch.object(r,'scope') as scope:
                with self.assertRaisesRegex(ValueError,'Consumed'):r.preflight(plan,'Bootstrap')
                scope.assert_not_called()
            self.assertEqual(list(session.iterdir()),[])

    def test_preflight_unreviewed_bootstrap_blocks_integrated_gate(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);plan=root/'plan.local.json';protected=root/'protected.json';r.dump(protected,{'files':[]})
            p={'sessions':{'Integrated':str(root/'nevercreated')},'authorization':{k:False for k in r.PHASES},'launch_budget':{k:0 for k in r.PHASES},'preparation_protected_snapshot':str(protected),
               'reviews':{'Bootstrap':{'verified':False,'log_sha256':None,'protected_snapshot':None}}}
            r.dump(plan,p)
            with patch.object(r,'PLAN',plan.resolve()),patch.object(r,'scope'),patch.object(r,'capacity'):
                with self.assertRaisesRegex(ValueError,'coordinator evidence review'):r.preflight(plan,'Integrated')
            self.assertFalse((root/'nevercreated').exists())

    def test_capacity_rejects_insufficient_c_or_d_and_accounts_staging(self):
        p={'package':{'size_bytes':3*1024**3}}
        with patch.object(r.shutil,'disk_usage',return_value=type('D',(),{'free':1024})()):
            with self.assertRaisesRegex(ValueError,'reserve failed'):r.capacity(p)
        full=10*1024**3
        with patch.object(r.shutil,'disk_usage',return_value=type('D',(),{'free':full})()):
            a=r.capacity(p);b=r.capacity(p,True)
            self.assertEqual(a['required_free_bytes']['D:']-b['required_free_bytes']['D:'],3*1024**3)

    def test_collector_exit_zero_never_launders_failed_or_incomplete_diagnostics(self):
        good={'collection_status':'Complete','diagnostic_verdict':'PassedWithinReadOnlyScope','full_acceptance':'Unknown'}
        self.assertEqual(r.diagnostic_failures(0,good),[])
        bad=dict(good,diagnostic_verdict='Failed',failures=['wrong object pose'])
        self.assertTrue(r.diagnostic_failures(0,bad))
        self.assertTrue(r.diagnostic_failures(0,{}))
        self.assertTrue(r.diagnostic_failures(2,good))

    def test_actual_collection_branch_preserves_exit_and_failed_diagnostic(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);profile=root/'profile';session=root/'session_integrated01';session.mkdir()
            mods=profile/'current/mods';mods.mkdir(parents=True)
            r.dump(mods/'db.json',{'mods':{'not_so_japan_toge':{'active':True}}})
            r.dump(session/'exit.local.json',{'ExitCode':0})
            for n in ('protected_before.local.json','protected_after.local.json'):r.dump(session/n,{'files':[]})
            runtime=session/'runtime';runtime.mkdir()
            text=r.read_runtime_log(Path(r'D:\NotSoJapanToge_RuntimeEvidence\p31s_runtime01\session_crossing01\runtime\beamng.log')).replace(r'D:\NotSoJapanToge_Runtime\connector01\current',str(profile/'current'))
            (runtime/'beamng.log').write_text(text,encoding='utf-8')
            p={'sessions':{'Integrated':str(session)},'effective_userpath':str(profile/'current'),'allowed_identical_byte_ini':'none','python_executable':sys.executable}
            for k,n in (('package','not_so_japan_toge.zip'),('logger','helper.lua'),('contract','contract.json')):
                f=mods/n if k=='package' else root/n;f.write_text('{}',encoding='utf-8')
                p[k]={'path':str(f),'destination':str(f),'sha256':r.sha(f)}
            plan=root/'plan.local.json';r.dump(plan,p)
            with patch.object(r,'PLAN',plan.resolve()),patch.object(r,'PROFILE',profile),patch.object(r,'scope'):
                result=r.collect(plan,'Integrated')
            self.assertEqual(result['native_exit_code'],0)
            self.assertTrue(result['test_failures'])
            self.assertIn('Diagnostic collection not Complete',result['test_failures'])
            self.assertEqual(r.load(session/'exit.local.json'),{'ExitCode':0})
            self.assertEqual(r.load(session/'diagnostic_collection/result.json')['collection_status'],'Error')

    def test_native_wrapper_parses_without_execution_and_records_exit_first(self):
        import subprocess
        path=r.ROOT/'tools/p35ri_native.ps1'
        script="$errorsFound=$null;[System.Management.Automation.Language.Parser]::ParseFile('"+str(path).replace("'","''")+"',[ref]$null,[ref]$errorsFound) | Out-Null; if ($errorsFound.Count) {$errorsFound | Out-String; exit 1}"
        proc=subprocess.run(['powershell.exe','-NoProfile','-Command',script],capture_output=True,text=True)
        self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
        s=path.read_text()
        self.assertLess(s.index("'exit.local.json'"),s.index("'memory_samples.local.json'"))
        self.assertLess(s.index("$plan.launch_budget.$Phase=0"),s.index('Start-Process'))
        self.assertIn('--require-approval',s)

if __name__=='__main__':unittest.main()
