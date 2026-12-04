import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile
import io

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p22_import as imp
from p22_registry import CanonicalRegistry

ROOT=Path(__file__).resolve().parents[1]
SOURCES=ROOT.parent/'Initial D The Arcade Map Ports'
TEMPLATE=Path('D:/SteamLibrary/steamapps/common/BeamNG.drive/content/levels/template.zip')


class CanonicalImportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not TEMPLATE.exists() or not (SOURCES/'gameproject_akagi.zip').exists():
            raise unittest.SkipTest('Local source assets/installed template unavailable')
        from p22_base_game import inspect
        cls.base=inspect(TEMPLATE)
        cls.files,cls.meta,cls.registry=imp.assemble(SOURCES,TEMPLATE)

    def test_complete_actual_dependency_closure_without_source_mounts(self):
        result=imp.validate_graph(self.files,self.meta,self.base)
        self.assertEqual(result['required_unresolved'],[])
        self.assertEqual(result['original_stage_zip_dependencies'],0)
        self.assertFalse(result['runtime_verified'])
        self.assertEqual(len([p for p in self.files if p.endswith('.dae')]),2)
        self.assertEqual(len([p for p in self.files if p.endswith('.dds')]),4)

    def test_source_properties_and_opacity_omission_survive_inverse_reference_rewrite(self):
        for row in self.meta['materials']:
            restored=copy.deepcopy(row['generated'])
            restored['name']=restored['mapTo']=imp.SLOT
            for t in self.meta['textures']:
                if t['pilot']==row['pilot']:
                    s=t['source'];restored['Stages'][s['layer']][s['field']]=s['reference']
            self.assertEqual(restored,row['source'])
            self.assertEqual('opacityMap' in restored['Stages'][0],row['pilot']=='akina')
        self.assertNotEqual(self.meta['materials'][0]['canonical_id'],self.meta['materials'][1]['canonical_id'])

    def test_exact_payload_dedup_and_distinct_mesh_consumers(self):
        textures=self.meta['textures']
        self.assertEqual(len(textures),7)
        self.assertEqual(len({t['canonical_id'] for t in textures}),4)
        for t in textures:
            self.assertEqual(imp.digest(self.files[t['output']]),t['source']['payload_sha256'])
        self.assertEqual(len({m['canonical_id'] for m in self.meta['meshes']}),2)

    def test_placement_and_original_collision_flags_preserved(self):
        for row in self.meta['instances']:
            a,b=row['source'],row['generated']
            for k in ('rotationMatrix','scale','collisionType','decalType','locked','playAmbient','useInstanceRenderData'):
                self.assertEqual(a.get(k),b.get(k))
            self.assertEqual(b['isRenderEnabled'],row['diagnostic_visibility'])
            self.assertNotIn('skin',b)
        self.assertEqual(len(self.meta['instances']),4)

    def test_persisted_registry_reimport_and_package_reproduce_exactly(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'registry.json';self.registry.save(path)
            again,meta,registry=imp.assemble(SOURCES,TEMPLATE,registry_in=path)
            self.assertEqual(again,self.files)
            self.assertEqual(registry.to_dict(),self.registry.to_dict())
            self.assertEqual(imp.package_bytes(again),imp.package_bytes(self.files))
            with zipfile.ZipFile(io.BytesIO(imp.package_bytes(again))) as z:
                self.assertTrue(all(n.startswith('levels/'+imp.LEVEL+'/') for n in z.namelist()))
                self.assertTrue(all(i.date_time==(2020,1,1,0,0,0) for i in z.infolist()))

    def test_missing_texture_and_mesh_and_material_fail(self):
        for path in [self.meta['textures'][0]['output'],self.meta['meshes'][0]['output'],self.meta['materials'][0]['output']]:
            files=dict(self.files);files.pop(path)
            with self.assertRaisesRegex(ValueError,'Unresolved'):imp.validate_graph(files,self.meta,self.base)

    def test_duplicate_runtime_material_identity_fails(self):
        files=dict(self.files);a,b=self.meta['materials']
        definition=copy.deepcopy(b['generated']);definition['mapTo']=a['generated']['mapTo']
        files[b['output']]=imp.json_bytes({definition['name']:definition})
        with self.assertRaisesRegex(ValueError,'Duplicate'):imp.validate_graph(files,self.meta,self.base)

    def test_unresolved_parent_spawn_and_unsupported_scene_fail(self):
        path='levels/'+imp.LEVEL+'/main/MissionGroup/nsjt_props/items.level.json'
        records=[json.loads(x) for x in self.files[path].decode().splitlines()]
        for change in [{'__parent':'absent'},{'class':'UnknownController'}]:
            changed=copy.deepcopy(records);changed[0].update(change)
            files=dict(self.files);files[path]=b''.join(imp.canonical(r)+b'\n' for r in changed)
            with self.assertRaises(ValueError):imp.validate_graph(files,self.meta,self.base)
        files=dict(self.files);path='levels/'+imp.LEVEL+'/info.json'
        info=json.loads(files[path]);info['defaultSpawnPointName']='missing'
        files[path]=imp.json_bytes(info)
        with self.assertRaisesRegex(ValueError,'spawn'):imp.validate_graph(files,self.meta,self.base)

    def test_unknown_material_dependency_and_duplicate_keys_rejected(self):
        m=copy.deepcopy(self.meta['materials'][0]['source']);m['cubemap']='unresolvedSymbol'
        with self.assertRaisesRegex(ValueError,'symbolic'):imp.material_texture_edges(m)
        m=copy.deepcopy(self.meta['materials'][0]['source']);m['extraTexture']='/missing/file.dds'
        with self.assertRaisesRegex(ValueError,'reference'):imp.material_texture_edges(m)
        with self.assertRaisesRegex(ValueError,'Duplicate'):imp.plain_json('{"a":1,"a":2}')

    def test_unsafe_paths_yaw_scale_and_nonfinite_rejected(self):
        for path in ['../x','/absolute','a\\b','C:/x']:
            with self.assertRaises(ValueError):imp.safe_member(path)
        cfg=imp.config_read(imp.CONFIG)
        for key,value in [('stage_scale',2),('yaw_degrees',1),('seed','seed')]:
            bad=copy.deepcopy(cfg);bad[key]=value
            with self.assertRaises(ValueError):imp.config_read(bad)
        cfg['targets_m']['akina']=[0,float('nan'),0]
        with self.assertRaises(ValueError):imp.config_read(cfg)

    def test_build_cannot_write_to_source_or_profile_directories(self):
        with self.assertRaisesRegex(ValueError,'ignored'):
            imp.build(SOURCES,TEMPLATE,SOURCES/'unsafe-output',ROOT/'nonexistent.json')

    def test_forged_external_symbol_declaration_rejected(self):
        imp.check_base_game(self.base)
        bad=copy.deepcopy(self.base);bad['symbols']['invented']={}
        with self.assertRaisesRegex(ValueError,'declaration'):imp.check_base_game(bad)


if __name__=='__main__':unittest.main()
