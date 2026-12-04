"""Source-specific static integration regressions; these never run BeamNG."""
import copy
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p21_probe as probe
import p21_runtime as runtime

ROOT=Path(__file__).resolve().parents[1]
SOURCES=ROOT.parent/'Initial D The Arcade Map Ports'
TEMPLATE=Path(r'D:\SteamLibrary\steamapps\common\BeamNG.drive\content\levels\template.zip')


class TextureResolutionTests(unittest.TestCase):
    def test_spawn_candidate_explains_control_and_corrects_yaw_algebra(self):
        # Actual saved Control sample, not an invented engine verification.
        intended=np.array([.7357592258091427,.6772432071543656])
        observed=np.array([.73133599758148,-.67522275447845]);observed/=np.linalg.norm(observed)
        old_prediction=intended*np.array([1,-1])
        self.assertLess(np.degrees(np.arccos(np.clip(observed@old_prediction,-1,1))),.1)
        matrix=np.array(probe.spawn_rotation(intended)).reshape(3,3)
        np.testing.assert_allclose(matrix.T@np.array([0,-1,0]),np.r_[intended,0],atol=1e-12)
        np.testing.assert_allclose(matrix.T@matrix,np.eye(3),atol=1e-12)
        self.assertAlmostEqual(np.linalg.det(matrix),1)

    def test_invalid_spawn_directions_are_rejected(self):
        for direction in ([0,0],[float('nan'),1],[0,1,0]):
            with self.assertRaises(ValueError):probe.spawn_rotation(direction)

    def test_native_log_non_utf8_device_text_does_not_block_evidence(self):
        # The actual P2.1 bootstrap contains a standalone 0xe9 byte. Lifecycle
        # evidence is ASCII; raw bytes must remain intact during tolerant reads.
        raw=b'Virtual Filesystem: user path: C:\\isolated\\current\\ (Command line)\nP\xe9ripherique\nd3d12 render initialized\n'
        with tempfile.TemporaryDirectory(prefix='p21-log-test-') as directory:
            p=Path(directory)/'beamng.log';p.write_bytes(raw)
            result=runtime.read_runtime_log(p)
            self.assertIn('d3d12 render initialized',result)
            self.assertIn('Virtual Filesystem: user path:',result)
            self.assertEqual(p.read_bytes(),raw)

    def test_original_reference_is_preserved_for_dds_candidate(self):
        ref='/levels/Stage/road.color.png'
        r=probe.resolve_texture(ref,{'levels/stage/road.color.dds':'levels/stage/road.color.dds'})
        self.assertEqual(r['reference'],ref)
        self.assertIn('unverified',r['resolution'])

    def test_missing_dependency_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'Unresolved texture'):
            probe.resolve_texture('/levels/stage/missing.png',{})


@unittest.skipUnless(TEMPLATE.exists() and (SOURCES/'gameproject_akagi.zip').exists(),
                     'Local private sources/template unavailable; integration checks not run')
class ActualProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='beamng-p21-tests-')
        cls.base=Path(cls.temp.name)
        cls.reference=cls.base/'reference'
        probe.build(SOURCES,TEMPLATE,cls.reference)

    @classmethod
    def tearDownClass(cls): cls.temp.cleanup()

    def setUp(self):
        self.root=self.base/self._testMethodName
        shutil.copytree(self.reference,self.root)

    def reseal(self,variant='control'):
        root=self.root/variant
        probe.dump(root/'files.sha256.json',{
            p.relative_to(root).as_posix():probe.sha(p) for p in root.rglob('*')
            if p.is_file() and p.name!='files.sha256.json'})

    def test_actual_two_complete_chains_validate(self):
        result=probe.verify(self.root)
        self.assertEqual(result['control']['roads'],2)
        self.assertEqual(result['pair']['roads'],4)
        self.assertEqual(result['pair']['materials'],7)
        self.assertFalse(result['pair']['runtime_verified'])

    def test_repeat_build_is_byte_identical(self):
        other=self.base/'repeat-build'
        probe.build(SOURCES,TEMPLATE,other)
        for p in self.reference.rglob('*'):
            if p.is_file(): self.assertEqual(p.read_bytes(),(other/p.relative_to(self.reference)).read_bytes())

    def test_unexpected_file_fails_ledger(self):
        (self.root/'control/rogue.lua').write_text('return {}')
        with self.assertRaisesRegex(ValueError,'ledger'): probe.verify(self.root)

    def test_support_floor_is_rejected_even_with_resealed_ledger(self):
        p=self.root/'control/levels'/probe.LEVEL/'main/MissionGroup/p21_roads/items.level.json'
        with p.open('a') as f: f.write(json.dumps(probe.record('floor','GroundPlane','p21_roads'))+'\n')
        self.reseal()
        with self.assertRaisesRegex(ValueError,'support/collision class'): probe.verify(self.root)

    def test_collision_rewrite_is_rejected_even_with_resealed_ledger(self):
        p=self.root/'control/levels'/probe.LEVEL/'main/MissionGroup/p21_roads/items.level.json'
        rows=[json.loads(x) for x in p.read_text().splitlines()]
        rows[0]['collisionType']='None';probe.ndjson(p,rows);self.reseal()
        with self.assertRaisesRegex(ValueError,'relationship changed'): probe.verify(self.root)

    def test_material_rewrite_is_rejected_even_with_resealed_ledger(self):
        p=self.root/'control/levels'/probe.LEVEL/'art/road_subset.materials.json'
        d=json.loads(p.read_text());next(iter(d.values()))['groundType']='DIRT'
        probe.dump(p,d);self.reseal()
        with self.assertRaisesRegex(ValueError,'Material definition mutated'): probe.verify(self.root)

    def test_unsupported_spawn_is_rejected_even_with_resealed_ledger(self):
        p=self.root/'control/manifest.json';d=json.loads(p.read_text())
        d['dependencies'][0]['placement']['surface_support_m'][0]+=1000
        probe.dump(p,d);self.reseal()
        with self.assertRaisesRegex(ValueError,'no source road triangle support'):probe.verify(self.root)

    def test_existing_build_is_not_overwritten(self):
        with self.assertRaisesRegex(ValueError,'exists'):probe.build(SOURCES,TEMPLATE,self.root)

    def test_actual_road_displacement_is_rejected(self):
        p=self.root/'control/levels'/probe.LEVEL/'main/MissionGroup/p21_roads/items.level.json'
        rows=[json.loads(x) for x in p.read_text().splitlines()]
        rows[0]['position'][0]+=10;probe.ndjson(p,rows);self.reseal()
        with self.assertRaisesRegex(ValueError,'Non-rigid placement'):probe.verify(self.root)

    def test_actual_spawn_displacement_is_rejected(self):
        p=self.root/'control/levels'/probe.LEVEL/'main/MissionGroup/PlayerDropPoints/items.level.json'
        rows=[json.loads(x) for x in p.read_text().splitlines()]
        rows[0]['position'][0]+=100;probe.ndjson(p,rows);self.reseal()
        with self.assertRaisesRegex(ValueError,'Actual spawn differs'):probe.verify(self.root)

    def test_package_matches_only_generated_level_files(self):
        import zipfile
        target=self.base/'control-test.zip'
        runtime.package(self.root,'control',target)
        with zipfile.ZipFile(target) as z:
            self.assertTrue(all(n.startswith('levels/'+probe.LEVEL+'/') for n in z.namelist()))
            self.assertFalse(any(n.endswith(('.dae','.dds')) for n in z.namelist()))
            self.assertIn('levels/'+probe.LEVEL+'/_preview.png',z.namelist())
        with self.assertRaisesRegex(ValueError,'exists'):runtime.package(self.root,'control',target)


if __name__=='__main__':unittest.main()
