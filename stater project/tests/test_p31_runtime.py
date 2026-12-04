"""Actual P3.1 preparation guards and package validation; no game launch."""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import p31_runtime as r

class ConnectorRuntimeTests(unittest.TestCase):
    def gate_plan(self,base):
        root=base/'profile';prep=base/'prep';evidence=base/'runtime';prep.mkdir();evidence.mkdir()
        r.dump(prep/'discovery.local.json',{'global_ini':'reviewed.ini'})
        r.dump(prep/'protected_reference.local.json',{})
        p={'schema':'nsjt-p31-runtime-1','profile':str(root),'effective_userpath':str(root/'current'),'version':r.VERSION,
           'executable':str(r.EXE),'cwd':str(r.EXE.parent),'executable_sha256':r.EXE_SHA256,'python_executable':sys.executable,
           'argv':['-userpath',str(root),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener'],
           'sessions':{k:str(evidence/('session_'+k.lower()+'01')) for k in r.PHASES},'original_zip_runtime_dependency':False,
           'diagnostic_placement_scope':[],'preparation_protected_snapshot':str(prep/'protected_reference.local.json'),'allowed_identical_byte_ini':'reviewed.ini',
           'package':{'path':str(r.BUILD/'not_so_japan_toge.zip'),'destination':str(root/'current/mods/not_so_japan_toge.zip'),'sha256':r.EXE_SHA256,'size_bytes':1},
           'logger':{'path':str(r.LOGGER),'destination':str(root/'current/lua/ge/extensions/nsjtP31Connector.lua'),'sha256':r.EXE_SHA256},
           'authorization':{k:False for k in r.PHASES},'launch_budget':{k:0 for k in r.PHASES},'reviews':{'Bootstrap':{'verified':False,'log_sha256':None}}}
        plan=evidence/'plan.local.json';r.dump(plan,p);return p,plan,prep,evidence,root

    def fake_build(self,root):
        root.mkdir()
        payload=b'project-generated-test'
        with zipfile.ZipFile(root/'not_so_japan_toge.zip','w') as z:z.writestr('levels/not_so_japan_toge/main.level.json',payload)
        manifest={'files':[{'path':'levels/not_so_japan_toge/main.level.json','size_bytes':len(payload),'sha256':__import__('hashlib').sha256(payload).hexdigest()}]}
        (root/'manifest.json').write_text(json.dumps(manifest));(root/'registry.json').write_text('{}')
        (root/'independent_qa.json').write_text(json.dumps({'verdict':'Passed','candidate_fingerprint':'tested_candidate','profile_fingerprint':'tested_profile','geometry_fingerprint':'tested_geometry'}))
        data={'static_ready':True,'package_created':True,'independent_qa_passed':True,'blockers':[],
              'source_zip_runtime_dependencies':[],'package_path':str(root/'not_so_japan_toge.zip'),
              'package_sha256':r.sha(root/'not_so_japan_toge.zip'),'package_bytes':(root/'not_so_japan_toge.zip').stat().st_size,
              'manifest_sha256':r.sha(root/'manifest.json'),'registry_sha256':r.sha(root/'registry.json'),'candidate_fingerprint':'tested_candidate',
              'profile_fingerprint':'tested_profile','geometry_fingerprint':'tested_geometry'}
        (root/'build_result.local.json').write_text(json.dumps(data));return data

    def test_missing_or_blocked_build_prevents_any_preparation(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);build=base/'build'
            with patch.object(r,'BUILD',build),patch.object(r,'PREP',base/'prep'),patch.object(r,'EVIDENCE',base/'runtime'),patch.object(r,'target_profile',return_value=base/'profile'):
                with self.assertRaisesRegex(ValueError,'not ready'):r.prepare()
                self.assertFalse((base/'prep').exists());self.assertFalse((base/'profile').exists())
                data=self.fake_build(build)
                for flag in ('static_ready','package_created','independent_qa_passed'):
                    bad=dict(data);bad[flag]=False;(build/'build_result.local.json').write_text(json.dumps(bad))
                    with self.assertRaisesRegex(ValueError,'not ready'):r.validate_build()

    def test_discovery_host_prefers_capable_pwsh_and_falls_back_only_when_needed(self):
        def available(name):return name+'.exe'
        with patch.object(r.shutil,'which',side_effect=available),patch.object(r.subprocess,'run',return_value=subprocess.CompletedProcess([],0,'','')) as run:
            self.assertEqual(r.discovery_shell(),'pwsh.exe')
            self.assertEqual(run.call_count,1)
            self.assertIn('Get-FileHash',run.call_args.args[0][-1])
        with patch.object(r.shutil,'which',side_effect=lambda name:None if name=='pwsh' else 'legacy.exe'),patch.object(r.subprocess,'run',return_value=subprocess.CompletedProcess([],0,'','')):
            self.assertEqual(r.discovery_shell(),'legacy.exe')
        with patch.object(r.shutil,'which',side_effect=available),patch.object(r.subprocess,'run',side_effect=[subprocess.CompletedProcess([],1,'','missing module'),subprocess.CompletedProcess([],0,'','')]) as run:
            self.assertEqual(r.discovery_shell(),'powershell.exe');self.assertEqual(run.call_count,2)
        with patch.object(r.shutil,'which',side_effect=available),patch.object(r.subprocess,'run',return_value=subprocess.CompletedProcess([],1,'','Get-FileHash unavailable')):
            with self.assertRaisesRegex(ValueError,'No capable read-only'):r.discovery_shell()

    def test_exact_package_payload_and_registry_pins_are_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            build=Path(tmp)/'build';data=self.fake_build(build)
            with patch.object(r,'BUILD',build):
                self.assertEqual(r.validate_build()['package_sha256'],data['package_sha256'])
                (build/'registry.json').write_text('{"changed":true}')
                with self.assertRaisesRegex(ValueError,'pin changed'):r.validate_build()

    def test_duplicate_or_unmanifested_zip_members_rejected_even_if_zip_repin_attempted(self):
        with tempfile.TemporaryDirectory() as tmp:
            build=Path(tmp)/'build';data=self.fake_build(build)
            with zipfile.ZipFile(build/'not_so_japan_toge.zip','a') as z:z.writestr('unexpected.txt',b'not approved')
            data['package_sha256']=r.sha(build/'not_so_japan_toge.zip');data['package_bytes']=(build/'not_so_japan_toge.zip').stat().st_size
            (build/'build_result.local.json').write_text(json.dumps(data))
            with patch.object(r,'BUILD',build):
                with self.assertRaisesRegex(ValueError,'membership'):r.validate_build()

    def test_independent_qa_must_match_profile_and_actual_geometry(self):
        with tempfile.TemporaryDirectory() as tmp:
            build=Path(tmp)/'build';self.fake_build(build)
            original=r.load(build/'independent_qa.json')
            with patch.object(r,'BUILD',build):
                for key in ('candidate_fingerprint','profile_fingerprint','geometry_fingerprint'):
                    bad=dict(original);bad[key]='other_design';r.dump(build/'independent_qa.json',bad)
                    with self.assertRaisesRegex(ValueError,'exact connector candidate/profile/geometry'):r.validate_build()

    def test_old_approval_teleport_scope_and_wrong_pins_rejected(self):
        p={'authorization':{'Bootstrap':True},'launch_budget':{'Bootstrap':1},'package':{'sha256':'a'*64},'logger':{'sha256':'b'*64}}
        a={'schema':'nsjt-p31-approval-1','approved':True,'phases':list(r.PHASES),'profile':str(r.target_profile()),
           'package_sha256':'a'*64,'diagnostic_sha256':'b'*64,'diagnostic_placement_scope':[],'continuous_crossing_without_teleport':True}
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/'approval.json'
            baseline=Path(tmp)/'protected.json';baseline.write_text('{}');p['preparation_protected_snapshot']=str(baseline);a['protected_snapshot_sha256']=r.sha(baseline)
            def use(value):
                f.write_text(json.dumps(value));p.update(approval_record=str(f),approval_record_sha256=r.sha(f))
            use(a);r.verify_approval(p,'Bootstrap')
            for field,value in [('schema','nsjt-p25r-approval-1'),('diagnostic_placement_scope',['akagi_default']),('package_sha256','c'*64),('continuous_crossing_without_teleport',False)]:
                b=copy.deepcopy(a);b[field]=value;use(b)
                with self.assertRaisesRegex(ValueError,'exact connector scope'):r.verify_approval(p,'Bootstrap')
            use(a);p['launch_budget']['Bootstrap']=0
            with self.assertRaises(ValueError):r.verify_approval(p,'Bootstrap')

    def test_native_wrapper_refuses_unapproved_before_plan_or_profile_access(self):
        shell=shutil.which('powershell') or shutil.which('pwsh')
        if not shell:self.skipTest('PowerShell unavailable')
        with tempfile.TemporaryDirectory() as tmp:
            absent=Path(tmp)/'never_created_plan.json'
            proc=subprocess.run([shell,'-NoProfile','-File',str(ROOT/'tools/p31_native.ps1'),'-PlanPath',str(absent),'-Phase','Bootstrap'],capture_output=True,text=True)
            self.assertNotEqual(proc.returncode,0);self.assertIn('Renewed explicit approval',proc.stdout+proc.stderr)
            self.assertFalse(absent.exists())

    def test_logger_has_no_mutation_or_placement_calls_and_optional_views_not_required(self):
        source=r.LOGGER.read_text();code='\n'.join(v for v in source.splitlines() if not v.lstrip().startswith('--'))
        for call in ('safeTeleport(','setField(','setPosition(','setHidden(','createObject(','queueLuaCommand(','doScreenshot(','setValue('):self.assertNotIn(call,code)
        self.assertIn('P31_CAPTURE_COMPLETE',source);self.assertIn('P31_START_PASSED',source)
        for getter in ('be:getPlayerVehicle(0)','veh:getPosition()','veh:getID()','veh:getJBeamFilename()',"partConfig=field(veh,'partConfig')"):
            self.assertIn(getter,source)
        finish=source.split('local function finish()',1)[1]
        self.assertNotIn('used.',finish);self.assertNotIn('capture(',finish)

    def test_consumed_sessions_and_unreviewed_bootstrap_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p,plan,prep,evidence,root=self.gate_plan(Path(tmp))
            with patch.object(r,'PLAN',plan),patch.object(r,'PREP',prep),patch.object(r,'EVIDENCE',evidence),patch.object(r,'target_profile',return_value=root),patch.object(r,'verify_scope'),patch.object(r,'validate_build',return_value={'package_sha256':r.EXE_SHA256,'package_bytes':1}),patch.object(r,'sha',return_value=r.EXE_SHA256):
                Path(p['sessions']['Bootstrap']).mkdir()
                with self.assertRaisesRegex(ValueError,'Consumed session'):r.preflight(plan,'Bootstrap')
                with self.assertRaisesRegex(ValueError,'Bootstrap coordinator evidence review'):r.preflight(plan,'Crossing')
                bad=copy.deepcopy(p);bad['profile']=str(root.parent/'old_profile');r.dump(plan,bad)
                with self.assertRaisesRegex(ValueError,'Unreviewed profile'):r.preflight(plan,'Bootstrap')

    def test_shortened_source_integrity_scope_rejected(self):
        with self.assertRaisesRegex(ValueError,'Frozen preparation scope changed'):r.verify_scope({'preparation_records':[]})

if __name__=='__main__':unittest.main()
