"""Identity conversion contracts; source fixtures are read-only and optional."""
import hashlib
from pathlib import Path
import sys
import unittest
import xml.etree.ElementTree as ET
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from p22_dae import convert_dae, verify_dae, Q


SLOT = 'MI_Comn_car_A_00'
MAP = {SLOT: 'world_akina_car'}
# Synthetic public test geometry, deliberately not a copy of third-party data.
SAMPLE = b'''<?xml version="1.0" encoding="utf-8"?>
<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1">
 <asset><unit name="meter" meter="1"/><up_axis>Z_UP</up_axis></asset>
 <library_effects><effect id="MI_Comn_car_A_00-effect"><profile_COMMON><technique sid="common"><lambert><diffuse><color sid="diffuse">0.8 0.8 0.8 1</color></diffuse></lambert></technique></profile_COMMON></effect></library_effects>
 <library_images/>
 <library_materials><material id="MI_Comn_car_A_00-material" name="MI_Comn_car_A_00"><instance_effect url="#MI_Comn_car_A_00-effect"/></material></library_materials>
 <library_geometries><geometry id="mesh" name="mesh"><mesh>
  <source id="pos"><float_array id="pos-array" count="9">0 0 0 1 0 0 0 1 0</float_array><technique_common><accessor source="#pos-array" count="3" stride="3"><param name="X" type="float"/><param name="Y" type="float"/><param name="Z" type="float"/></accessor></technique_common></source>
  <source id="uv"><float_array id="uv-array" count="6">0 0 1 0 0 1</float_array><technique_common><accessor source="#uv-array" count="3" stride="2"><param name="S" type="float"/><param name="T" type="float"/></accessor></technique_common></source>
  <vertices id="verts"><input semantic="POSITION" source="#pos"/></vertices>
  <triangles count="1" material="MI_Comn_car_A_00-material"><input semantic="VERTEX" source="#verts" offset="0"/><input semantic="TEXCOORD" source="#uv" offset="1" set="0"/><p>0 0 1 1 2 2</p></triangles>
 </mesh></geometry></library_geometries>
 <library_visual_scenes><visual_scene id="Scene" name="Scene"><node id="base00" name="base00" type="NODE"><matrix sid="transform">1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1</matrix><node id="node_a200" name="node_a200" type="NODE"><matrix sid="transform">1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1</matrix><instance_geometry url="#mesh" name="node_a200"><bind_material><technique_common><instance_material symbol="MI_Comn_car_A_00-material" target="#MI_Comn_car_A_00-material"><bind_vertex_input semantic="UVMap" input_semantic="TEXCOORD" input_set="0"/></instance_material></technique_common></bind_material></instance_geometry></node><node id="bb_autobillboard25" name="bb_autobillboard25" type="NODE"><matrix sid="transform">1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1</matrix></node></node></visual_scene></library_visual_scenes>
 <scene><instance_visual_scene url="#Scene"/></scene>
</COLLADA>'''


def xml_bytes(root):
    return ET.tostring(root, encoding='utf-8', xml_declaration=True)


class DaeIdentityTests(unittest.TestCase):
    def assert_only_authorized_spans_differ(self, source, generated, report):
        old_cursor = new_cursor = 0
        for span in report['attribute_value_spans']:
            self.assertEqual(source[old_cursor:span['source_start']],
                             generated[new_cursor:span['generated_start']])
            self.assertEqual(source[span['source_start']:span['source_end']],
                             span['source'].encode('utf-8'))
            self.assertEqual(generated[span['generated_start']:span['generated_end']],
                             span['generated'].encode('utf-8'))
            old_cursor, new_cursor = span['source_end'], span['generated_end']
        self.assertEqual(source[old_cursor:], generated[new_cursor:])

    def test_complete_typed_material_chain_and_determinism(self):
        generated, report = convert_dae(SAMPLE, MAP)
        self.assertEqual(convert_dae(SAMPLE, MAP)[0], generated)
        root = ET.fromstring(generated)
        self.assertEqual(root.find('.//' + Q + 'material').attrib,
                         {'id': 'world_akina_car-material', 'name': 'world_akina_car'})
        self.assertEqual(root.find('.//' + Q + 'instance_effect').get('url'), '#world_akina_car-effect')
        self.assertEqual(root.find('.//' + Q + 'effect').get('id'), 'world_akina_car-effect')
        self.assertEqual(root.find('.//' + Q + 'triangles').get('material'), 'world_akina_car-material')
        self.assertEqual(root.find('.//' + Q + 'instance_material').attrib,
                         {'symbol': 'world_akina_car-material', 'target': '#world_akina_car-material'})
        self.assertEqual(len(report['changes']), 7)
        self.assertEqual(len(report['attribute_value_spans']), 7)
        self.assert_only_authorized_spans_differ(SAMPLE, generated, report)
        self.assertEqual(report['external_dae_dependencies'], [])
        self.assertEqual(report['required_runtime_materials'], ['world_akina_car'])
        self.assertIn('runtime Unknown', report['status'])
        self.assertEqual(verify_dae(SAMPLE, generated, MAP), report)

    def test_declaration_bom_default_namespace_unused_xsi_and_lexical_trivia_survive(self):
        source = b'\xef\xbb\xbf' + SAMPLE.replace(
            b'encoding="utf-8"', b"encoding='UTF-8'").replace(
            b' version="1.4.1"',
            b" xmlns:xsi = 'http://www.w3.org/2001/XMLSchema-instance' version = '1.4.1'").replace(
            b'id="MI_Comn_car_A_00-effect"', b"id  =  'MI_Comn_car_A_00-effect'").replace(
            b'<library_images/>', b'<library_images />').replace(b'\n', b'\r\n')
        generated, report = convert_dae(source, MAP)
        self.assert_only_authorized_spans_differ(source, generated, report)
        self.assertEqual(source[:source.index(b'<asset>')], generated[:generated.index(b'<asset>')])
        self.assertNotIn(b'ns0:', generated)
        self.assertIn(b"id  =  'world_akina_car-effect'", generated)
        self.assertIn(b'<library_images />', generated)

    def test_material_text_outside_typed_attributes_is_not_replaced(self):
        source = SAMPLE.replace(b'<asset>', '<asset><contributor><author>車 — MI_Comn_car_A_00-effect</author></contributor>'.encode('utf-8'))
        generated, report = convert_dae(source, MAP)
        self.assertIn('<author>車 — MI_Comn_car_A_00-effect</author>'.encode('utf-8'), generated)
        self.assert_only_authorized_spans_differ(source, generated, report)

    def test_semantically_equivalent_generated_namespace_or_lexical_changes_are_rejected(self):
        generated, _ = convert_dae(SAMPLE, MAP)
        variants = [
            xml_bytes(ET.fromstring(generated)),  # Original failed ns0 serializer shape.
            generated.replace(b'<asset>', b'<asset >'),
            generated.replace(b'<library_images/>', b'<library_images />'),
            generated.replace(b'version="1.4.1"', b"version='1.4.1'"),
            generated.replace(b'encoding="utf-8"', b'encoding="UTF-8"'),
            generated.replace(b'\n', b'\r\n'),
            generated.replace(b'id="world_akina_car-effect"', b'id="world_akina_car-ef&#102;ect"'),
        ]
        for variant in variants:
            with self.subTest(prefix=variant[:120]), self.assertRaisesRegex(ValueError, 'lexical change'):
                verify_dae(SAMPLE, variant, MAP)

    def test_unhandled_namespace_variants_are_rejected_without_normalization(self):
        variants = [
            xml_bytes(ET.fromstring(SAMPLE)),
            SAMPLE.replace(b'<asset>', b'<asset xmlns="http://www.collada.org/2005/11/COLLADASchema">'),
            SAMPLE.replace(b' version="1.4.1"', b' xmlns:extra="urn:extra" version="1.4.1"'),
            SAMPLE.replace(b' version="1.4.1"', b' xmlns:xsi="urn:other" version="1.4.1"'),
            SAMPLE.replace(b'http://www.collada.org', b'http://www.collada.&#111;rg'),
        ]
        for variant in variants:
            with self.subTest(prefix=variant[:160]), self.assertRaises(ValueError):
                convert_dae(variant, MAP)

    def test_encoded_and_ambiguous_attribute_targets_fail_closed(self):
        variants = [
            # These first two remain semantically valid, but their edited
            # lexical values cannot be accepted as the observed exact IDs.
            SAMPLE.replace(b'id="MI_Comn_car_A_00-effect"', b'id="MI_Comn_car_A_&#48;0-effect"'),
            SAMPLE.replace(b'name="MI_Comn_car_A_00"', b'name="MI_Comn_car_A_0&#48;"'),
            SAMPLE.replace(b'name="MI_Comn_car_A_00"', b'name="MI_Comn_car_A_00" name="MI_Comn_car_A_00"'),
            SAMPLE.replace(b'<library_materials>', b'<library_materials>' +
                           b'<material id="MI_Comn_car_A_00-material" name="MI_Comn_car_A_00">' +
                           b'<instance_effect url="#MI_Comn_car_A_00-effect"/></material>'),
            SAMPLE.replace(b'<asset>', b'<![CDATA[x]]><asset>'),
        ]
        for variant in variants:
            with self.subTest(prefix=variant[:120]), self.assertRaises(ValueError):
                convert_dae(variant, MAP)

    def test_geometry_uv_normal_topology_transform_lod_and_metadata_are_protected(self):
        generated, _ = convert_dae(SAMPLE, MAP)
        mutations = [
            ('.//' + Q + 'float_array', 'text', '0 0 0 2 0 0 0 1 0'),
            ('.//' + Q + 'source[@id="uv"]/' + Q + 'float_array', 'text', '0 0 0.5 0 0 1'),
            ('.//' + Q + 'p', 'text', '0 0 2 2 1 1'),
            ('.//' + Q + 'matrix', 'text', '1 0 0 4 0 1 0 0 0 0 1 0 0 0 0 1'),
            ('.//' + Q + 'node[@id="bb_autobillboard25"]', 'name', 'bb_autobillboard50'),
            ('.//' + Q + 'geometry', 'name', 'renamed'),
            ('.//' + Q + 'color', 'text', '1 0 1 1'),
        ]
        for path, field, value in mutations:
            with self.subTest(path=path, field=field):
                root = ET.fromstring(generated)
                element = root.find(path)
                if field == 'text':
                    element.text = value
                else:
                    element.set(field, value)
                with self.assertRaises(ValueError):
                    verify_dae(SAMPLE, xml_bytes(root), MAP)

    def test_even_numerically_equivalent_payload_changes_are_rejected(self):
        generated, _ = convert_dae(SAMPLE, MAP)
        root = ET.fromstring(generated)
        root.find('.//' + Q + 'float_array').text = '0.0 0 0 1 0 0 0 1 0'
        with self.assertRaisesRegex(ValueError, 'payload changed'):
            verify_dae(SAMPLE, xml_bytes(root), MAP)

    def test_missing_reordered_or_inserted_hierarchy_is_rejected(self):
        generated, _ = convert_dae(SAMPLE, MAP)
        for action in ('remove', 'reorder', 'insert'):
            with self.subTest(action=action):
                root = ET.fromstring(generated)
                node = root.find('.//' + Q + 'node')
                if action == 'remove':
                    node.remove(node[-1])
                elif action == 'reorder':
                    node[:] = list(reversed(list(node)))
                else:
                    ET.SubElement(node, Q + 'node', {'id': 'inserted', 'name': 'inserted', 'type': 'NODE'})
                with self.assertRaises(ValueError):
                    verify_dae(SAMPLE, xml_bytes(root), MAP)

    def test_wrong_binding_and_identity_are_rejected(self):
        generated, _ = convert_dae(SAMPLE, MAP)
        for tag, attribute, value in [
                ('instance_material', 'target', '#mesh'),
                ('instance_effect', 'url', '#world_akina_car-material'),
                ('triangles', 'material', SLOT + '-material'),
                ('material', 'name', SLOT)]:
            with self.subTest(tag=tag, attribute=attribute):
                root = ET.fromstring(generated)
                root.find('.//' + Q + tag).set(attribute, value)
                with self.assertRaises(ValueError):
                    verify_dae(SAMPLE, xml_bytes(root), MAP)

    def test_unsupported_features_and_external_dependencies_fail_closed(self):
        for tag in ('library_controllers', 'library_animations', 'extra', 'image'):
            with self.subTest(tag=tag):
                root = ET.fromstring(SAMPLE)
                ET.SubElement(root, Q + tag)
                with self.assertRaises(ValueError):
                    convert_dae(xml_bytes(root), MAP)
        root = ET.fromstring(SAMPLE)
        ET.SubElement(root.find(Q + 'library_images'), Q + 'image', {'id': 'image'})
        with self.assertRaises(ValueError):
            convert_dae(xml_bytes(root), MAP)
        for reference in ('other.dae#mesh', '/levels/original/mesh', '#absent'):
            root = ET.fromstring(SAMPLE)
            root.find('.//' + Q + 'instance_geometry').set('url', reference)
            with self.assertRaises(ValueError):
                convert_dae(xml_bytes(root), MAP)

    def test_malformed_numeric_references_and_duplicate_ids_fail_closed(self):
        for path, attribute, value in [
                ('.//' + Q + 'float_array', 'count', '8'),
                ('.//' + Q + 'accessor', 'stride', '2'),
                ('.//' + Q + 'source[@id="uv"]', 'id', 'pos'),
                ('.//' + Q + 'input', 'source', '#absent')]:
            with self.subTest(path=path, attribute=attribute):
                root = ET.fromstring(SAMPLE)
                root.find(path).set(attribute, value)
                with self.assertRaises(ValueError):
                    convert_dae(xml_bytes(root), MAP)
        for path, value in [('.//' + Q + 'p', '0 0 3 1 2 2'),
                            ('.//' + Q + 'float_array', 'nan 0 0 1 0 0 0 1 0')]:
            root = ET.fromstring(SAMPLE)
            root.find(path).text = value
            with self.assertRaises(ValueError):
                convert_dae(xml_bytes(root), MAP)

    def test_unsafe_maps_and_xml_constructs_rejected(self):
        for mapping in ({}, {SLOT: SLOT}, {SLOT: 'bad name'}, {'unknown': 'canonical'},
                        {SLOT: 'canonical', 'extra': 'extra_canonical'}, {SLOT: 'mesh'}):
            with self.subTest(mapping=mapping), self.assertRaises(ValueError):
                convert_dae(SAMPLE, mapping)
        for bad in [b'not xml', SAMPLE.replace(b'<asset>', b'<!--comment--><asset>'),
                    SAMPLE.replace(b'<asset>', b'<?other value?><asset>'),
                    SAMPLE.replace(b'<asset>', b'<!DOCTYPE x><asset>'),
                    SAMPLE.decode().encode('utf-16')]:
            with self.subTest(prefix=bad[:35]), self.assertRaises(ValueError):
                convert_dae(bad, MAP)

    def test_both_actual_car_sources_preserve_all_payload_and_original_bytes(self):
        sources = Path(__file__).resolve().parents[2] / 'Initial D The Arcade Map Ports'
        leaf = 'sm_comn_carg_00_47539089_31c6f84c.dae'
        pins = {
            'gameproject_akina_day_dry': 'fdad7aa0945b1f4d1faa442a1b185baa03dbb66178746b565dcff1b2c07216cc',
            'gameproject_akagi': '9f18fd23e13dcff00258ad47c60bf81192802b554c68d78b4d1c2dc494037ce9',
        }
        if not all((sources / (stage + '.zip')).exists() for stage in pins):
            self.skipTest('Private local source archives not supplied')
        for stage, pin in pins.items():
            with self.subTest(stage=stage), zipfile.ZipFile(sources / (stage + '.zip')) as archive:
                member = next(n for n in archive.namelist() if n.endswith(leaf))
                source = archive.read(member)
                self.assertEqual(hashlib.sha256(source).hexdigest(), pin)
                generated, report = convert_dae(source, {SLOT: stage + '_car'})
                self.assertEqual(report['element_count'], sum(1 for _ in ET.fromstring(source).iter()))
                self.assertEqual(len(report['changes']), 7)
                self.assertEqual(len(report['attribute_value_spans']), 7)
                self.assert_only_authorized_spans_differ(source, generated, report)
                self.assertEqual(source[:source.index(b'<asset>')], generated[:generated.index(b'<asset>')])
                self.assertTrue(generated.startswith(b'<?xml version="1.0" encoding="utf-8"?>\n<COLLADA xmlns="'))
                self.assertIn(b'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"', generated)
                self.assertNotIn(b'ns0:', generated)
                self.assertEqual(convert_dae(source, {SLOT: stage + '_car'})[0], generated)
                a, b = ET.fromstring(source), ET.fromstring(generated)
                for tag in ('float_array', 'p', 'matrix', 'bind_vertex_input'):
                    original = [ET.tostring(e) for e in a.iter(Q + tag)]
                    output = [ET.tostring(e) for e in b.iter(Q + tag)]
                    self.assertEqual(original, output)
                self.assertEqual(archive.read(member), source)


if __name__ == '__main__':
    unittest.main()
