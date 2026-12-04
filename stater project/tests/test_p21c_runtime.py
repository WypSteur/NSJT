"""Actual guard/candidate checks; no renderer or effective-binding simulation."""
import copy
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import p21c_runtime as runtime
from p21_runtime import load
from p21_probe import sha


class SkinGuards(unittest.TestCase):
    def plan(self,directory,root):
        exe=r'D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe'
        return dict(profile=str(root),effective_userpath=str(root/'current'),version=runtime.VERSION,
            executable_sha256=runtime.EXE_SHA256,executable=exe,cwd=str(Path(exe).parent),
            argv=['-userpath',str(root),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener'],
            sessions={s:str(directory/('session_'+s.lower()+'01')) for s in runtime.PHASES})

    def test_only_fresh_profile_and_known_arguments(self):
        with tempfile.TemporaryDirectory() as name:
            directory=Path(name);root=directory/'fresh'
            with patch.object(runtime,'target_profile',return_value=root):
                p=self.plan(directory,root);runtime.validate_shape(p,directory/'plan.json','Bootstrap')
                bad=copy.deepcopy(p);bad['profile']=str(Path.home()/'BeamNG_P21B/conflict01')
                with self.assertRaisesRegex(ValueError,'fresh P2.1C'):runtime.validate_shape(bad,directory/'plan.json','Bootstrap')
                bad=copy.deepcopy(p);bad['argv'].append('-gfx')
                with self.assertRaisesRegex(ValueError,'Arguments'):runtime.validate_shape(bad,directory/'plan.json','Bootstrap')

    def test_completed_phase_names_and_retry_markers_rejected(self):
        with self.assertRaisesRegex(ValueError,'Only new'):runtime.validate_shape({},'x','Characterize')
        with tempfile.TemporaryDirectory() as name:
            directory=Path(name);root=directory/'fresh'
            with patch.object(runtime,'target_profile',return_value=root):
                p=self.plan(directory,root);Path(p['sessions']['Skin']).mkdir()
                with self.assertRaisesRegex(ValueError,'no retry'):runtime.validate_shape(p,directory/'plan.json','Skin')

    def test_unreviewed_bootstrap_cannot_enable_skin(self):
        with self.assertRaisesRegex(ValueError,'coordinator evidence'):
            runtime.prior_bootstrap({'reviews':{'Bootstrap':{'verified':False}}})

    def test_existing_byte_exact_candidate_and_source_equivalence(self):
        package=runtime.BUILD/'japan_p21b_material_skin.zip'
        if not package.exists():self.skipTest('Private prepared candidate not supplied')
        import hashlib,zipfile
        with zipfile.ZipFile(package) as z:entries={n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}
        r={'variant':'skin','path':str(package),'sha256':runtime.SKIN_SHA,'entries':entries}
        runtime.validate_package(r)
        bad=copy.deepcopy(r);bad['variant']='order_ab'
        with self.assertRaisesRegex(ValueError,'Only byte-identical'):runtime.validate_package(bad)
        bad=copy.deepcopy(r);bad['entries'].pop(next(iter(bad['entries'])))
        with self.assertRaisesRegex(ValueError,'differs'):runtime.validate_package(bad)
        manifest=load(runtime.BUILD/'skin/manifest.json')
        for source in manifest['dependencies']:
            pilot=source['pilot'];path=runtime.BUILD/'skin/levels/japan_p21b_material/art'/('010_akina.materials.json' if pilot=='akina' else '020_akagi.materials.json')
            definition=next(iter(load(path).values()));expected=copy.deepcopy(source['definition'])
            expected['name']=expected['mapTo']='p21b_'+pilot+'_MI_Comn_car_A_00'
            self.assertEqual(definition,expected)
            self.assertEqual('opacityMap' in definition['Stages'][0],pilot=='akina')


if __name__=='__main__':unittest.main()
