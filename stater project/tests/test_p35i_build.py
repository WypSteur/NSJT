"""Actual complete private package checks; no extraction, staging or game execution."""
import copy,hashlib,io,json,sys,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p35i_build as b


class IntegratedPackage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.release=b.DATA/'release01';cls.manifest=b.world.load(cls.release/'manifest.json')

    def test_actual_package_source_geometry_terrain_registry_and_active_ownership(self):
        r=b.verify_package(self.release/'not_so_japan_toge.zip',self.manifest)
        self.assertEqual(r['canonical_DAE_payloads_unchanged'],1355)
        self.assertEqual(r['scene_counts']['TSStatic'],2367)
        old=b.world.load(b.world.ACCEPTED/'registry.json');new=b.world.load(self.release/'registry.json')
        index={r['canonical_id']:r for r in new['resources']}
        for r in old['resources']:self.assertEqual(r,index[r['canonical_id']])
        self.assertEqual(len(index),1985)
        with zipfile.ZipFile(self.release/'not_so_japan_toge.zip') as z:
            self.assertFalse(any('/art/generated/connectors/' in n for n in z.namelist()))
            scenes=[r for n in z.namelist() if n.endswith('/items.level.json') for r in b.world.lines(z.read(n))]
            markers=[r for r in scenes if r['name'].startswith('p35i_')]
            self.assertEqual(len(markers),9);self.assertEqual(sum(r['collisionType']=='None' for r in markers),8)
            control=next(r for r in markers if r['collisionType']!='None')
            self.assertEqual(control['position'],[10000,-10000,100])
            self.assertEqual(json.loads(z.read(b.BASE+'info.json'))['defaultSpawnPointName'],b.PARKING)
        terrain=[r for r in b.world.load(self.release/'source_disposition.json') if r['class']=='TerrainBlock']
        self.assertEqual(len(terrain),2)
        self.assertTrue(all(r.get('original_native_record') and r.get('adoption_record_sha256') for r in terrain))

    def test_actual_complete_repeat_ZIP_hash_without_redundant_disk_build(self):
        files,excluded,registry,ledger,resources,closure=b.prepare()
        self.assertEqual(registry,b.world.load(self.release/'registry.json'))
        self.assertEqual(ledger,b.world.load(self.release/'source_disposition.json'))
        with zipfile.ZipFile(b.world.ACCEPTED/'not_so_japan_toge.zip') as base,io.BytesIO() as memory:
            hashes,preserved=b.write_zip(memory,base,files,excluded)
            self.assertEqual(hashlib.sha256(memory.getbuffer()).hexdigest(),self.manifest['package_sha256'])
        self.assertEqual(hashes,self.manifest['files']);self.assertEqual(preserved,self.manifest['inherited_payloads_unchanged'])
        self.assertEqual(closure,self.manifest['dependency_verification'])

    def test_unapproved_or_widened_adoption_fails_before_output(self):
        load=b.world.load
        for change in ({'approved':False},{'option':'C'},{'game_launch_authorized':True},{'runtime_staging_authorized':True}):
            def modified(path):
                value=load(path)
                return {**value,**change} if Path(path)==b.APPROVAL else value
            with self.subTest(change=change),patch.object(b.world,'load',side_effect=modified),self.assertRaisesRegex(ValueError,'bounded Option B'):
                b.prepare()
        with self.assertRaisesRegex(ValueError,'Fresh release'):b.build(self.release)


if __name__=='__main__':unittest.main()
