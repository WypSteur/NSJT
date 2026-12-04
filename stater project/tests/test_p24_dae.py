"""P2.4 byte-preserving primitive contracts; private fixtures stay in source ZIP."""
import hashlib
from pathlib import Path
import sys
import unittest
import zipfile
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from p24_dae import convert_dae, verify_dae, source_material_names, inspect_dae, Q, MAX_BYTES
from test_p22_dae import SAMPLE, SLOT, MAP


class CompleteAkinaDaeTests(unittest.TestCase):
    def assert_complement(self, source, output, report):
        a = b = 0
        for span in report['authorized_value_spans']:
            self.assertEqual(source[a:span['source_start']], output[b:span['generated_start']])
            self.assertEqual(source[span['source_start']:span['source_end']], span['source'].encode())
            self.assertEqual(output[span['generated_start']:span['generated_end']], span['generated'].encode())
            a, b = span['source_end'], span['generated_end']
        self.assertEqual(source[a:], output[b:])

    def test_lines_and_shared_offset_uv_and_polylist_retained_without_triangulation(self):
        source = SAMPLE.replace(b'<triangles count="1"', b'<polylist count="1"').replace(b'</triangles>', b'</polylist>')
        source = source.replace(b'<p>0 0 1 1 2 2</p>', b'<vcount>4</vcount><p>0 0 1 1 2 2 0 0</p>')
        source = source.replace(b'<vcount>', b'<input semantic="TEXCOORD" source="#uv" offset="1" set="1"/><vcount>')
        source = source.replace(b'</mesh>', b'<lines count="1"><input semantic="VERTEX" source="#verts" offset="0"/><p>0 1</p></lines></mesh>')
        output, report = convert_dae(source, MAP)
        self.assert_complement(source, output, report)
        self.assertEqual(inspect_dae(source)['primitive_counts'], {'triangles': 0, 'lines': 1, 'polylist': 1})
        self.assertIn(b'<vcount>4</vcount><p>0 0 1 1 2 2 0 0</p>', output)
        self.assertNotIn(b'<triangles', output)
        self.assertEqual(verify_dae(source, output, MAP), report)
        with self.assertRaises(ValueError):
            verify_dae(source, output.replace(b'<vcount>4', b'<vcount>3'), MAP)

    def test_primitive_count_index_reference_and_ambiguity_rejected(self):
        lines = b'<lines count="1"><input semantic="VERTEX" source="#verts" offset="0"/><p>0 1</p></lines>'
        for bad in [lines.replace(b'count="1"', b'count="2"'),
                    lines.replace(b'<p>0 1', b'<p>0 3'),
                    lines.replace(b'#verts', b'#absent'),
                    lines.replace(b'offset="0"', b'offset="1"'),
                    lines.replace(b'<p>', b'<input semantic="VERTEX" source="#verts" offset="0"/><p>')]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                convert_dae(SAMPLE.replace(b'</mesh>', bad + b'</mesh>'), MAP)
        poly = SAMPLE.replace(b'<triangles count="1"', b'<polylist count="1"').replace(b'</triangles>', b'</polylist>')
        for vcount in [b'', b'<vcount>2</vcount>', b'<vcount>4</vcount>', b'<vcount>3 3</vcount>']:
            with self.subTest(vcount=vcount), self.assertRaises(ValueError):
                convert_dae(poly.replace(b'<p>', vcount + b'<p>'), MAP)
        with self.assertRaisesRegex(ValueError, 'Unsupported'):
            convert_dae(SAMPLE.replace(b'triangles', b'polygons'), MAP)
        normal_uv = SAMPLE.replace(b'<p>0 0 1 1 2 2</p>', b'<input semantic="NORMAL" source="#uv" offset="2"/><p>0 0 0 1 1 1 2 2 2</p>')
        with self.assertRaisesRegex(ValueError, 'accessor components'):
            convert_dae(normal_uv, MAP)

    def test_multiple_slots_unused_binding_and_collision_lod_names_preserved(self):
        source = SAMPLE.replace(b'<library_effects>', b'<library_effects><effect id="second-effect"><profile_COMMON><technique sid="common"><lambert><diffuse><color>1 1 1 1</color></diffuse></lambert></technique></profile_COMMON></effect>')
        source = source.replace(b'<library_materials>', b'<library_materials><material id="second-material" name="second"><instance_effect url="#second-effect"/></material>')
        source = source.replace(b'<technique_common><instance_material', b'<technique_common><instance_material symbol="second-material" target="#second-material"/><instance_material')
        source = source.replace(b'node_a200', b'colmesh-1')
        mapping = dict(MAP, second='world_second')
        self.assertEqual(source_material_names(source), tuple(sorted([SLOT, 'second'])))
        output, report = convert_dae(source, mapping)
        self.assert_complement(source, output, report)
        self.assertIn(b'name="colmesh-1"', output)
        self.assertIn(b'name="bb_autobillboard25"', output)
        duplicate = source.replace(b'<technique_common><instance_material symbol="second-material" target="#second-material"/>', b'<technique_common><instance_material symbol="second-material" target="#second-material"/><instance_material symbol="second-material" target="#second-material"/>')
        with self.assertRaises(ValueError):
            convert_dae(duplicate, mapping)

    def test_embedded_image_chain_dependency_is_explicit_and_protected(self):
        source = SAMPLE.replace(b'<profile_COMMON>', b'<profile_COMMON><newparam sid="surface"><surface type="2D"><init_from>image</init_from></surface></newparam><newparam sid="sampler"><sampler2D><source>surface</source></sampler2D></newparam>')
        source = source.replace(b'<color sid="diffuse">0.8 0.8 0.8 1</color>', b'<texture texture="sampler" texcoord="UVMap"/>')
        source = source.replace(b'<library_images/>', b'<library_images><image id="image" name="image"><init_from>/authoring/missing.png</init_from></image></library_images>')
        output, report = convert_dae(source, MAP)
        self.assertEqual(report['external_dae_dependencies'], ['/authoring/missing.png'])
        self.assert_complement(source, output, report)
        uri_map = {'/authoring/missing.png': '/levels/world/assets/image.dds'}
        remapped, uri_report = convert_dae(source, MAP, uri_map)
        self.assert_complement(source, remapped, uri_report)
        self.assertEqual(len(uri_report['image_uri_text_spans']), 1)
        self.assertEqual(uri_report['source_external_dae_dependencies'], ['/authoring/missing.png'])
        self.assertEqual(uri_report['external_dae_dependencies'], ['/levels/world/assets/image.dds'])
        self.assertIn(b'<surface type="2D"><init_from>image</init_from>', remapped)
        self.assertEqual(verify_dae(source, remapped, MAP, uri_map), uri_report)
        with self.assertRaises(ValueError):
            verify_dae(source, remapped, MAP)
        for bad_map in [{'absent.png': '/levels/world/image.dds'},
                        {'/authoring/missing.png': '/levels/world/../image.dds'},
                        {'/authoring/missing.png': '/levels/world/image&.dds'}]:
            with self.subTest(bad_map=bad_map), self.assertRaises(ValueError):
                convert_dae(source, MAP, bad_map)
        encoded = source.replace(b'/authoring/missing.png', b'/authoring/missing.pn&#103;')
        with self.assertRaisesRegex(ValueError, 'Encoded'):
            convert_dae(encoded, MAP, uri_map)
        for bad in [source.replace(b'<source>surface', b'<source>absent'), source.replace(b'<init_from>image', b'<init_from>absent'), source.replace(b'texture="sampler"', b'texture="absent"')]:
            with self.subTest(bad=bad[:30]), self.assertRaises(ValueError):
                convert_dae(bad, MAP)
        with self.assertRaises(ValueError):
            verify_dae(source, output.replace(b'/authoring/missing.png', b'/rewritten/image.png'), MAP)

    def test_all_other_bytes_and_boundedness_are_protected(self):
        output, _ = convert_dae(SAMPLE, MAP)
        for before, after in [(b'<library_images/>', b'<library_images />'), (b'0 0 0 1 0 0 0 1 0', b'0.0 0 0 1 0 0 0 1 0'), (b'bb_autobillboard25', b'bb_autobillboard50')]:
            with self.subTest(before=before), self.assertRaises(ValueError):
                verify_dae(SAMPLE, output.replace(before, after), MAP)
        with self.assertRaises(ValueError):
            source_material_names(b' ' * (MAX_BYTES + 1))
        for bad in [SAMPLE.replace(b'id="MI_Comn_car_A_00-effect"', b'id="MI_Comn_car_A_&#48;0-effect"'),
                    SAMPLE.replace(b'<asset>', b'<asset xmlns="http://www.collada.org/2005/11/COLLADASchema">'),
                    SAMPLE.replace(b'<asset>', b'<!-- comment --><asset>')]:
            with self.subTest(bad=bad[:80]), self.assertRaises(ValueError):
                source_material_names(bad)

    def test_actual_private_akina_dialects_and_largest_member(self):
        archive_path = Path(__file__).resolve().parents[2] / 'Initial D The Arcade Map Ports/gameproject_akina_day_dry.zip'
        if not archive_path.exists():
            self.skipTest('Private local source archive not supplied')
        needles = ['collsision.dae', 'satview.dae', 'godray.dae', 'thunderbolt.dae', 'sm_akina_day_dry_tree_000_78581979_47bfcb37.dae', 'sm_akina_dry_asset_05_4c6e664c_0047dbbc.dae']
        with zipfile.ZipFile(archive_path) as archive:
            dae = [i for i in archive.infolist() if i.filename.endswith('.dae')]
            largest = max(dae, key=lambda i: i.file_size)
            self.assertEqual(largest.file_size, 8547181)
            selected = [next(i for i in dae if i.filename.endswith('/' + leaf)) for leaf in needles] + [largest]
            for entry in selected:
                with self.subTest(member=entry.filename):
                    source = archive.read(entry)
                    slots = source_material_names(source)
                    output, report = convert_dae(source, {s: 'p24_test_' + str(i) for i, s in enumerate(slots)})
                    self.assert_complement(source, output, report)
                    self.assertEqual(hashlib.sha256(archive.read(entry)).hexdigest(), report['source_sha256'])
                    self.assertLess(len(source), MAX_BYTES)
                    if entry.filename.endswith('/satview.dae'):
                        root = ET.fromstring(output)
                        self.assertEqual(len(root.find('.//' + Q + 'vcount').text.split()), 4096)
                        self.assertEqual(set(root.find('.//' + Q + 'vcount').text.split()), {'4'})
                        self.assertEqual(report['external_dae_dependencies'], ['/mnt/Data_SSD/gry/etko/akagi_sat.png'])
                    if entry.filename.endswith('/collsision.dae'):
                        self.assertIn(b'colmesh-1', source)
                        self.assertIn(b'colmesh-1', output)
                    if entry.filename.endswith(('/godray.dae', '/thunderbolt.dae')):
                        original_uri = report['external_dae_dependencies'][0]
                        target_uri = '/levels/p24_private/assets/' + original_uri.removesuffix('.png') + '.dds'
                        image_map = {original_uri: target_uri}
                        remapped, uri_report = convert_dae(source, {s: 'p24_test_' + str(i) for i, s in enumerate(slots)}, image_map)
                        self.assert_complement(source, remapped, uri_report)
                        self.assertEqual(len(uri_report['image_uri_text_spans']), 1)
                        self.assertEqual(uri_report['external_dae_dependencies'], [target_uri])


if __name__ == '__main__':
    unittest.main()
