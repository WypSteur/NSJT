"""Bounded continuation guards and native data-only memory regression tests."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p24r_candidate_resume as resume


class ContinuationGuards(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.base=Path(self.temp.name);self.profile=self.base/'akina01';(self.profile/'current').mkdir(parents=True)
        self.evidence=self.base/'runtime02';self.planpath=self.evidence/'plan.local.json'
        for obj,attr,value in [(resume.original,'target_profile',lambda:self.profile),(resume,'EVIDENCE',self.evidence),(resume,'PLAN',self.planpath)]:
            patcher=patch.object(obj,attr,value);patcher.start();self.addCleanup(patcher.stop)

    def plan(self):
        p=copy.deepcopy(resume.load(resume.OLD_PLAN));current=self.profile/'current'
        p.update(schema='nsjt-p24r-candidate-continuation-1',profile=str(self.profile),effective_userpath=str(current),
                 sessions={'Candidate':str(self.evidence/'session_candidate01')},authorization={'Candidate':False},launch_budget={'Candidate':0},
                 approval_record=None,approval_record_sha256=None)
        p['argv'][1]=str(self.profile)
        p['package']['destination']=str(current/'mods/not_so_japan_toge.zip')
        p['logger']['destination']=str(current/'lua/ge/extensions/nsjtP24rCandidateReference.lua')
        p['bootstrap_reference']={'old_plan':str(resume.OLD_PLAN),'review':str(resume.REVIEW)}
        return p

    def native_evidence(self):
        # Actual frozen native source, adapted only for isolated fixture path.
        closure=resume.load(resume.BOOTSTRAP/'closure.local.json')
        log=resume.read_runtime_log(resume.BOOTSTRAP/'runtime/beamng.log').replace(str(Path.home()/'BeamNG_P24R/akina01'),str(self.profile))
        review=resume.load(resume.REVIEW)
        return closure,log,review

    def test_exact_observed_native_success_postexit_failure_is_reviewed(self):
        self.assertTrue(resume.verify_bootstrap(*self.native_evidence()))

    def test_other_failures_and_native_failures_never_waived(self):
        closure,log,review=self.native_evidence()
        for key,value in [('Failure',None),('Failure','other error'),('ExitCode',1),('Launched',False),('Staged',True),('CollectionErrors',['collection failed'])]:
            changed=copy.deepcopy(closure);changed[key]=value
            with self.assertRaises(ValueError):resume.verify_bootstrap(changed,log,review)

    def test_missing_explicit_review_or_wrong_hash_refuses(self):
        closure,log,review=self.native_evidence()
        for key,value in [('reviewed_native_bootstrap',False),('postprocessing_failure_preserved',False),('bootstrap_closure_sha256','0'*64),('bootstrap_log_sha256','0'*64)]:
            changed=copy.deepcopy(review);changed[key]=value
            with self.assertRaises(ValueError):resume.verify_bootstrap(closure,log,changed)

    def test_log_must_prove_native_empty_isolated_renderer(self):
        closure,log,review=self.native_evidence()
        for changed in [log.replace('d3d12 render initialized','removed'),log.replace('SaveData cloud sync status: inactive','removed'),log+'\nLevel loaded: other']:
            with self.assertRaises(ValueError):resume.verify_bootstrap(closure,changed,review)

    def test_exact_candidate_only_shape_accepted(self):self.assertTrue(resume.validate_shape(self.plan(),self.planpath))

    def test_bootstrap_gate_or_wrong_profile_forbidden(self):
        p=self.plan();p['authorization']['Bootstrap']=False
        with self.assertRaises(ValueError):resume.validate_shape(p,self.planpath)
        p=self.plan();p['profile']=str(self.base/'new_profile')
        with self.assertRaises(ValueError):resume.validate_shape(p,self.planpath)

    def test_changed_package_logger_or_args_forbidden(self):
        for key in ['package','logger']:
            p=self.plan();p[key]['sha256']='0'*64
            with self.assertRaises(ValueError):resume.validate_shape(p,self.planpath)
        p=self.plan();p['argv'].append('-windowed')
        with self.assertRaises(ValueError):resume.validate_shape(p,self.planpath)

    def test_attempt_reuse_and_boolean_budget_forbidden(self):
        p=self.plan();p['launch_budget']['Candidate']=True
        with self.assertRaises(ValueError):resume.validate_shape(p,self.planpath)
        (self.evidence/'session_candidate01').mkdir(parents=True)
        with self.assertRaisesRegex(ValueError,'no retry'):resume.validate_shape(self.plan(),self.planpath)

    def test_renewed_amendment_record_required_for_authorized_gate(self):
        p=self.plan();p['authorization']['Candidate']=True;p['launch_budget']['Candidate']=1
        with self.assertRaisesRegex(ValueError,'approval record'):resume.validate_shape(p,self.planpath)

    def test_profile_snapshot_detects_extra_or_changed_files(self):
        path=self.profile/'current/beamng.log';path.write_text('original')
        before=resume.profile_records(self.profile/'current')
        path.write_text('changed')
        self.assertNotEqual(before,resume.profile_records(self.profile/'current'))
        path.write_text('original');self.assertEqual(before,resume.profile_records(self.profile/'current'))
        (path.parent/'extra').write_text('unexpected')
        self.assertNotEqual(before,resume.profile_records(self.profile/'current'))

    def test_v2_exit_record_precedes_optional_memory_and_samples_are_objects(self):
        text=(resume.ROOT/'tools/p24r_native_candidate_v2.ps1').read_text(encoding='utf-8-sig')
        self.assertLess(text.index("'exit.local.json'"),text.index("'process_memory.local.json'"))
        self.assertIn('$memorySamples+=[pscustomobject][ordered]@{',text)
        self.assertNotIn('Measure-Object -Property',text)
        self.assertIn('OptionalMeasurementFailure',text)
        self.assertNotIn("New-Item -ItemType Directory -Path $root",text)

    def test_native_windows_powershell_data_only_memory_summary(self):
        cmd="$ErrorActionPreference='Stop'; $memorySamples=@([pscustomobject][ordered]@{WorkingSetBytes=[long]123;PrivateMemoryBytes=[long]456},[pscustomobject][ordered]@{WorkingSetBytes=[long]789;PrivateMemoryBytes=[long]900}); $maxWorkingSet=$null;$maxPrivate=$null; foreach($sample in $memorySamples){if($null -eq $maxWorkingSet -or $sample.WorkingSetBytes -gt $maxWorkingSet){$maxWorkingSet=$sample.WorkingSetBytes};if($null -eq $maxPrivate -or $sample.PrivateMemoryBytes -gt $maxPrivate){$maxPrivate=$sample.PrivateMemoryBytes}};[pscustomobject]@{Working=$maxWorkingSet;Private=$maxPrivate}|ConvertTo-Json -Compress"
        result=subprocess.run(['powershell','-NoProfile','-Command',cmd],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout),{'Working':789,'Private':900})

    def test_unapproved_v2_real_refusal_before_plan_access(self):
        result=subprocess.run(['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File',str(resume.ROOT/'tools/p24r_native_candidate_v2.ps1')],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0);self.assertIn('Renewed explicit approval',result.stderr)
        self.assertFalse(self.evidence.exists())

    def test_actual_optional_summary_block_handles_samples_empty_and_injected_failure(self):
        text=(resume.ROOT/'tools/p24r_native_candidate_v2.ps1').read_text(encoding='utf-8-sig')
        block=text.split('    # Optional diagnostics can become Unknown;',1)[1]
        block='    # Optional diagnostics can become Unknown;'+block.split('    if ($null -eq $exitCode',1)[0]
        samples="@([pscustomobject][ordered]@{WorkingSetBytes=[long]123;PrivateMemoryBytes=[long]456},[pscustomobject][ordered]@{WorkingSetBytes=[long]789;PrivateMemoryBytes=[long]900})"
        for index,(values,inject) in enumerate([(samples,False),('@()',False),(samples,True)]):
            session=self.base/str(index);session.mkdir()
            prefix="$ErrorActionPreference='Stop';$session='"+str(session)+"';$memoryErrors=@();$memorySamples="+values+";function Write-Json($Value,[string]$Path){"
            if inject:prefix+="if($Path.EndsWith('process_memory.local.json')){throw 'injected optional summary failure'};"
            prefix+="ConvertTo-Json -InputObject $Value -Depth 45|Set-Content -LiteralPath $Path -Encoding UTF8};"
            result=subprocess.run(['powershell','-NoProfile','-Command',prefix+block],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            if inject:
                record=resume.load(session/'process_memory_error.local.json')
                self.assertEqual(record['Status'],'Unknown');self.assertTrue(record['NativeExitEvidencePreserved'])
            else:
                record=resume.load(session/'process_memory.local.json')
                self.assertEqual(record['SampleCount'],2 if index==0 else 0)
                self.assertEqual(record['MaxWorkingSetBytes'],789 if index==0 else None)
                self.assertEqual(record['MaxPrivateMemoryBytes'],900 if index==0 else None)

    def test_original_protection_scope_cannot_be_dropped_or_changed(self):
        old=resume.load(resume.OLD_PLAN);p=copy.deepcopy(old)
        retained={row['path']:row for row in old['retention']+old['toolchain']}
        p['retention']=[retained[k] for k in sorted(retained)]
        p['toolchain']=resume.fingerprints(resume.NEW_TOOLCHAIN_PATHS)
        self.assertTrue(resume.verify_inherited_pins(p,old))
        for key in ['source_archives','engine_code','retention','toolchain']:
            changed=copy.deepcopy(p);changed[key]=changed[key][1:]
            with self.assertRaises(ValueError,msg=key):resume.verify_inherited_pins(changed,old)
            changed=copy.deepcopy(p);changed[key][0]['sha256']='0'*64
            if key=='toolchain':
                # The actual file pin is independently checked against disk in
                # preflight; a changed stored digest must fail that same guard.
                with self.assertRaises(ValueError):resume.check_retention(changed[key])
            else:
                with self.assertRaises(ValueError,msg=key):resume.verify_inherited_pins(changed,old)
        changed=copy.deepcopy(p)
        victim=old['toolchain'][0]['path']
        changed['retention']=[row for row in changed['retention'] if row['path']!=victim]
        with self.assertRaisesRegex(ValueError,'toolchain protection'):resume.verify_inherited_pins(changed,old)


if __name__=='__main__':unittest.main()
