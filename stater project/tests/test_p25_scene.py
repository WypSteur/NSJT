import copy
import json
from pathlib import Path
import sys
import unittest
import zipfile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import p25_scene as scene
from p25_assets import SOURCE
from p24_assets import walk
from p1_geometry import load_scene_records


class ActualAkagiSceneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not SOURCE.exists():raise unittest.SkipTest('Private sources unavailable')
        cls.accepted={p.relative_to(ROOT/'build/p24r_akina/release03/runtime_tree').as_posix():p.read_bytes()
            for p in (ROOT/'build/p24r_akina/release03/runtime_tree').rglob('items.level.json')}
        with zipfile.ZipFile(SOURCE) as z:cls.original=load_scene_records(z)
        paths={v:'/levels/not_so_japan_toge/test/'+str(i)+'.dds'
               for i,(_,v) in enumerate(walk(cls.original)) if scene.prior._vfs(v)}
        symbols={v:'test_'+v for r in cls.original for k,v in r.items()
                 if k in scene.prior.SYMBOL_FIELDS and isinstance(v,str)}
        cls.args=(paths,symbols,cls.accepted)
        cls.kwargs={'source_archive':SOURCE,'accepted_source_names':json.loads((ROOT/'build/p24r_akina/release03/manifests/scene.json').read_text())['source_name_to_generated']}
        cls.files,cls.report=scene.compile_scene(*cls.args,**cls.kwargs)

    def test_complete_source_coverage_and_unique_combined_ids(self):
        self.assertEqual(self.report['source_count'],1401)
        self.assertEqual(self.report['source_TSStatic'],1354)
        self.assertEqual(len(self.report['objects']),1401)
        rows=scene.records_from_files(self.accepted)+scene.records_from_files(self.files)
        self.assertEqual(len({r['name'] for r in rows}),len(rows))
        ids=[r['persistentId'] for r in rows if 'persistentId' in r]
        self.assertEqual(len(ids),len(set(ids)))

    def test_positions_nodes_and_nonreference_attributes(self):
        for old,row in zip(self.original,self.report['objects']):
            new=row['generated']
            if new is None:continue
            if old['class'] in scene.SPATIAL and 'position' in old:
                self.assertEqual(new['position'],scene.translated(old['position'],scene.TRANSLATION))
            if old['class']=='DecalRoad':
                for a,b in zip(old['nodes'],new['nodes']):
                    self.assertEqual(b,scene.translated(a[:3],scene.TRANSLATION)+a[3:])
            for key in ['collisionType','rotationMatrix','scale','isRenderEnabled','hidden','meshCulling','instanceColor']:
                self.assertEqual(key in old,key in new,(row['source'],key))
                if key in old:self.assertEqual(old[key],new[key])

    def test_native_defaults_remain_explicitly_unverified(self):
        self.assertEqual(self.report['omitted_position_contract']['count'],571)
        self.assertIn('NOT verified',self.report['omitted_position_contract']['status'])
        witness,ledger=scene.default_position_witness(self.report)
        self.assertNotIn('position',witness)
        self.assertFalse(witness['isRenderEnabled'])
        self.assertEqual(witness['collisionType'],'None')
        self.assertIn(ledger['counterpart'],{r['name'] for r in scene.records_from_files(self.files)})

    def test_world_owners_are_not_duplicated_or_silently_dropped(self):
        active=scene.records_from_files(self.files)
        self.assertFalse(any(r['class'] in scene.GLOBAL_CLASSES for r in active))
        excluded=[r for r in self.report['objects'] if not r['active_record']]
        self.assertEqual(len(excluded),len(self.report['world_ownership']))
        self.assertTrue(all(r['original'] for r in self.report['world_ownership']))

    def test_deterministic_and_fail_closed_placement(self):
        files,report=scene.compile_scene(*self.args,**self.kwargs)
        self.assertEqual(files,self.files); self.assertEqual(report,self.report)
        for kwargs in [{'yaw_degrees':1},{'scale':2},{'translation':[1,0,0]}]:
            with self.assertRaises(ValueError):scene.compile_scene(*self.args,**self.kwargs,**kwargs)


if __name__=='__main__':unittest.main()
