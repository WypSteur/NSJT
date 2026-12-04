"""Real guard/policy behavior tests; synthetic observations are not native proof."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p24r_reference_runtime as runtime
from p24r_contracts import interpret_terrain, readiness, SOURCE_MISSION, SOURCE_TERRAIN
from p21b_runtime import prior_bootstrap
from p24_forest_terrain import SOURCE, SOURCE_SHA256, TERRAIN_MATERIAL_MEMBER


def plan_fixture():
    root=runtime.target_profile()
    return {'schema':'nsjt-p24r-reference-1','version':runtime.VERSION,
        'profile':str(root),'effective_userpath':str(root/'current'),
        'executable':str(runtime.EXE),'executable_sha256':runtime.EXE_SHA256,'cwd':str(runtime.EXE.parent),
        'argv':['-userpath',str(root),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener'],
        'source':{'path':str(SOURCE),'sha256':SOURCE_SHA256},
        'logger':{'path':str(runtime.LOGGER),'destination':str(root/'current/lua/ge/extensions/nsjtP24rTerrainReference.lua')},
        'sessions':{phase:str(runtime.EVIDENCE/('session_'+phase.lower()+'01')) for phase in runtime.PHASES},
        'authorization':{phase:False for phase in runtime.PHASES},'launch_budget':{phase:0 for phase in runtime.PHASES},
        'canonical_package':None,'production_candidate':False,
        'python_executable':sys.executable,
        'preparation_protected_snapshot':str(runtime.PREP/'protected_reference.local.json'),
        'allowed_identical_byte_ini':runtime.load(runtime.PREP/'discovery.local.json')['global_ini'],
        'reviews':{'Bootstrap':{'verified':False,'log_sha256':None,'protected_snapshot':None}}}


class GuardTests(unittest.TestCase):
    def setUp(self):
        # Lifecycle guards must be tested in a fresh fixture, not depend on the
        # original reference profile/session still being uncreated after use.
        temp=self.enterContext(tempfile.TemporaryDirectory())
        root=Path(temp)
        self.enterContext(patch.object(runtime,'target_profile',return_value=root/'profile'))
        self.enterContext(patch.object(runtime,'EVIDENCE',root/'evidence'))
        self.enterContext(patch.object(runtime,'PLAN',root/'evidence/plan.local.json'))

    def test_exact_unapproved_plan_is_read_only_valid_shape(self):
        p=plan_fixture()
        runtime.validate_shape(p,runtime.PLAN,'Bootstrap')
        self.assertFalse(any(p['authorization'].values()))
        self.assertEqual(sum(p['launch_budget'].values()),0)
        self.assertFalse(runtime.target_profile().exists())

    def test_completed_or_alias_profile_and_session_rejected(self):
        for field,value in [('profile',str(Path.home()/'BeamNG_P23/roads01')),
                            ('effective_userpath',str(Path.home()/'BeamNG_P20R/probe01/current'))]:
            p=plan_fixture();p[field]=value
            with self.assertRaisesRegex(ValueError,'profile mismatch'):runtime.validate_shape(p,runtime.PLAN,'Bootstrap')
        p=plan_fixture();p['sessions']['Bootstrap']=str(runtime.ROOT/'reports/old_session')
        with self.assertRaisesRegex(ValueError,'session directory'):runtime.validate_shape(p,runtime.PLAN,'Bootstrap')

    def test_source_executable_arguments_and_logger_paths_are_pinned(self):
        mutations=[('argv',['-windowed']),('source',{'path':str(SOURCE),'sha256':'0'*64}),
                   ('cwd',str(runtime.EXE.parent.parent)),('executable_sha256','0'*64)]
        for key,value in mutations:
            p=plan_fixture();p[key]=value
            with self.assertRaises(ValueError):runtime.validate_shape(p,runtime.PLAN,'Bootstrap')
        p=plan_fixture();p['logger']['destination']=str(Path.home()/'wrong.lua')
        with self.assertRaisesRegex(ValueError,'Logger'):runtime.validate_shape(p,runtime.PLAN,'Bootstrap')

    def test_authorization_types_budgets_and_unknown_phases_fail(self):
        p=plan_fixture();p['launch_budget']['Bootstrap']=2
        with self.assertRaisesRegex(ValueError,'zero/one'):runtime.validate_shape(p,runtime.PLAN,'Bootstrap')
        p=plan_fixture();p['authorization']['Bootstrap']='yes'
        with self.assertRaisesRegex(ValueError,'Explicit boolean'):runtime.validate_shape(p,runtime.PLAN,'Bootstrap')
        p=plan_fixture();p['canonical_package']='unreviewed.zip'
        with self.assertRaisesRegex(ValueError,'not a canonical'):runtime.validate_shape(p,runtime.PLAN,'Bootstrap')
        with self.assertRaisesRegex(ValueError,'two original-reference'):runtime.validate_shape(plan_fixture(),runtime.PLAN,'Pair')

    def test_reference_cannot_skip_explicit_bootstrap_evidence_review(self):
        with self.assertRaisesRegex(ValueError,'review required'):prior_bootstrap(plan_fixture())

    def test_protected_baseline_or_ini_exception_cannot_be_redirected(self):
        p=plan_fixture();p['allowed_identical_byte_ini']='C:\\arbitrary.ini'
        with self.assertRaisesRegex(ValueError,'reviewed global'):runtime.validate_shape(p,runtime.PLAN,'Bootstrap')
        p=plan_fixture();p['preparation_protected_snapshot']=str(runtime.PREP/'old.json')
        with self.assertRaisesRegex(ValueError,'baseline path'):runtime.validate_shape(p,runtime.PLAN,'Bootstrap')
        p=plan_fixture();p['reviews']['Bootstrap'].update(verified=True,protected_snapshot='C:\\wrong.json')
        with self.assertRaisesRegex(ValueError,'actual protected-after'):runtime.validate_shape(p,runtime.PLAN,'Reference')

    def test_modified_original_source_is_rejected_without_writes(self):
        row={'path':str(SOURCE),'sha256':'0'*64,'size_bytes':SOURCE.stat().st_size,'mtime_ns':SOURCE.stat().st_mtime_ns}
        with self.assertRaisesRegex(ValueError,'Immutable source'):runtime.source_check([row])

    def test_completed_session_still_refuses_retry_in_fresh_fixture(self):
        p=plan_fixture()
        Path(p['sessions']['Bootstrap']).mkdir(parents=True)
        with self.assertRaisesRegex(ValueError,'Attempt record already exists; no retries'):
            runtime.validate_shape(p,runtime.PLAN,'Bootstrap')


class DirectBindingInterpretationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with zipfile.ZipFile(SOURCE) as archive:cls.definitions=json.loads(archive.read(TERRAIN_MATERIAL_MEMBER))

    def observation(self,diffuse):
        return {'mission':SOURCE_MISSION,'terrain':{'terrainFile':SOURCE_TERRAIN,'materialCount':1},
            'selectedMaterials':[{'nativeZeroBasedIndex':0,'material':{'className':'TerrainMaterial',
                'internalName':'ASPHALT','groundmodelName':'ASPHALT','diffuseMap':diffuse}}]}

    def test_both_actual_source_paths_discriminate_without_claiming_runtime_success(self):
        for definition in self.definitions.values():
            result=interpret_terrain(self.observation(definition['diffuseMap']))
            self.assertEqual(result['status'],'Observed direct TerrainBlock material fields')
            self.assertFalse(result['dry_freeroam_ready'])
            self.assertFalse(result['native_contact_verified'])
            self.assertFalse(result['dictionary_registration_order_proven'])

    def test_global_registration_alone_never_proves_terrain_binding(self):
        result=interpret_terrain({'mission':SOURCE_MISSION,'terrain':{'terrainFile':SOURCE_TERRAIN,'materialCount':1},
                                 'registeredDefinitions':list(self.definitions.values())})
        self.assertEqual(result['status'],'Unknown')

    def test_unknown_texture_wrong_class_hybrid_ground_or_wrong_mission_stay_unknown(self):
        good=self.observation(next(iter(self.definitions.values()))['diffuseMap'])
        for field,value in [('diffuseMap',{'status':'Unknown'}),('diffuseMap','invented.png'),
                            ('className','Material'),('groundmodelName','ASPHALT_WET')]:
            record=copy.deepcopy(good);record['selectedMaterials'][0]['material'][field]=value
            self.assertEqual(interpret_terrain(record)['status'],'Unknown')
        record=copy.deepcopy(good);record['mission']='/levels/other/main.level.json'
        self.assertEqual(interpret_terrain(record)['status'],'Unknown')

    def test_readiness_separates_optional_features_and_keeps_mandatory_gate(self):
        r=readiness()
        self.assertIn('Blocked',r['dry_freeroam_technical_candidate']['status'])
        self.assertFalse(r['canonical_package_released'])
        self.assertFalse(r['environment']['Airplanes']['blocks_geometry_physics_by_itself'])
        satellite=r['environment']['satellite_authoring_uri']
        self.assertTrue(satellite['geometry_and_cooked_texture_retained'])
        self.assertFalse(satellite['fabricated_image'])
        self.assertFalse(satellite['full_bigmap_equivalent'])


if __name__=='__main__':unittest.main()
