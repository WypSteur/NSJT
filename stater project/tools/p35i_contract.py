"""Generate bounded integrated diagnostic contract from actual immutable overlay.

Outputs metadata only. Additional isolated control deck is diagnostic-owned and
never a substitute support surface beneath either stage or corridor.
"""
import argparse
import json
from pathlib import Path
import zipfile
import numpy as np
from shapely.geometry import Polygon

from p35i_collect import SCHEMA, MISSION, validate_contract, sha
from p35_world import ACCEPTED, PLANAR, CANDIDATE, lines


def make(overlay, extra_scene=None, extra_materials=None, package=None):
    overlay = Path(overlay); m = json.loads((overlay/'manifest.json').read_text())
    base = ACCEPTED/'not_so_japan_toge.zip'
    if sha(base) != m['base_package_sha256']:
        raise ValueError('Accepted package changed')
    with zipfile.ZipFile(base) as z:
        virtual = {n: z.read(n) for n in z.namelist() if n.endswith(('items.level.json', '.forest4.json', '.materials.json', 'managedItemData.cs'))}
    for name in m.get('removed_scene_members', []):
        virtual.pop(name, None)
    for name, expected in m['files'].items():
        path = overlay/'overlay'/name
        if not path.exists():
            path = overlay/name
        if sha(path) != expected:
            raise ValueError('Overlay changed: '+name)
        if name.endswith(('items.level.json', '.materials.json')):
            virtual[name] = path.read_bytes()
    package_identity = {}
    if package is not None:
        package=Path(package);release=json.loads((package.parent/'manifest.json').read_text())
        if sha(package)!=release['package_sha256']:raise ValueError('Final integrated package changed')
        with zipfile.ZipFile(package) as z:
            virtual={n:z.read(n) for n in z.namelist() if n.endswith(('items.level.json','.forest4.json','.materials.json'))}
            if any(sha_bytes(payload)!=release['files'][n] for n,payload in virtual.items()):
                raise ValueError('Actual packaged contract input changed')
        package_identity={'source_package_sha256':release['package_sha256'],'source_package_manifest_sha256':sha(package.parent/'manifest.json')}
    scene = [r for n, p in virtual.items() if n.endswith('items.level.json') for r in lines(p)]
    scene.extend(extra_scene or [])
    objects = []
    for r in scene:
        if r['class'] in ('TSStatic', 'SpawnSphere', 'SFXEmitter', 'SFXSpace', 'PointLight', 'SpotLight', 'DecalRoad'):
            c = {'id': r['name'], 'class': r['class']}
            for key in ('position', 'rotationMatrix', 'scale', 'shapeName', 'collisionType'):
                if key in r:
                    c[key] = r[key]
            if 'rotationMatrix' in c:
                c['expected_columns'] = np.array(c['rotationMatrix']).reshape(3, 3).T.tolist()
            objects.append(c)
    materials = []
    for n, payload in virtual.items():
        if n.endswith('.materials.json'):
            for name, r in json.loads(payload).items():
                # Only actual Material consumers; TerrainMaterial API differs.
                if r.get('class') == 'Material' and r.get('mapTo'):
                    c = {'id': name, 'mapTo': r['mapTo']}
                    if 'groundType' in r:
                        c['groundType'] = r['groundType']
                    materials.append(c)
    for name, r in (extra_materials or {}).items():
        materials.append({'id': name, 'mapTo': r['mapTo'], **({'groundType': r['groundType']} if 'groundType' in r else {})})
    # ForestItemData definitions are serialized JSON in the accepted package.
    with zipfile.ZipFile(base) as z:
        definitions = list(json.loads(z.read('levels/not_so_japan_toge/art/forest/managedItemData.json')).values())
    forest = [{'id': r.get('name', r.get('internalName')), 'shapeFile': r['shapeFile']} for r in definitions]
    planar = json.loads((PLANAR/'geometry_equivalence.json').read_text())
    placements = json.loads((CANDIDATE/'placements.json').read_text())
    views, probes = [], []
    for stage, g in sorted(planar.items()):
        corners = np.array(g['corners_world_m']); center = corners.mean(axis=0)
        edge = (corners[0]+corners[1])/2; outward = edge-center; outward /= np.linalg.norm(outward)
        views.extend([{'id': stage+'_whole', 'stage': stage, 'position_m': (center+[0, 0, 4000]).tolist(), 'forward': [0, 0, -1],
                       'min_fov_deg':55,'max_fov_deg':100,'stable_readback_frames':3},
            {'id': stage+'_edge', 'stage': stage, 'position_m': (edge+[0, 0, 120]).tolist(), 'forward': [0, 0, -1],
             'min_fov_deg':40,'max_fov_deg':100,'stable_readback_frames':3}])
        for label, p, hit in [('inside', center, True), ('edge_inside', edge-outward*2, True), ('outside', edge+outward*2, False)]:
            probes.append({'id': stage+'_'+label, 'surface': stage, 'kind': label, 'start_m': (p+[0, 0, 5]).tolist(),
                'length_m': 10, 'expected_hit': hit, 'height_m': float(p[2]), 'target': 'p35_'+stage+'_terrain_planar_v1'})
        placement = placements[stage] if stage in placements else placements['stages'][stage]
        yaw = float(placement['yaw_degrees'])*np.pi/180
        t = np.array(placement['translation_xyz_m'])
        undo = np.array([[np.cos(yaw), np.sin(yaw)], [-np.sin(yaw), np.cos(yaw)]])
        unrotated = (corners[:, :2]-t[:2])@undo.T+t[:2]
        actual_polygon, unrotated_polygon = Polygon(corners[:, :2]), Polygon(unrotated)
        for label, area, hit in [('rotated_only', actual_polygon.difference(unrotated_polygon), True),
                ('unrotated_only', unrotated_polygon.difference(actual_polygon), False)]:
            p = area.representative_point(); z = float(center[2])
            probes.append({'id': stage+'_'+label, 'surface': stage, 'kind': label, 'start_m': [p.x, p.y, z+5], 'length_m': 10,
                'expected_hit': hit, 'height_m': z, 'target': 'p35_'+stage+'_terrain_planar_v1'})
    control_name = 'p35i_positive_control'
    probes += [{'id': 'independent_positive_control', 'kind': 'positive_control', 'start_m': [10000, -10000, 105], 'length_m': 10, 'expected_hit': True, 'height_m': 100, 'target': control_name},
        {'id': 'independent_negative_control', 'kind': 'negative_control', 'start_m': [10010, -10000, 105], 'length_m': 10, 'expected_hit': False}]
    candidate = json.loads((CANDIDATE/'candidate.json').read_text())
    frames = candidate['frames']; checkpoints = []
    for i in np.linspace(0, len(frames)-1, 9).astype(int):
        f = frames[int(i)]
        p = f.get('position', f.get('center', f.get('center_m')))
        if p is None:
            p = np.array(f['cross_section']).mean(axis=0).tolist()
        checkpoints.append({'id': 'route_'+str(int(i)), 'position_m': p, 'radius_m': 30})
    start = next(r for r in objects if r['id'] == 'p24_akina_27288423006793eedb93')
    end = next(r for r in objects if r['id'] == 'p25_akagi_7967e8d65a0952e3a4c2')
    checkpoints = [{'id': 'akina_original_parking', 'position_m': start['position'], 'radius_m': 40}]+checkpoints+[{'id': 'akagi_himeyuri_parking', 'position_m': end['position'], 'radius_m': 60}]
    contract = {'schema': SCHEMA, 'mission': MISSION, 'objects': sorted(objects, key=lambda r: r['id']),
        'materials': sorted({r['id']: r for r in materials}.values(), key=lambda r: r['id']), 'forest_types': sorted(forest, key=lambda r: r['id']),
        'static_forest_placements': 69337, 'views': views, 'probes': probes, 'checkpoints': checkpoints,
        'stock_vehicle': 'Cherrier Ardente S 410Q Frisson (DCT)', 'vehicle_model': 'vivace',
        'vehicle_configuration': 'vehicles/vivace/ardente_S_410Q_DCT.pc', 'source_overlay_sha256': sha(overlay/'manifest.json'),
        'independent_control': {'name': control_name, 'center_m': [10000, -10000, 100], 'width_m': 2, 'collisionType': 'Visible Mesh Final',
            'required_clearance': 'A separate static short-ray AABB/finite-polygon clearance report must accompany this exact contract; it does not create native target attribution'},
        'limits': ['Ray hits have unknown consumer/ground attribution', 'Forest placement enumeration static only', 'Human vehicle/contact/visual report required']}
    contract.update(package_identity)
    validate_contract(contract)
    return contract


def sha_bytes(payload):
    import hashlib
    return hashlib.sha256(payload).hexdigest()


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--overlay', required=True); p.add_argument('--package'); p.add_argument('--output', required=True); a = p.parse_args()
    out = Path(a.output)
    if out.exists():
        raise ValueError('Fresh contract path required')
    out.parent.mkdir(parents=True, exist_ok=True); out.write_text(json.dumps(make(a.overlay,package=a.package), sort_keys=True, indent=2, allow_nan=False)+'\n', encoding='utf-8')
