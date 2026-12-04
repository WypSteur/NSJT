"""Actual four-road-chain preservation tests; never launch or stage the game."""
import copy
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p23_roads as roads
from p22_dae import convert_dae, verify_dae
from p22_registry import CanonicalRegistry


class CanonicalRoadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not roads.TEMPLATE.exists() or not roads.SOURCES.exists():
            raise unittest.SkipTest('Private source archives/installed template unavailable')
        cls.candidates,cls.registry=roads.assemble()
        cls.files,cls.meta=cls.candidates['pair']
        cls.base=roads.common.plain_json((roads.ROOT/'build/p22r/release01/base_game_dependencies.json').read_bytes())

    def test_all_four_actual_meshes_protect_exact_lexical_complement_and_numeric_geometry(self):
        self.assertEqual([r['triangle_count'] for r in self.meta['meshes']],[40,120,816,683])
        self.assertEqual([len(r['comparison']['attribute_value_spans']) for r in self.meta['meshes']],[7,14,21,7])
        for row in self.meta['meshes']:
            with zipfile.ZipFile(row['source_archive']) as archive:original=archive.read(row['source_member'])
            generated=self.files[row['output']]
            result=verify_dae(original,generated,row['slot_map'])
            self.assertEqual(result,row['comparison']);self.assertNotIn(b'<ns0:',generated)
            a=b=0
            for span in result['attribute_value_spans']:
                self.assertEqual(original[a:span['source_start']],generated[b:span['generated_start']])
                a,b=span['source_end'],span['generated_end']
            self.assertEqual(original[a:],generated[b:])
            np.testing.assert_array_equal(roads.triangles(original),roads.triangles(generated))

    def test_all_material_fields_preserved_including_ground_omissions_and_multilayer_properties(self):
        expected_ground=['ASPHALT_OLD',None,None,'ASPHALT_OLD','CONCRETE','ASPHALT_OLD',None]
        self.assertEqual([r['source'].get('groundType') for r in self.meta['materials']],expected_ground)
        for row in self.meta['materials']:
            a=copy.deepcopy(row['source']);b=copy.deepcopy(row['generated'])
            for field in ('name','mapTo'):a.pop(field);b.pop(field)
            for layer,field,_ in roads.common.material_texture_edges(a):
                a['Stages'][layer][field]=b['Stages'][layer][field]='ALLOWED_TYPED_REWRITE'
            self.assertEqual(a,b)
            self.assertEqual('groundType' in row['source'],'groundType' in row['generated'])
        self.assertEqual(len(self.meta['materials']),7)

    def test_original_road_marking_collision_relationship_and_accepted_placements(self):
        expected={('akina','road'):'Visible Mesh Final',('akina','markings'):'None',
                  ('akagi','road'):'Visible Mesh Final',('akagi','markings'):'Visible Mesh Final'}
        positions={}
        for row in self.meta['instances']:
            before=row['source'];after=row['generated']
            self.assertEqual(after['collisionType'],expected[(row['pilot'],row['role'])]);self.assertIs(after['isRenderEnabled'],False)
            for field,value in before.items():
                if field.startswith('_') or field in ('name','persistentId','__parent','position','shapeName'):continue
                self.assertEqual(after[field],value)
            self.assertEqual(row['placement']['yaw_degrees'],0);self.assertEqual(row['placement']['scale'],[1,1,1])
            positions.setdefault(row['pilot'],[]).append(after['position'])
        for values in positions.values():self.assertEqual(values[0],values[1])
        self.assertTrue(all(row['geometry_numeric_equal'] and row['placement_equal'] for row in self.meta['accepted_comparison']))
        self.assertFalse(self.meta['terrain_or_floor']);self.assertFalse(self.meta['diagnostic_visibility_instances'])

    def test_required_dependency_closure_and_missing_texture_or_mesh_rejected(self):
        graph=roads.validate(self.files,self.meta,self.base)
        self.assertEqual(graph['original_stage_zip_dependencies'],0);self.assertEqual(graph['required_unresolved'],[])
        for path in [self.meta['textures'][0]['output'],self.meta['meshes'][0]['output']]:
            files=dict(self.files);files.pop(path)
            with self.assertRaisesRegex(ValueError,'Unresolved'):roads.validate(files,self.meta,self.base)
        for files,meta in self.candidates.values():
            objects=[roads.common.plain_json(x) for p,data in files.items() if p.endswith('/items.level.json') for x in data.splitlines()]
            self.assertFalse(any(r['class'] in ('GroundPlane','TerrainBlock') for r in objects))
            self.assertEqual(len({r['name'] for r in objects}),len(objects))
            self.assertEqual(len({r['persistentId'] for r in objects}),len(objects))

    def test_DDS_payloads_match_source_and_dedup_requires_bytes_and_suffix_context(self):
        grouped={}
        for row in self.meta['textures']:
            archive=next(r['source_archive'] for r in self.meta['meshes'] if r['pilot']==row['pilot'])
            with zipfile.ZipFile(archive) as z:original=z.read(row['source']['member'])
            self.assertEqual(self.files[row['output']],original)
            grouped.setdefault(row['canonical_id'],[]).append(row)
        self.assertEqual(len(self.meta['textures']),37);self.assertEqual(len(grouped),30)
        for rows in grouped.values():
            self.assertEqual(len({row['sha256'] for row in rows}),1)
            self.assertEqual(len({roads.common.texture_extension(row['source']['field']) for row in rows}),1)

    def test_existing_registry_mappings_are_retained_and_both_variants_share_canonical_meshes(self):
        old=CanonicalRegistry.load(roads.REGISTRY)
        for sid,row in old.sources.items():self.assertEqual(row,self.registry.sources[sid])
        for rid,row in old.resources.items():self.assertEqual(row,self.registry.resources[rid])
        control=self.candidates['control'][1]
        for row in control['meshes']:
            pair=next(x for x in self.meta['meshes'] if x['pilot']==row['pilot'] and x['role']==row['role'])
            self.assertEqual(row,pair)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'registry.json';self.registry.save(p)
            self.assertEqual(CanonicalRegistry.load(p).to_dict(),self.registry.to_dict())

    def test_actual_unsupported_xml_and_ambiguous_identity_fail_closed(self):
        row=self.meta['meshes'][0]
        with zipfile.ZipFile(row['source_archive']) as z:original=z.read(row['source_member'])
        changed=original.replace(b'<library_images',b'<library_controllers/><library_images',1)
        with self.assertRaises(ValueError):convert_dae(changed,row['slot_map'])
        source_name=next(iter(row['slot_map']))
        duplicate=original.replace(('name="'+source_name+'"').encode(),('name="'+source_name+'" name="'+source_name+'"').encode(),1)
        self.assertNotEqual(duplicate,original)
        with self.assertRaises(ValueError):convert_dae(duplicate,row['slot_map'])
        altered=self.files[row['output']].replace(b'34.90603',b'34.90604',1)
        self.assertTrue(altered!=self.files[row['output']])
        with self.assertRaises(ValueError):verify_dae(original,altered,row['slot_map'])

    def test_deterministic_full_build_and_invalid_placement_rejected(self):
        repeated,registry=roads.assemble()
        self.assertEqual(registry.to_dict(),self.registry.to_dict());self.assertEqual(repeated,self.candidates)
        for variant,(files,meta) in self.candidates.items():
            self.assertEqual(roads.common.package_bytes(files),roads.common.package_bytes(repeated[variant][0]))
        cfg=roads.config_read();cfg['scale']=[2,2,2]
        with self.assertRaises(ValueError):roads.config_read(cfg)
        cfg=roads.config_read();cfg['terrain_or_floor']=True
        with self.assertRaises(ValueError):roads.config_read(cfg)


if __name__=='__main__':unittest.main()
