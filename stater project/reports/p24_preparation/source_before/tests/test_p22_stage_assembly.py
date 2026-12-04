import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p22_stage_assembly as assembly
from p1_geometry import load_scene_records

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT.parent/'Initial D The Arcade Map Ports'


class FullStagePreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config=json.loads((ROOT/'configs/p22_stage_assembly.json').read_text())
        cls.source={}
        for pilot,(stage,expected) in assembly.PILOTS.items():
            path=SOURCES/(stage+'.zip')
            if not path.exists():
                raise unittest.SkipTest('Private pilot ZIPs not locally supplied')
            if assembly.sha(path)!=expected:
                raise AssertionError('Private source ZIP differs from source pin')
            with zipfile.ZipFile(path) as z:
                cls.source[pilot]=load_scene_records(z)

    def test_every_real_scene_record_and_collision_field_survives(self):
        for pilot,records in self.source.items():
            generated,report=assembly.remap_scene(records,pilot,self.config['placements'][pilot],2201)
            self.assertEqual(len(generated),len(records))
            for before,after in zip(records,generated):
                for key in ['class','shapeName','collisionType','isRenderEnabled','decalType','scale','hidden','meshCulling','rotationMatrix']:
                    self.assertEqual(before.get(key),after.get(key),(pilot,assembly.source_key(before),key))
                self.assertEqual(set(before)-{'_member','_line'},set(after)-({'position','persistentId','name'}-set(before)))

    def test_actual_duplicate_spawn_ids_become_unique_and_stable(self):
        for pilot,records in self.source.items():
            a,report=assembly.remap_scene(records,pilot,self.config['placements'][pilot],2201)
            b,_=assembly.remap_scene(records,pilot,self.config['placements'][pilot],2201)
            self.assertEqual(a,b)
            self.assertEqual(len({r['persistentId'] for r in a}),len(a))
            self.assertEqual(len({r['name'] for r in a}),len(a))
            self.assertEqual(len(report['duplicate_source_ids']),1)
            self.assertEqual(len(next(iter(report['duplicate_source_ids'].values()))),2)

    def test_parent_links_remain_unique_and_resolved(self):
        names=set()
        for pilot,records in self.source.items():
            a,report=assembly.remap_scene(records,pilot,self.config['placements'][pilot],2201)
            current={r['name'] for r in a}
            self.assertFalse(names&current);names.update(current)
            for r in a:
                if '__parent' in r:self.assertIn(r['__parent'],current)
            self.assertEqual([r['original'] for r in report['references'] if r['resolution']!='unique'],['clouds'])

    def test_real_ai_nodes_translate_once_preserving_widths(self):
        pilot='akagi';placement=self.config['placements'][pilot]
        a,_=assembly.remap_scene(self.source[pilot],pilot,placement,2201)
        count=0
        for before,after in zip(self.source[pilot],a):
            if before['class']=='DecalRoad':
                count+=1
                self.assertEqual(len(before['nodes']),len(after['nodes']))
                for old,new in zip(before['nodes'],after['nodes']):
                    np.testing.assert_allclose(np.asarray(new[:3])-old[:3],placement['translation_m'],atol=1e-10)
                    self.assertEqual(old[3:],new[3:])
        self.assertEqual(count,10)

    def test_all_real_forest_records_keep_type_shape_scale_rotation(self):
        for pilot,(stage,_) in assembly.PILOTS.items():
            with zipfile.ZipFile(SOURCES/(stage+'.zip')) as z:
                defs=json.loads(z.read('levels/'+stage+'/art/forest/managedItemData.json'))
                records=[json.loads(line) for name in sorted(z.namelist()) if name.endswith('.forest4.json')
                         for line in z.read(name).decode('utf-8-sig').splitlines() if line.strip()]
            out,mapped=assembly.remap_forest(records,defs,pilot,self.config['placements'][pilot])
            self.assertEqual(len(out),44024 if pilot=='akina' else 25313)
            for old,new in zip(records,out):
                self.assertEqual(old['scale'],new['scale'])
                self.assertEqual(old['rotationMatrix'],new['rotationMatrix'])
                self.assertEqual(defs[old['type']]['shapeFile'],mapped[new['type']]['shapeFile'])
                np.testing.assert_allclose(new['pos'],assembly.point(old['pos'],self.config['placements'][pilot]),atol=1e-10)

    def test_nonzero_yaw_and_scale_fail_closed(self):
        placement=copy.deepcopy(self.config['placements']['akina']);placement['yaw_degrees']=15
        with self.assertRaisesRegex(ValueError,'Yaw'):
            assembly.remap_scene(self.source['akina'],'akina',placement,2201)
        placement['stage_scale']=2
        with self.assertRaisesRegex(ValueError,'scale'):
            assembly.rigid(placement)

    def test_original_spawn_metadata_references_remap_to_generated_spawns(self):
        for pilot,(stage,_) in assembly.PILOTS.items():
            out,remap=assembly.remap_scene(self.source[pilot],pilot,self.config['placements'][pilot],2201)
            with zipfile.ZipFile(SOURCES/(stage+'.zip')) as z:
                source=json.loads(z.read('levels/'+stage+'/info.json'))
            prepared=assembly.remap_info(source,remap)
            spawns={r['name'] for r in out if r['class']=='SpawnSphere'}
            self.assertIn(prepared['defaultSpawnPointName'],spawns)
            self.assertTrue(all(s['objectname'] in spawns for s in prepared['spawnPoints']))
            self.assertEqual(prepared.get('minimap'),source.get('minimap'))
            self.assertEqual('minimap' in prepared,'minimap' in source)

    def test_two_complete_preparations_reproduce_and_cannot_be_mistaken_for_packages(self):
        with tempfile.TemporaryDirectory() as temp:
            outputs=[Path(temp)/'one',Path(temp)/'two']
            for out in outputs:
                assembly.build(SOURCES,ROOT/'reports/p1',ROOT/'configs/p22_stage_assembly.json',out)
            self.assertEqual((outputs[0]/'build_ledger.json').read_bytes(),(outputs[1]/'build_ledger.json').read_bytes())
            ledger=json.loads((outputs[0]/'build_ledger.json').read_text())
            for item in ledger['files']:
                self.assertEqual(assembly.sha(outputs[0]/item['path']),item['sha256'])
                self.assertEqual(assembly.sha(outputs[1]/item['path']),item['sha256'])
            for variant,total in [('control',1047),('pair',2448)]:
                manifest=json.loads((outputs[0]/variant/'manifest.json').read_text())
                self.assertEqual(manifest['counts']['scene_records'],total)
                self.assertFalse(manifest['runtime_ready'])
                self.assertFalse(manifest['runtime_package_created'])
                self.assertEqual(manifest['omitted_source_scene_records'],0)
            self.assertFalse(list(outputs[0].rglob('*.zip')))
            self.assertFalse(list(outputs[0].rglob('items.level.json')))
            with self.assertRaisesRegex(ValueError,'overwrite'):
                assembly.build(SOURCES,ROOT/'reports/p1',ROOT/'configs/p22_stage_assembly.json',outputs[0])


if __name__=='__main__':unittest.main()
