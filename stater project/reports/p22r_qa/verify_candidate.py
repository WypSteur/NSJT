"""Independent stdlib P2.2R reviewer. No tools-module imports or runtime writes.

Reads actual source and generated ZIP bytes. Writes only reports/p22r_qa.
"""
import argparse
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import xml.parsers.expat as expat
import zipfile

ROOT = Path(__file__).resolve().parents[2]
QA = Path(__file__).resolve().parent
SHA = lambda b: hashlib.sha256(b).hexdigest()
SLOT = 'MI_Comn_car_A_00'
Q = '{http://www.collada.org/2005/11/COLLADASchema}'
OLD = ROOT / 'build/p22_canonical/prototype02'
PINS = {
    'akina': ('gameproject_akina_day_dry.zip', '77c4c49f70443f873c80d9c72af1a91ca44df4eca89817fd18d6e6d4d27d4b4e'),
    'akagi': ('gameproject_akagi.zip', '8573b3f93ac05dd3aab333a59218518917544c6f3f0ec4fbcf1661bd207ff63f')}


def unique_json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            assert key not in result, ('Duplicate JSON key', key)
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs)


def allowed(old, new):
    return {
        ('material', 'name', old): new,
        ('material', 'id', old + '-material'): new + '-material',
        ('effect', 'id', old + '-effect'): new + '-effect',
        ('instance_effect', 'url', '#' + old + '-effect'): '#' + new + '-effect',
        ('triangles', 'material', old + '-material'): new + '-material',
        ('instance_material', 'symbol', old + '-material'): new + '-material',
        ('instance_material', 'target', '#' + old + '-material'): '#' + new + '-material'}


def compare_tree(a, b, transitions, path='/COLLADA'):
    assert a.tag == b.tag and len(a) == len(b), ('Protected hierarchy', path)
    assert a.text == b.text and a.tail == b.tail, ('Protected text', path)
    assert a.attrib.keys() == b.attrib.keys(), ('Protected attribute keys', path)
    changes = []
    for key, value in a.attrib.items():
        target = transitions.get((a.tag.rsplit('}', 1)[-1], key, value), value)
        assert b.attrib[key] == target, ('Protected attribute', path, key)
        if value != target:
            changes.append({'path': path, 'attribute': key, 'old': value, 'new': target})
    for index, (x, y) in enumerate(zip(a, b)):
        changes += compare_tree(x, y, transitions, path + '/' + x.tag.rsplit('}', 1)[-1] + '[' + str(index) + ']')
    return changes


def attribute_spans(raw, transitions):
    """Parser-located starts, separately scanned quoted values; never regex/substitute.

    Expat is solely a semantic locator. The bounded lexical scanner keeps byte
    offsets and refuses entity spelling in a target, rather than normalizing it.
    """
    parser = expat.ParserCreate(namespace_separator='}')
    spans = []
    ws = b' \t\r\n'

    def start(name, attrs):
        pos = parser.CurrentByteIndex
        assert raw[pos:pos + 1] == b'<'
        pos += 1
        while raw[pos:pos + 1] not in (b'', b'>', b'/') and raw[pos] not in ws:
            pos += 1
        seen = set()
        while True:
            while raw[pos] in ws:
                pos += 1
            if raw[pos:pos + 1] in (b'>', b'/'):
                break
            key_start = pos
            while raw[pos] not in ws and raw[pos:pos + 1] != b'=':
                pos += 1
            key = raw[key_start:pos].decode('ascii')
            assert key not in seen
            seen.add(key)
            while raw[pos] in ws:
                pos += 1
            assert raw[pos:pos + 1] == b'='
            pos += 1
            while raw[pos] in ws:
                pos += 1
            quote = raw[pos]
            assert quote in (34, 39)
            value_start = pos + 1
            value_end = raw.index(bytes([quote]), value_start)
            value = attrs.get(key)
            target = transitions.get((name.rsplit('}', 1)[-1], key, value))
            if target is not None:
                assert raw[value_start:value_end] == value.encode('ascii'), 'Nonliteral target rejected'
                spans.append({'start': value_start, 'end': value_end, 'source': value, 'generated': target, 'quote': chr(quote)})
            pos = value_end + 1

    parser.StartElementHandler = start
    parser.Parse(raw, True)
    assert len(spans) == 7 and len({(s['start'], s['end']) for s in spans}) == 7
    return spans


def exact_derivative(source, generated, new_name):
    transitions = allowed(SLOT, new_name)
    changes = compare_tree(ET.fromstring(source), ET.fromstring(generated), transitions)
    assert len(changes) == 7
    spans = attribute_spans(source, transitions)
    cursor, parts = 0, []
    for span in spans:
        parts.extend([source[cursor:span['start']], span['generated'].encode('ascii')])
        cursor = span['end']
    parts.append(source[cursor:])
    assert b''.join(parts) == generated, 'Bytes outside approved attribute-value spans differ'
    assert source.splitlines()[0:2] == generated.splitlines()[0:2], 'Declaration/default namespace/root spelling changed'
    tree = ET.fromstring(generated)
    ids = [e.attrib['id'] for e in tree.iter() if 'id' in e.attrib]
    assert len(ids) == len(set(ids))
    for element in tree.iter():
        for attr in ('source', 'target', 'url'):
            if attr in element.attrib:
                value = element.attrib[attr]
                assert value.startswith('#') and value[1:] in ids
    return {'source_sha256': SHA(source), 'generated_sha256': SHA(generated), 'source_bytes': len(source), 'generated_bytes': len(generated), 'changed_attribute_values': changes, 'source_byte_spans': spans, 'full_byte_complement_preserved': True, 'all_local_references_resolved': True, 'no_duplicate_IDs': True}


def read_zip(path):
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        assert len(names) == len(set(names)) == len({n.casefold() for n in names})
        assert all(not n.startswith(('/', '\\')) and '..' not in n.split('/') and '\\' not in n for n in names)
        return {n: z.read(n) for n in names}


def verify(output, repeat=None):
    output = output.resolve()
    package = output / 'japan_p22_canonical.zip'
    files = read_zip(package)
    assert all(n.startswith('levels/japan_p22_canonical/') for n in files)
    assert files == {p.relative_to(output).as_posix(): p.read_bytes() for p in (output/'levels').rglob('*') if p.is_file()}
    previous = unique_json((OLD/'manifest.json').read_bytes())
    failed_files = read_zip(OLD/'japan_p22_canonical.zip')
    assert (output/'registry.json').read_bytes() == (OLD/'registry.json').read_bytes(), 'Canonical registry changed'
    current_manifest = unique_json((output/'manifest.json').read_bytes())
    actual_changed = sorted(n for n in failed_files if n in files and failed_files[n] != files[n])
    assert actual_changed == current_manifest['changed_baseline_files']
    assert sorted(set(files) - set(failed_files)) == current_manifest['added_files']
    assert not (set(failed_files) - set(files))
    source_bytes, details = {}, []
    materials = {}
    for member, raw in files.items():
        if member.endswith('.materials.json'):
            for key, definition in unique_json(raw).items():
                assert key == definition['name'] == definition['mapTo'] and key not in materials
                materials[key] = (member, definition)
    assert len(materials) == 4
    assert {n: b for n, b in files.items() if n.endswith('.dds')} == {n: b for n, b in failed_files.items() if n.endswith('.dds')}
    assert len([n for n in files if n.endswith('.dds')]) == 4
    for mesh in previous['meshes']:
        pilot = mesh['pilot']
        archive_name, pin = PINS[pilot]
        archive = ROOT.parent/'Initial D The Arcade Map Ports'/archive_name
        assert SHA(archive.read_bytes()) == pin
        with zipfile.ZipFile(archive) as z:
            source = z.read(mesh['source_member'])
            old_material = next(m for m in previous['materials'] if m['pilot'] == pilot)
            source_material = unique_json(z.read(old_material['source_member']))[SLOT]
            generated_material = materials[mesh['slot_map'][SLOT]][1]
            restored = json.loads(json.dumps(generated_material))
            restored['name'] = restored['mapTo'] = SLOT
            folded = {n.casefold(): n for n in z.namelist()}
            assert len(folded) == len(z.namelist()), 'Source casefold alias'
            for index, layer in enumerate(source_material['Stages']):
                for field, ref in layer.items():
                    if field.endswith('Map') and ref:
                        original = ref.lstrip('/').lower()
                        original = folded.get(original) or folded[original[:-4] + '.dds']
                        target = generated_material['Stages'][index][field].lstrip('/')
                        if target.endswith('.png'): target = target[:-4] + '.dds'
                        assert files[target] == z.read(original), ('Source DDS changed', pilot, field)
                        restored['Stages'][index][field] = ref
            assert restored == source_material, 'Source material properties changed'
        source_bytes[pilot] = source
        runtime_name = mesh['slot_map'][SLOT]
        candidates = [(name, raw) for name, raw in files.items() if name.endswith('.dae') and ET.fromstring(raw).find('.//'+Q+'material').get('name') == runtime_name]
        assert len(candidates) == 1
        shape, generated = candidates[0]
        report = exact_derivative(source, generated, runtime_name)
        material = next(m for m in previous['materials'] if m['pilot'] == pilot)
        assert files[material['output']] == failed_files[material['output']], 'Canonical material bytes changed'
        assert materials[runtime_name][1] == material['generated']
        report.update(pilot=pilot, shape=shape, source_archive_hash_verified=True, canonical_material_payload_unchanged=True)
        details.append(report)
    controls = [(n, b) for n, b in files.items() if n.endswith('.dae') and b == source_bytes['akina']]
    assert len(controls) == 1
    control_path = controls[0][0]
    assert len([n for n in files if n.endswith('.dae')]) == 3
    control_material = materials[SLOT][1]
    expected_control = json.loads(json.dumps(next(m['generated'] for m in previous['materials'] if m['pilot'] == 'akina')))
    expected_control['name'] = expected_control['mapTo'] = SLOT
    assert control_material == expected_control, 'Source-control material semantics changed'
    objects = [unique_json(line) for n, b in files.items() if n.endswith('items.level.json') for line in b.decode().splitlines() if line.strip()]
    names = {o['name']: o for o in objects}
    assert len(names) == len(objects) == len({o['persistentId'] for o in objects})
    assert all(o['__parent'] in names for o in objects if o.get('__parent'))
    props = [o for o in objects if o['class'] == 'TSStatic']
    assert len(props) == 6 and not any(o['class'] in ('TerrainBlock', 'Forest') for o in objects)
    for original in previous['instances']:
        obj = names[original['generated']['name']]
        assert {k: v for k, v in obj.items() if k != 'shapeName'} == {k: v for k, v in original['generated'].items() if k != 'shapeName'}
        assert obj['shapeName'].lstrip('/') in files
    control_objects = [o for o in props if o['shapeName'].lstrip('/') == control_path]
    assert len(control_objects) == 2 and {bool(o['isRenderEnabled']) for o in control_objects} == {False, True}
    assert sorted(o['position'] for o in control_objects) == [[-12, 0, 2], [-12, 8, 2]]
    original_akina = next(o['source'] for o in previous['instances'] if o['pilot'] == 'akina')
    for obj in control_objects:
        assert 'control' in obj['name'].lower()
        assert obj['rotationMatrix'] == original_akina['rotationMatrix']
        assert obj['collisionType'] == obj['decalType'] == 'None'
        assert obj.get('skin', '') == ''
    for name, raw in files.items():
        if not name.endswith(('.dds', '.png')):
            assert 'levels/gameproject_' not in raw.decode().lower(), 'Original stage VFS runtime reference'
    frozen = unique_json((QA/'retained_baseline.local.json').read_bytes())
    for path, record in frozen['files'].items():
        assert SHA(Path(path).read_bytes()) == record['sha256'], ('Retained history changed', path)
    coordinator_retention = unique_json((ROOT/'reports/p22r_preparation/retention_before.local.json').read_bytes())
    for record in coordinator_retention:
        assert SHA(Path(record['path']).read_bytes()) == record['sha256'], ('Coordinator retained history changed', record['path'])
    all_pins = unique_json((ROOT/'docs/p0/archive_integrity_baseline.json').read_bytes())
    for pin in all_pins:
        base = ROOT.parent/'Initial D The Arcade Map Ports'
        assert SHA((base/pin['archive']).read_bytes()) == pin['sha256']
    if repeat:
        assert package.read_bytes() == (repeat.resolve()/'japan_p22_canonical.zip').read_bytes(), 'Rebuild differs'
    result = {'status': 'Verified by independent static test; native import/rendering Unknown', 'package': str(package), 'package_sha256': SHA(package.read_bytes()), 'package_bytes': package.stat().st_size, 'runtime_file_count': len(files), 'TSStatic_count': len(props), 'Material_count_including_floor_and_control': len(materials), 'DDS_count': 4, 'meshes': details, 'source_control': {'path': control_path, 'sha256': SHA(source_bytes['akina']), 'byte_identical': True, 'instance_count': len(control_objects), 'material_preservation_with_relocated_textures': True}, 'retained_history_files_verified': len(frozen['files']), 'coordinator_retained_history_files_verified': len(coordinator_retention), 'source_archive_pins_verified': len(all_pins), 'deterministic_repeat_verified': bool(repeat), 'no_original_stage_runtime_dependency': True, 'no_staging_or_launch': True}
    (QA/'candidate_verification.local.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps({k: v for k, v in result.items() if k not in ('meshes', 'source_control')}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('build', type=Path)
    parser.add_argument('--repeat', type=Path)
    args = parser.parse_args()
    verify(args.build, args.repeat)
