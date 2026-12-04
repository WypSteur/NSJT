"""Actual source-preserving comparison fixture contracts; no game invocation."""
import copy
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p22r_import as imp

ROOT=Path(__file__).resolve().parents[1]
SOURCES=ROOT.parent/'Initial D The Arcade Map Ports'
TEMPLATE=Path('D:/SteamLibrary/steamapps/common/BeamNG.drive/content/levels/template.zip')
BUILD=ROOT/'build/p22r/release01'


class ColladaComparisonFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not TEMPLATE.exists() or not (SOURCES/'gameproject_akagi.zip').exists():
            raise unittest.SkipTest('Private pilot sources/installed template unavailable')
        cls.files,cls.meta,cls.registry=imp.assemble(SOURCES,TEMPLATE)
        cls.base=imp.old.plain_json((imp.BASELINE/'base_game_dependencies.json').read_text())

    def test_exact_seven_attribute_spans_and_byte_complement_for_both_actual_sources(self):
        for r in self.meta['mesh_comparisons']:
            c=self.meta['source_consumers'][r['pilot']]
            with zipfile.ZipFile(c['archive']) as z:original=z.read(c['shape_member'])
            generated=self.files[r['output']]
            edits=r['comparison']['attribute_value_spans'];self.assertEqual(len(edits),7)
            a=b=0
            for e in edits:
                self.assertEqual(original[a:e['source_start']],generated[b:e['generated_start']])
                self.assertEqual(original[e['source_start']:e['source_end']],e['source'].encode())
                self.assertEqual(generated[e['generated_start']:e['generated_end']],e['generated'].encode())
                a,b=e['source_end'],e['generated_end']
            self.assertEqual(original[a:],generated[b:])
            self.assertEqual(original.split(b'\n',2)[:2],generated.split(b'\n',2)[:2])
            self.assertNotIn(b'<ns0:',generated)

    def test_original_control_is_exact_source_payload_and_source_equivalent_material(self):
        c=self.meta['source_consumers']['akina']
        with zipfile.ZipFile(c['archive']) as z:self.assertEqual(z.read(c['shape_member']),self.files[imp.CONTROL_DAE])
        control=self.meta['source_control']
        mat=imp.old.plain_json(self.files[imp.CONTROL_MATERIAL])[imp.old.SLOT]
        expected=copy.deepcopy(next(r['generated'] for r in self.meta['derivative_materials'] if r['pilot']=='akina'))
        expected['name']=expected['mapTo']=imp.old.SLOT
        self.assertEqual(mat,expected)
        for r in control['instances']:
            for field in ['rotationMatrix','scale','collisionType','decalType','playAmbient','useInstanceRenderData']:
                self.assertEqual(r['source'].get(field),r['generated'].get(field))
            self.assertEqual(r['diagnostic_visibility'],r['generated']['isRenderEnabled'])

    def test_existing_registry_materials_textures_and_scene_instances_unchanged(self):
        self.assertEqual(self.registry,(imp.BASELINE/'registry.json').read_bytes())
        with zipfile.ZipFile(imp.BASELINE/'japan_p22_canonical.zip') as z:
            for r in self.meta['derivative_materials']:
                self.assertEqual(self.files[r['output']],z.read(r['output']))
            textures={r['output'] for r in self.meta['textures']}
            self.assertEqual(len(textures),4)
            for name in textures:self.assertEqual(self.files[name],z.read(name))
            path=imp.BASE+'main/MissionGroup/nsjt_props/items.level.json'
            before=[imp.old.plain_json(x) for x in z.read(path).decode().splitlines()]
            after=[imp.old.plain_json(x) for x in self.files[path].decode().splitlines()]
            self.assertEqual(before,after[:4])
        self.assertEqual(imp.sha(imp.BASELINE/'japan_p22_canonical.zip'),imp.FAILED_PIN)

    def test_reference_closure_and_control_removal_rejected(self):
        graph=imp.validate(self.files,self.meta,self.base)
        self.assertEqual(graph['TSStatic_count'],6)
        self.assertEqual(graph['materials'],4)
        self.assertEqual(graph['original_stage_zip_dependencies'],0)
        for name in [next(iter({r['output'] for r in self.meta['textures']})),self.meta['mesh_comparisons'][0]['output']]:
            changed=dict(self.files);changed.pop(name)
            with self.assertRaisesRegex(ValueError,'Unresolved'):imp.validate(changed,self.meta,self.base)
        changed=dict(self.files);changed[imp.CONTROL_DAE]+=b'\n'
        with self.assertRaisesRegex(ValueError,'byte-identical'):imp.validate(changed,self.meta,self.base)

    def test_akagi_omission_and_original_slot_control_do_not_merge(self):
        rows={r['pilot']:r['generated'] for r in self.meta['derivative_materials']}
        self.assertIn('opacityMap',rows['akina']['Stages'][0]);self.assertNotIn('opacityMap',rows['akagi']['Stages'][0])
        names=[rows[p]['name'] for p in ['akina','akagi']]+[self.meta['source_control']['material']['name']]
        self.assertEqual(len(set(names)),3)
        broken=dict(self.files);r=next(x for x in self.meta['derivative_materials'] if x['pilot']=='akagi')
        bad=copy.deepcopy(r['generated']);bad['mapTo']=imp.old.SLOT
        broken[r['output']]=imp.old.json_bytes({bad['name']:bad})
        with self.assertRaises(ValueError):imp.validate(broken,self.meta,self.base)

    def test_two_assemblies_and_sealed_packages_repeat(self):
        again,meta,registry=imp.assemble(SOURCES,TEMPLATE)
        self.assertEqual(again,self.files);self.assertEqual(meta,self.meta);self.assertEqual(registry,self.registry)
        self.assertEqual(imp.old.package_bytes(again),imp.old.package_bytes(self.files))
        if BUILD.exists():
            self.assertEqual((BUILD/'japan_p22_canonical.zip').read_bytes(),imp.old.package_bytes(self.files))
            self.assertEqual((BUILD/'japan_p22_canonical.zip').read_bytes(),(ROOT/'build/p22r/release02/japan_p22_canonical.zip').read_bytes())

    def test_resealed_protected_geometry_corruption_still_rejected(self):
        if not BUILD.exists():self.skipTest('Concrete private candidate not built')
        with tempfile.TemporaryDirectory() as t:
            out=Path(t)/'corrupted';shutil.copytree(BUILD,out)
            name=self.meta['mesh_comparisons'][0]['output'];data=(out/name).read_bytes()
            # Alter a protected lexical byte, then reseal transport hashes. A
            # ledger-only verifier would accept this; source comparison must not.
            (out/name).write_bytes(data+b'\n')
            files={p.relative_to(out).as_posix():p.read_bytes() for p in (out/'levels').rglob('*') if p.is_file()}
            (out/'japan_p22_canonical.zip').write_bytes(imp.old.package_bytes(files))
            ledger={p.relative_to(out).as_posix():imp.sha(p) for p in out.rglob('*') if p.is_file() and p.name!='files.sha256.json'}
            (out/'files.sha256.json').write_bytes(imp.old.json_bytes(ledger))
            with self.assertRaisesRegex(ValueError,'Source-to-generated'):imp.verify(out)

    def test_refuses_old_output_or_unrelated_config_experiments(self):
        with self.assertRaisesRegex(ValueError,'ignored'):
            imp.build(SOURCES,TEMPLATE,imp.BASELINE,ROOT/'absent.json')
        for field,value in [('add_selector_preview',True),('source_control_pilot','akagi'),('source_control_material_identity','another')]:
            c=imp.read_config();c[field]=value
            with self.assertRaises(ValueError):imp.read_config(c)


if __name__=='__main__':unittest.main()
