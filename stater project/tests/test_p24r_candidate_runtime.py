"""Real guard behavior; never creates a BeamNG profile or starts the game."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import re
from unittest.mock import patch
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p24r_candidate_runtime as runtime


class CandidateGuards(unittest.TestCase):
    def plan(self):
        root=runtime.target_profile();current=root/'current'
        return {'schema':'nsjt-p24r-candidate-1','profile':str(root),'effective_userpath':str(current),
                'version':runtime.VERSION,'executable_sha256':runtime.EXE_SHA256,'executable':str(runtime.EXE),'cwd':str(runtime.EXE.parent),
                'argv':['-userpath',str(root),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener'],
                'package':{'path':str(runtime.BUILD/'not_so_japan_toge.zip'),'destination':str(current/'mods/not_so_japan_toge.zip')},
                'manifest':{'path':str(runtime.BUILD/'manifest.json')},'original_zip_runtime_dependency':False,'production_behavior_acceptance':False,
                'logger':{'path':str(runtime.LOGGER),'destination':str(current/'lua/ge/extensions/nsjtP24rCandidateReference.lua')},
                'preparation_protected_snapshot':str(runtime.PREP/'protected_reference.local.json'),'allowed_identical_byte_ini':'pinned_ini',
                'python_executable':sys.executable,'sessions':{x:str(runtime.EVIDENCE/('session_'+x.lower()+'01')) for x in runtime.PHASES},
                'authorization':{x:False for x in runtime.PHASES},'launch_budget':{x:0 for x in runtime.PHASES},
                'reviews':{'Bootstrap':{'verified':False}}}

    def validate(self,p,phase='Bootstrap'):
        with patch.object(runtime,'load',return_value={'global_ini':'pinned_ini'}):
            return runtime.validate_shape(p,runtime.PLAN,phase)

    def test_reviewed_two_gate_shape_is_accepted(self):
        self.validate(self.plan())
        self.assertEqual(runtime.PHASES,('Bootstrap','Candidate'))

    def test_extra_argument_rejected(self):
        p=self.plan();p['argv'].append('-gfx');
        with self.assertRaisesRegex(ValueError,'Arguments'):self.validate(p)

    def test_original_zip_and_other_profile_rejected(self):
        for field,value in [('original_zip_runtime_dependency',True),('profile',str(Path.home()/'BeamNG_P23/roads01'))]:
            p=self.plan();p[field]=value
            with self.assertRaises(ValueError):self.validate(p)

    def test_package_destination_and_source_unchangeable(self):
        for field in ['path','destination']:
            p=self.plan();p['package'][field]=str(Path.home()/'gameproject_akina_day_dry.zip')
            with self.assertRaisesRegex(ValueError,'package'):self.validate(p)

    def test_no_third_phase_or_boolean_budget(self):
        with self.assertRaises(ValueError):self.validate(self.plan(),'Pair')
        p=self.plan();p['launch_budget']['Bootstrap']=True
        with self.assertRaisesRegex(ValueError,'budgets'):self.validate(p)

    def test_existing_session_refuses_retry(self):
        with tempfile.TemporaryDirectory() as temp:
            evidence=Path(temp);(evidence/'session_bootstrap01').mkdir()
            with patch.object(runtime,'EVIDENCE',evidence),patch.object(runtime,'PLAN',evidence/'plan.local.json'):
                with self.assertRaisesRegex(ValueError,'no retries'):self.validate(self.plan())

    def test_unreviewed_bootstrap_never_releases_candidate(self):
        p=self.plan()
        with self.assertRaisesRegex(ValueError,'evidence review required'):runtime.prior_bootstrap(p)

    def test_package_pin_mutation_and_noncanonical_entries_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp);z=base/'not_so_japan_toge.zip';manifest=base/'manifest.json';manifest.write_text('{}')
            with zipfile.ZipFile(z,'w') as out:out.writestr('levels/not_so_japan_toge/info.json','{}')
            p={'package':{'path':str(z),'sha256':runtime.sha(z),'size_bytes':z.stat().st_size},'manifest':{'path':str(manifest),'sha256':runtime.sha(manifest)}}
            self.assertTrue(runtime.verify_package(p))
            z.write_bytes(z.read_bytes()+b'x')
            with self.assertRaisesRegex(ValueError,'package changed'):runtime.verify_package(p)
            with zipfile.ZipFile(z,'w') as out:out.writestr('levels/gameproject_akina_day_dry/info.json','{}')
            p['package'].update(sha256=runtime.sha(z),size_bytes=z.stat().st_size)
            with self.assertRaisesRegex(ValueError,'noncanonical'):runtime.verify_package(p)

    def test_wrapper_unapproved_real_refusal_before_profile_or_plan_access(self):
        profile=runtime.target_profile();self.assertFalse(profile.exists())
        result=subprocess.run(['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File',str(runtime.ROOT/'tools/p24r_native_candidate.ps1')],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('Renewed explicit approval',result.stderr)
        self.assertFalse(profile.exists())

    def test_actual_candidate_manifest_releases_only_static_complete_scope(self):
        manifest=runtime.load(runtime.BUILD/'manifest.json')
        self.assertTrue(runtime.verify_manifest(manifest))
        for field,value in [('native_acceptance','Passed'),('source_counts',{}),('placement',{'scale':2}),('source_zip_runtime_dependencies',['original.zip']),('blockers',['missing terrain']),('runtime_preparation_ready',False)]:
            changed=copy.deepcopy(manifest);changed[field]=value
            with self.assertRaises(ValueError):runtime.verify_manifest(changed)

    def test_actual_logger_targets_canonical_types_and_spawns_without_mutation(self):
        text=runtime.LOGGER.read_text(encoding='utf-8')
        base=runtime.BUILD/'runtime_tree/levels/not_so_japan_toge'
        types=json.loads((base/'art/forest/managedItemData.json').read_text())
        info=json.loads((base/'info.json').read_text())
        self.assertEqual(len(types),20)
        for name in types:self.assertIn(name,text)
        for spawn in info['spawnPoints']:self.assertIn(spawn['objectname'],text)
        for method in ['getMaterial(i)','getMaterials()','getMaterialName','getGroundmodelName','getDiffuseMap']:
            self.assertIn(method,text)
        self.assertIn('P24R_CANDIDATE_CAPTURE_COMPLETE',text)
        self.assertIn('/levels/not_so_japan_toge/main.level.json',text)
        for bad in ['findOrCreate(',':setField(',':setMaterial(',':save(',':delete(']:self.assertNotIn(bad,text)
        self.assertIn('forestPlacementCountVerified=false',text)

    def test_logger_destination_cannot_escape_new_profile(self):
        p=self.plan();p['logger']['destination']=str(Path.home()/'BeamNG_P23/roads01/current/lua/logger.lua')
        with self.assertRaisesRegex(ValueError,'logger path'):self.validate(p)

    def test_exact_logger_catalog_matches_actual_scene_and_type_table(self):
        text=runtime.LOGGER.read_text(encoding='utf-8')
        base=runtime.BUILD/'runtime_tree/levels/not_so_japan_toge'
        scene=runtime.load(runtime.BUILD/'manifests/scene.json')
        manager=re.search(r"local mappedForestName = '([^']+)'",text).group(1)
        self.assertEqual(manager,scene['source_name_to_generated']['theForest'])
        objects=[json.loads(line) for path in base.rglob('items.level.json') for line in path.read_text().splitlines()]
        self.assertEqual([x['name'] for x in objects if x['class']=='Forest'],[manager])
        forest_array=text.split('local expectedForestTypes = {',1)[1].split('}',1)[0]
        names=re.findall(r'"([^"]+)"',forest_array)
        self.assertEqual(names,sorted(runtime.load(base/'art/forest/managedItemData.json')))
        spawn_array=text.split('local expectedSpawns = {',1)[1].split('}',1)[0]
        spawns=re.findall(r"'([^']+)'",spawn_array)
        self.assertEqual(spawns,[x['objectname'] for x in runtime.load(base/'info.json')['spawnPoints']])
        self.assertEqual(sorted(spawns),sorted(x['name'] for x in objects if x['class']=='SpawnSphere'))


if __name__=='__main__':unittest.main()
