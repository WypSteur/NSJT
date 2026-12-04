"""Static dependency contracts exercised by the supplied pilot formats."""
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from p1_dependencies import (analyze_archive, material_conflicts, normalize_stage,
                             parse_dae_metadata, parse_json_records, resolve_reference)


DAE = b'''<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema">
<library_effects><effect id="road-effect"/></library_effects>
<library_materials><material id="road-material" name="road">
<instance_effect url="#road-effect"/></material></library_materials>
<library_geometries><geometry id="road-geometry"><mesh>
<triangles material="road-material"/></mesh></geometry></library_geometries>
<library_visual_scenes><visual_scene id="scene"><node name="colmesh-1">
<instance_geometry url="#road-geometry"><bind_material><technique_common>
<instance_material symbol="road-material" target="#road-material"/>
</technique_common></bind_material></instance_geometry></node></visual_scene></library_visual_scenes>
</COLLADA>'''


class DependencyTests(unittest.TestCase):
    def test_path_resolution_keeps_runtime_uncertainty(self):
        names = ['levels/demo/road.dae', 'levels/demo/t.color.dds']
        exact = resolve_reference('/levels/demo/road.dae', 'levels/demo/materials.json', names)
        self.assertEqual(exact, {'resolution': 'exact', 'candidates': ['levels/demo/road.dae']})
        self.assertEqual(resolve_reference('/levels/Demo/road.dae', '', names)['resolution'], 'case-only')
        self.assertEqual(resolve_reference('t.color.png', 'levels/demo/main.materials.json', names)
                         ['resolution'], 'png-to-dds-candidate')
        self.assertEqual(resolve_reference('/art/missing.png', '', names)['resolution'], 'unresolved-in-package')
        self.assertEqual(resolve_reference('C:/users/private/file.png', '', names)['resolution'], 'external-local-path')

    def test_jsonl_and_existing_comment_dialect(self):
        records = parse_json_records(b'{"class":"SimGroup"}\n\n{"class":"TSStatic"}\n', 'items.level.json')
        self.assertEqual([line for line, _ in records], [1, 3])
        data = b'{"generator":"http://example/", //US\n "value": 1 /* comment */}'
        parsed = parse_json_records(data, 'licensePlate-default.json')[0][1]
        self.assertEqual(parsed, {'generator': 'http://example/', 'value': 1})

    def test_dae_binding_and_internal_reference_validation(self):
        mesh = parse_dae_metadata(DAE)
        self.assertEqual(mesh['instance_materials'][0]['material_name'], 'road')
        self.assertTrue(mesh['instance_materials'][0]['target_resolves'])
        self.assertEqual(mesh['missing_internal_url_ids'], [])
        self.assertEqual(mesh['collision_node_names'], ['colmesh-1'])
        broken = parse_dae_metadata(DAE.replace(b'url="#road-geometry"', b'url="#absent"'))
        self.assertEqual(broken['missing_internal_url_ids'], ['absent'])
        # Binding targets are checked separately from instance url attributes.
        broken_binding = parse_dae_metadata(DAE.replace(b'target="#road-material"', b'target="#absent"'))
        self.assertFalse(broken_binding['instance_materials'][0]['target_resolves'])

    def test_stage_root_normalization_does_not_hide_other_differences(self):
        a = {'Stages': [{'baseColorMap': '/levels/gameproject_akina_day_dry/art/t.png'}], 'groundType': 'ASPHALT_OLD'}
        b = {'Stages': [{'baseColorMap': '/levels/gameproject_akagi/art/t.png'}], 'groundType': 'ASPHALT_OLD'}
        self.assertEqual(normalize_stage(a), normalize_stage(b))
        b['groundType'] = 'CONCRETE'
        self.assertNotEqual(normalize_stage(a), normalize_stage(b))

    def test_archive_relationships_determinism_and_no_extraction(self):
        import json
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'pilot.zip'
            with zipfile.ZipFile(path, 'w') as z:
                z.writestr('levels/pilot/road.dae', DAE)
                z.writestr('levels/pilot/main.materials.json', json.dumps({'road': {
                    'name': 'road', 'mapTo': 'road', 'class': 'Material', 'groundType': 'ASPHALT_OLD'}}))
                z.writestr('levels/pilot/main/items.level.json', json.dumps({'class': 'TSStatic',
                    'shapeName': '/levels/pilot/road.dae', 'collisionType': 'Visible Mesh Final',
                    'isRenderEnabled': False}))
            before = path.read_bytes()
            report = analyze_archive(path)
            self.assertEqual(report, analyze_archive(path))
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(sorted(p.name for p in Path(temp).iterdir()), ['pilot.zip'])
            self.assertEqual(report['mesh_material_binding_counts'], {'same-package-slot': 1})
            relation = report['road_collision_relationships'][0]
            self.assertEqual(relation['collisionType'], 'Visible Mesh Final')
            self.assertEqual(relation['physical_contact'], 'Unknown')
            self.assertEqual(relation['asphalt_material_ids'], ['levels/pilot/main.materials.json#road'])

    def test_material_conflicts_separate_paths_definition_and_payload(self):
        import json
        with tempfile.TemporaryDirectory() as temp:
            stages = []
            for stage in ('gameproject_alpha', 'gameproject_beta'):
                path = Path(temp) / (stage + '.zip')
                root = 'levels/' + stage
                with zipfile.ZipFile(path, 'w') as z:
                    z.writestr(root + '/t.color.dds', b'identical texture payload')
                    z.writestr(root + '/main.materials.json', json.dumps({'shared': {
                        'class': 'Material', 'name': 'shared', 'mapTo': 'shared',
                        'Stages': [{'baseColorMap': '/' + root + '/t.color.png'}]}}))
                stages.append(analyze_archive(path))
            conflict = material_conflicts(stages)['name'][0]
            self.assertTrue(conflict['raw_definitions_differ'])
            self.assertFalse(conflict['stage_root_normalized_definitions_differ'])
            self.assertTrue(conflict['candidate_texture_payloads_equal'])
            self.assertTrue(conflict['candidate_texture_payload_comparison_complete'])
            self.assertEqual(conflict['runtime_winner'], 'Unknown')


if __name__ == '__main__':
    unittest.main()
