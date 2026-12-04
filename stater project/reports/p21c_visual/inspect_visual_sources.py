"""Read the frozen skin fixture and source ZIPs; write derived visual metadata only."""
from pathlib import Path
import hashlib
import json
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / 'build/p21b/release02/skin/manifest.json'
PACKAGE = ROOT / 'build/p21b/release02/japan_p21b_material_skin.zip'
EXPECTED_PACKAGE = '7c3f27745c1af7d3f5e568f87dbe242dea1bcee25f7da76ac126d4254dd10ed0'

def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()

manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
assert digest(PACKAGE) == EXPECTED_PACKAGE
records = []
for dep in manifest['dependencies']:
    archive = Path(dep['archive'])
    before = digest(archive)
    assert before == dep['archive_sha256']
    with zipfile.ZipFile(archive) as source:
        raw = source.read(dep['shape_member'])
        assert hashlib.sha256(raw).hexdigest() == dep['shape_sha256']
        tree = ET.fromstring(raw)
        ns = {'c': tree.tag.split('}')[0][1:]}
        geometries = []
        for geometry in tree.findall('.//c:geometry', ns):
            mesh = geometry.find('c:mesh', ns)
            primitives = [{'kind': item.tag.split('}')[-1], **item.attrib}
                          for item in mesh if item.tag.split('}')[-1] in
                          ('triangles', 'polylist', 'polygons')]
            geometries.append({'attributes': geometry.attrib, 'primitives': primitives})
        nodes = [{'attributes': node.attrib,
                  'geometry_instances': [item.attrib for item in node.findall('c:instance_geometry', ns)]}
                 for node in tree.findall('.//c:visual_scene//c:node', ns)]
        original_materials = json.loads(source.read(dep['material_member']))
        original = original_materials['MI_Comn_car_A_00']
        assert original == dep['definition']
        active = manifest['materials'][0 if dep['pilot'] == 'akina' else 1]
        material_path = ROOT / 'build/p21b/release02/skin' / active['path']
        generated = json.loads(material_path.read_text())[active['name']]
        normalized = dict(generated, name=original['name'], mapTo=original['mapTo'])
        assert normalized == original
        record = {
            'pilot': dep['pilot'], 'archive': str(archive), 'archive_sha256': before,
            'shape_member': dep['shape_member'], 'shape_sha256': dep['shape_sha256'],
            'shape_byte_count': len(raw), 'asset_units': tree.find('c:asset/c:unit', ns).attrib,
            'up_axis': tree.findtext('c:asset/c:up_axis', namespaces=ns),
            'nodes': nodes, 'geometries': geometries,
            'extra_element_count': len(tree.findall('.//c:extra', ns)),
            'same_stem_archive_members': sorted(name for name in source.namelist()
                if 'carg_00_47539089_31c6f84c' in name.lower()),
            'material_definition': original,
            'namespaced_definition': generated,
            'source_equivalence_except_name_mapTo': True,
            'compiled_detail_selection': 'Unknown: source nodes are not runtime detail readouts',
            'opacity_visual_effect': 'Unknown: declared field is not proof of shader contribution',
        }
    assert digest(archive) == before
    records.append(record)

checks = json.loads((ROOT / 'configs/p21c_visual_checks.json').read_text())
assert checks['skin_package_sha256'] == EXPECTED_PACKAGE
assert len(checks['instances']) == 4
assert {item['name'] for item in checks['instances']} == {item['name'] for item in manifest['instances']}
for item in checks['instances']:
    original = next(x for x in manifest['instances'] if x['name'] == item['name'])
    assert item['position_m'] == original['generated_position_m']
    assert item['diagnostic_visibility'] == original['diagnostic_visibility']
assert {x['band'] for x in checks['capture_sequence']} == {'close', 'medium', 'distant'}
result = {'schema': 'p21c-visual-source-review-1', 'status': 'Verified by static inspection only',
          'package_sha256': EXPECTED_PACKAGE, 'source_archives_preserved': True,
          'runtime_verdict': 'Unknown; no P2.1C launch authorized', 'sources': records,
          'visual_plan_checks': 'Passed: package/instances/positions/bands match immutable fixture'}
out = Path(__file__).with_name('source_lod_opacity.local.json')
out.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n', encoding='utf-8')
print(json.dumps({'output': str(out), 'source_count': len(records),
                  'source_archives_preserved': True, 'package_sha256': EXPECTED_PACKAGE}))
