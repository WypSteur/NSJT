"""Selector-repaired native gate guards; never launches or stages BeamNG."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p24r_selector_runtime as runtime


class SelectorRuntimeGuards(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.base=Path(self.temp.name);self.profile=self.base/'akina02';self.evidence=self.base/'runtime'
        for obj,key,value in [(runtime,'target_profile',lambda:self.profile),(runtime,'EVIDENCE',self.evidence),(runtime,'PLAN',self.evidence/'plan.local.json')]:
            p=patch.object(obj,key,value);p.start();self.addCleanup(p.stop)

    def plan(self):
        root=self.profile;current=root/'current'
        return {'schema':'nsjt-p24r-selector-runtime-1','profile':str(root),'effective_userpath':str(current),
            'version':runtime.VERSION,'executable_sha256':runtime.EXE_SHA256,'executable':str(runtime.EXE),'cwd':str(runtime.EXE.parent),
            'argv':['-userpath',str(root),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener'],
            'package':{'path':str(runtime.BUILD/'not_so_japan_toge.zip'),'destination':str(current/'mods/not_so_japan_toge.zip')},
            'manifest':{'path':str(runtime.BUILD/'manifest.json')},'original_zip_runtime_dependency':False,'production_behavior_acceptance':False,
            'logger':{'path':str(runtime.LOGGER),'destination':str(current/'lua/ge/extensions/nsjtP24rCandidateReference.lua')},
            'preparation_protected_snapshot':str(runtime.PREP/'protected_reference.local.json'),'allowed_identical_byte_ini':'pinned_ini',
            'python_executable':sys.executable,'sessions':{x:str(self.evidence/('session_'+x.lower()+'01')) for x in runtime.PHASES},
            'authorization':{x:False for x in runtime.PHASES},'launch_budget':{x:0 for x in runtime.PHASES},'reviews':{'Bootstrap':{'verified':False}}}

    def validate(self,p,phase='Bootstrap'):
        with patch.object(runtime,'load',return_value={'global_ini':'pinned_ini'}):return runtime.validate_shape(p,runtime.PLAN,phase)

    def test_exact_fresh_two_gate_plan_shape(self):
        self.validate(self.plan());self.assertEqual(runtime.PHASES,('Bootstrap','Candidate'))
        self.assertEqual(runtime.BUILD,runtime.ROOT/'build/p24r_akina/release03')

    def test_completed_profile_or_other_runtime_arguments_refused(self):
        p=self.plan();p['profile']=str(Path.home()/'BeamNG_P24R/akina01')
        with self.assertRaises(ValueError):self.validate(p)
        p=self.plan();p['argv'].append('-windowed')
        with self.assertRaises(ValueError):self.validate(p)

    def test_existing_attempt_and_profile_refuse_reuse(self):
        self.profile.mkdir()
        with self.assertRaises(ValueError):self.validate(self.plan())
        self.profile.rmdir();(self.evidence/'session_bootstrap01').mkdir(parents=True)
        with self.assertRaises(ValueError):self.validate(self.plan())

    def test_source_zip_or_wrong_logger_destination_refused(self):
        p=self.plan();p['original_zip_runtime_dependency']=True
        with self.assertRaises(ValueError):self.validate(p)
        p=self.plan();p['logger']['destination']=str(Path.home()/'BeamNG_P24R/akina01/current/logger.lua')
        with self.assertRaises(ValueError):self.validate(p)

    def test_candidate_needs_actual_clean_bootstrap_review(self):
        with self.assertRaisesRegex(ValueError,'evidence review'):runtime.prior_bootstrap(self.plan())

    def test_manifest_requires_same_full_source_scope_and_ui_only_delta(self):
        m=runtime.load(runtime.ROOT/'build/p24r_akina/release01/manifest.json')
        m['schema']='nsjt-p24r-akina-selector-candidate-1'
        m['selector_correction']={'source_package_sha256':'12779e42a98376d5004e3024f0e539447d38cc91812f5357173ff8aed20cf612','changed_runtime_files':['levels/not_so_japan_toge/info.json'],'geometry_scene_forest_unchanged':True,'native_selection_verified':False}
        self.assertTrue(runtime.verify_manifest(m))
        for key,value in [('source_counts',{}),('native_acceptance','Passed'),('source_zip_runtime_dependencies',['original.zip']),('blockers',['missing terrain'])]:
            changed=copy.deepcopy(m);changed[key]=value
            with self.assertRaises(ValueError):runtime.verify_manifest(changed)
        changed=copy.deepcopy(m);changed['selector_correction']['geometry_scene_forest_unchanged']=False
        with self.assertRaises(ValueError):runtime.verify_manifest(changed)

    def test_mission_classifier_demands_one_canonical_load_only(self):
        good="1|I|GELua.levelLoading| Level loading: '/levels/not_so_japan_toge/'...\n2|I|GELua.levelLoading| Level loaded: /levels/not_so_japan_toge/main.level.json"
        self.assertTrue(runtime.classify_mission_load(good)['canonical_mission_loaded_once'])
        self.assertFalse(runtime.classify_mission_load(good+good)['canonical_mission_loaded_once'])
        self.assertFalse(runtime.classify_mission_load('')['canonical_mission_loaded_once'])
        wrong=runtime.classify_mission_load(good.replace('not_so_japan_toge','west_coast_usa'))
        self.assertTrue(wrong['wrong_levels']);self.assertFalse(wrong['canonical_mission_loaded_once'])

    def test_actual_failed_selector_log_reports_wrong_mission(self):
        log=runtime.read_runtime_log(runtime.ROOT/'reports/p24r_candidate_runtime02/session_candidate01/runtime/beamng.log')
        result=runtime.classify_mission_load(log)
        self.assertFalse(result['canonical_mission_loaded_once'])
        self.assertIn('/levels/west_coast_usa/main.level.json',result['wrong_levels'])

    def test_protection_pin_lists_must_match_frozen_preparation(self):
        prep=self.base/'prep';prep.mkdir()
        values={'discovery.local.json':{},'protected_reference.local.json':{},'sources_before.local.json':[{'path':'source','sha256':'abc'}],'engine_before.local.json':[{'path':'engine','sha256':'def'}],'retention_before.local.json':[{'path':'history','sha256':'123'}]}
        for name,value in values.items():(prep/name).write_text(json.dumps(value))
        p={'source_archives':values['sources_before.local.json'],'engine_code':values['engine_before.local.json'],'retention':values['retention_before.local.json'],'preparation_records':runtime.fingerprints(list(prep.iterdir()))}
        with patch.object(runtime,'PREP',prep):
            self.assertTrue(runtime.verify_preparation_scope(p))
            for key in ['source_archives','engine_code','retention']:
                changed=copy.deepcopy(p);changed[key]=[]
                with self.assertRaises(ValueError):runtime.verify_preparation_scope(changed)

    def test_missing_capture_wrong_level_is_test_failure_not_integrity_failure(self):
        p=self.plan();current=Path(p['effective_userpath']);mods=current/'mods';mods.mkdir(parents=True)
        archive=mods/'not_so_japan_toge.zip';archive.write_bytes(b'test fixture')
        p['package']['sha256']=runtime.sha(archive)
        logger=Path(p['logger']['destination']);logger.parent.mkdir(parents=True);logger.write_text('fixture');p['logger']['sha256']=runtime.sha(logger)
        session=Path(p['sessions']['Candidate']);(session/'runtime').mkdir(parents=True)
        (session/'runtime/beamng.log').write_text("1|I|GELua.levelLoading| Level loaded: /levels/west_coast_usa/main.level.json\n")
        p.update(source_archives=[],toolchain=[],retention=[],engine_code=[])
        with patch.object(runtime,'load',return_value=p),patch.object(runtime,'source_check',return_value=0),patch.object(runtime,'check_retention',return_value=None),patch.object(runtime,'check_engine_records',return_value=None),patch.object(runtime,'verify_package',return_value=True):
            result=runtime.collect(runtime.PLAN,'Candidate')
        self.assertEqual(result['errors'],[])
        self.assertEqual(result['native_gate_status'],'Failed')
        self.assertTrue(result['test_failures'])

    def test_wrapper_refuses_unapproved_before_profile_access(self):
        result=subprocess.run(['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File',str(runtime.ROOT/'tools/p24r_native_selector.ps1')],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0);self.assertIn('Renewed explicit approval',result.stderr)
        self.assertFalse(self.profile.exists())

    def test_native_wrapper_preserves_exit_before_optional_memory(self):
        text=(runtime.ROOT/'tools/p24r_native_selector.ps1').read_text(encoding='utf-8-sig')
        self.assertLess(text.index("'exit.local.json'"),text.index("'process_memory.local.json'"))
        self.assertIn('[pscustomobject][ordered]@{',text);self.assertNotIn('Measure-Object -Property',text)
        self.assertIn('OptionalMeasurementFailure',text)


if __name__=='__main__':unittest.main()
