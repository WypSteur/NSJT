"""Read-only evidence correlation; never alters a build, profile or source."""
from pathlib import Path
import hashlib
import json
import struct
import zipfile

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).parent


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run():
    dest = OUT / 'review.local.json'
    if dest.exists():
        raise ValueError('Preserve completed review; copy script to fresh sibling for repeat')
    static_path = ROOT / 'reports/p25r_circles/final01/evidence.local.json'
    static = read(static_path)
    obs_path = ROOT / 'reports/p25r_runtime01/session_observation01/observations.local.json'
    observations = read(obs_path)
    assert len(observations) == 1 and observations[0]['label'] == 'precheck'
    native = observations[0]
    distant = [r for r in static['candidates'] if r['family'] == 'distant_view']
    assert len(distant) == 8
    shell_rows = []
    for r in distant:
        actual = native['candidates'][r['generated_name']]
        assert actual['found'] and actual['hidden'] is False
        assert actual['shapeName'] == r['generated_shape']
        assert actual['collisionType'] == 'None'
        assert actual['isRenderEnabled'] == 'false'
        assert actual['useInstanceRenderData'] == '1'
        shell_rows.append({'generated_name': r['generated_name'], 'source': r['source_reference'],
            'source_shape': r['source_shape'], 'stage': r['stage'],
            'native_precheck': actual, 'analytical_geometry_bounds': r['generated_world_bounds']})

    # Compare the current immutable packaging-only derivative against retained
    # complete source-ledger names. This is not a fresh DAE/source-stage audit.
    build = ROOT / 'build/p25r_combined/release01'
    package = build / 'not_so_japan_toge.zip'
    with zipfile.ZipFile(package) as archive:
        generated = {}
        for member in archive.namelist():
            if not member.endswith('items.level.json'):
                continue
            for line in archive.read(member).decode('utf-8-sig').splitlines():
                if not line.strip():
                    continue
                r = json.loads(line)
                if r['class'] == 'TSStatic':
                    assert r['name'] not in generated
                    generated[r['name']] = r
        expected = {}
        for manifest in [ROOT / 'build/p24r_akina/release03/manifests/scene.json',
                         ROOT / 'build/p25_combined/release03/manifests/akagi_scene.json']:
            for row in read(manifest)['objects']:
                if row['class'] == 'TSStatic':
                    assert row['generated_name'] not in expected
                    expected[row['generated_name']] = row['source']
        assert len(expected) == 2362
        extras = sorted(set(generated) - set(expected))
        missing = sorted(set(expected) - set(generated))
        assert extras == ['p25_omitted_position_witness'] and missing == []
        witness = generated[extras[0]]
        witness_report = read(ROOT / 'build/p25_combined/release03/manifests/native_default_witness.json')
        assert witness['shapeName'] == generated[witness_report['counterpart']]['shapeName']
        assert witness['collisionType'] == 'None' and witness['isRenderEnabled'] is False

    images = []
    for name, topic in [
        ('ee72534d-0f85-4400-a2ac-54959fcf822b', 'Map view: repeated concentric textured walls around both regions'),
        ('7ac1e8ac-294e-41c6-a468-1be187329519', 'Normal 3D: close vegetation wall and local forest/grass'),
        ('b5bf71eb-fa43-4322-be68-ce8cdb34181f', 'Normal 3D: road surface and utility pole near road edge'),
        ('0ce85b82-8e67-43eb-ab30-9d9e06c633b0', 'Normal 3D: very large textured surfaces, visible undersides and open void')]:
        path = Path('C:/Users/WypSteur/AppData/Local/Temp') / ('codex-clipboard-' + name + '.png')
        payload = path.read_bytes()
        assert payload[:8] == b'\x89PNG\r\n\x1a\n'
        width, height = struct.unpack('>II', payload[16:24])
        images.append({'path': str(path), 'sha256': hashlib.sha256(payload).hexdigest(),
                       'width': width, 'height': height, 'visually_observed': topic,
                       'camera_metadata_correspondence': 'Unknown; only precheck was logged'})
    result = {'schema': 'nsjt-p25r-visual-followup-1', 'date': '2026-11-17',
        'status': 'Visual evidence confirms map and 3D backdrop symptoms; exact draw identity Unknown',
        'source_static_evidence': str(static_path), 'static_evidence_sha256': digest(static_path),
        'native_observations': str(obs_path), 'native_observations_sha256': digest(obs_path),
        'observations_count': 1, 'observation_labels': [o['label'] for o in observations],
        'native_camera_is_precheck_only': native['camera'],
        'native_bigMapActive_precheck_only': native['bigMapActive'],
        'native_environment_precheck_only': native['environment'],
        'screenshots': images, 'distant_shell_candidates': shell_rows,
        'source_generated_TSStatic_coverage': {'source_qualified': len(expected), 'actual': len(generated),
            'missing_source_names': missing, 'additional_names': extras,
            'only_addition': witness, 'only_addition_source_witness': witness_report,
            'pole_addition': 'No importer-authored utility pole; only extra instance duplicates source forestA mesh',
            'pictured_pole_exact_source_member': 'Unknown without scene-object/camera correlation'},
        'artistic_scope': 'User approves early-generated-version suppression of distant backdrops while retaining immutable source resources and textures; root implements separately',
        'limitations': ['No screenshots are tied to labelled native camera samples',
            'No per-draw object picker/identity was collected',
            'Not every forest-like surface is necessarily one of the eight distant shells',
            'Native world boxes conservatively enclose transformed local boxes; they need not equal tight transformed-vertex AABBs',
            'One precheck and exit0 do not complete the planned multi-view/final-capture visual acceptance gate',
            'Any subsequent generated suppression requires its own regression checks and native visual acceptance']}
    dest.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'source_TSStatic_names': len(expected), 'additional_instances': extras,
                      'shell_candidates': len(shell_rows), 'images_inspected': len(images),
                      'native_observations': len(observations), 'output': str(dest)}))


if __name__ == '__main__':
    run()
