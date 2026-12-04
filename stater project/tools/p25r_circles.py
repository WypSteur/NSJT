"""Targeted, read-only source geometry evidence for reported map-view circles.

Uses frozen P25/P24R manifests; never modifies them, sources or runtime data.
Analytical top-down footprints are not screenshots or proof of draw visibility.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import zipfile

import numpy as np

from p1_geometry import apply_transform, load_scene_records, parse_dae, scene_transform
from p24_dae import verify_dae

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'build/p25_combined/release03'


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def bounds(points):
    points = np.asarray(points, dtype=float)
    if points.ndim != 2 or points.shape[1] != 3 or not len(points) or not np.isfinite(points).all():
        raise ValueError('Expected finite nonempty Nx3 points')
    return {'min_xyz': points.min(axis=0).tolist(), 'max_xyz': points.max(axis=0).tolist()}


def referenced_geometry(parsed):
    """Return actual referenced points, preserving each DAE instance transform."""
    if parsed['errors']:
        raise ValueError(parsed['errors'])
    points = []
    triangles = []
    for instance in parsed['instances']:
        for primitive in parsed['geometries'][instance['geometry_id']]['primitives']:
            points.append(apply_transform(primitive['referenced_positions'], instance['matrix']))
            if len(primitive['triangles']):
                triangles.append(apply_transform(primitive['triangles'], instance['matrix']))
    return np.concatenate(points), np.concatenate(triangles) if triangles else np.empty((0, 3, 3))


def radial_summary(points):
    """Radius about the authored XY origin, not a fitted camera-space circle."""
    p = np.asarray(points)
    radii = np.linalg.norm(p[:, :2], axis=1)
    return {'origin_xy': [0, 0], 'min_radius_m': float(radii.min()),
            'max_radius_m': float(radii.max()), 'z_min_m': float(p[:, 2].min()),
            'z_max_m': float(p[:, 2].max()),
            'unique_radii_rounded_mm': np.unique(np.round(radii, 3)).tolist()}


def run(output):
    output = Path(output)
    if output.exists():
        raise ValueError('Fresh output directory required')
    catalog = read(ROOT / 'reports/p1/pilot_geometry_catalog.json')
    registry = read(BASE / 'registry.json')
    resources = {r['canonical_id']: r for r in registry['resources']}
    result = {'schema': 'nsjt-p25r-circle-evidence-1',
              'status': 'Verified static geometry; rendered circle causation Unknown',
              'reference_package_sha256': '60bcd9ecf0e97fb04d30252eb7cdf37f659c3770752b603bd8240f97c492b912',
              'candidates': [], 'meshes': [], 'stages': {}}
    plot_data = []
    for stage, key, translation, scene_manifest, asset_manifest in [
        ('akina', 'gameproject_akina_day_dry', [0, 0, 0],
         ROOT / 'build/p24r_akina/release03/manifests/scene.json',
         ROOT / 'build/p24r_akina/release03/manifests/assets.json'),
        ('akagi', 'gameproject_akagi', [4760.9279, 0, 0],
         BASE / 'manifests/akagi_scene.json', BASE / 'manifests/akagi_assets.json')]:
        stage_catalog = next(s for s in catalog['stages'] if s['stage_id'] == key)
        scene_rows = {r['source']: r for r in read(scene_manifest)['objects']}
        mesh_rows = {r['source_member'].lower(): r for r in read(asset_manifest)['meshes']}
        source_path = ROOT.parent / 'Initial D The Arcade Map Ports' / (key + '.zip')
        distant_count = 0
        with zipfile.ZipFile(source_path) as archive:
            records = load_scene_records(archive)
            selected = [r for r in records if r.get('class') == 'TSStatic' and any(
                word in r.get('shapeName', '').lower() for word in ('distantview', 'skybox', '/satview/'))]
            selected_meshes = {r['shapeName'].lstrip('/').lower() for r in selected}
            parsed_meshes = {}
            for member in sorted(selected_meshes):
                source_member = next(n for n in archive.namelist() if n.lower() == member)
                source_bytes = archive.read(source_member)
                manifest = mesh_rows[member]
                generated_bytes = (BASE / 'engineering_tree' / manifest['output']).read_bytes()
                preservation = verify_dae(source_bytes, generated_bytes, manifest['slot_map'], manifest.get('uri_map'))
                parsed = parse_dae(source_bytes)
                points, triangles = referenced_geometry(parsed)
                retained = next(a for a in stage_catalog['assets'] if a['member'].lower() == member)
                current_bounds = bounds(points)
                if not all(np.allclose(current_bounds[k], retained['local_instantiated_bounds'][k], rtol=0, atol=1e-8)
                           for k in ('min_xyz', 'max_xyz')):
                    raise ValueError('Retained P1 candidate bounds mismatch')
                parsed_meshes[member] = (points, triangles)
                result['meshes'].append({'stage': stage, 'source_member': source_member,
                    'canonical_shape': '/' + manifest['output'],
                    'source_sha256': hashlib.sha256(source_bytes).hexdigest(),
                    'generated_sha256': hashlib.sha256(generated_bytes).hexdigest(),
                    'identity_only_verifier': preservation['status'],
                    'retained_p1_bounds_match': True,
                    'local_bounds': bounds(points), 'radial_geometry': radial_summary(points),
                    'source_nodes': [n['name'] for n in parsed['nodes']],
                    'source_material_slots': sorted(manifest['slot_map']),
                    'canonical_materials': manifest['slot_map'],
                    'material_semantics': {slot: resources['res_' + name.removeprefix('NSJT_MATERIAL_')]['semantics']
                                           for slot, name in manifest['slot_map'].items()},
                    'uri_map': manifest.get('uri_map', {}),
                    'untriangulated_source_notes': parsed['unsupported']})
            for source in selected:
                member = source['shapeName'].lstrip('/').lower()
                row = scene_rows[source['_member'] + ':' + str(source['_line'])]
                path = BASE / 'engineering_tree' / row['output_file']
                generated = json.loads(path.read_text(encoding='utf-8').splitlines()[row['output_line'] - 1])
                if generated['name'] != row['generated_name']:
                    raise ValueError('Manifest scene-line identity mismatch')
                points, triangles = parsed_meshes[member]
                original_world = apply_transform(points, scene_transform(source))
                generated_world = apply_transform(points, scene_transform(generated))
                expected = original_world + np.asarray(translation)
                if not np.allclose(generated_world, expected, rtol=0, atol=1e-8):
                    raise ValueError('Unexpected stage placement change')
                for field in ('rotationMatrix', 'scale', 'isRenderEnabled', 'hidden', 'collisionType', 'useInstanceRenderData'):
                    if source.get(field) != generated.get(field) or (field in source) != (field in generated):
                        raise ValueError('Source field changed: ' + field)
                family = 'distant_view' if 'distantview' in member else 'sky' if 'skybox' in member else 'satellite_overlay'
                if family == 'distant_view':
                    distant_count += 1
                    plot_data.append((stage, row['generated_name'],
                                      apply_transform(triangles, scene_transform(generated)), generated_world))
                result['candidates'].append({'stage': stage, 'family': family,
                    'source_reference': source['_member'] + ':' + str(source['_line']),
                    'source_shape': source['shapeName'], 'generated_name': row['generated_name'],
                    'generated_shape': generated['shapeName'],
                    'source_position': source.get('position'), 'generated_position': generated.get('position'),
                    'rotationMatrix': source.get('rotationMatrix'), 'scale': source.get('scale'),
                    'isRenderEnabled': source.get('isRenderEnabled'), 'hidden': source.get('hidden'),
                    'collisionType': source.get('collisionType'),
                    'useInstanceRenderData': source.get('useInstanceRenderData'),
                    'source_world_bounds': bounds(original_world), 'generated_world_bounds': bounds(generated_world),
                    'world_radius_about_object_origin': radial_summary(generated_world - np.asarray(generated.get('position', [0, 0, 0]))),
                    'source_vs_generated_translation_verified': True})
            forest_types = json.loads(archive.read('levels/' + key + '/art/forest/managedItemData.json'))
            controller_member = next(n for n in archive.namelist() if n.lower() == 'levels/' + key + '/mainlevel.lua')
            controller_bytes = archive.read(controller_member)
            controller_lines = controller_bytes.decode('utf-8-sig').splitlines()
            anchor = [i for i, line in enumerate(controller_lines) if 'hideGroup("exported", true)' in line]
            if len(anchor) != 1:
                raise ValueError('Source map-view visibility contract is not uniquely identified')
            start = max(0, anchor[0] - 4)
            stop = min(len(controller_lines), anchor[0] + 12)
            result['stages'][stage] = {'distant_view_instances': distant_count,
                'forest_type_source_names': sorted(forest_types),
                'forest_source_shape_families': sorted({v['shapeFile'] for v in forest_types.values()}),
                'source_circle_causation': 'Unknown; source geometric candidates exist before conversion',
                'source_bigmap_controller_contract': {'member': controller_member,
                    'sha256': hashlib.sha256(controller_bytes).hexdigest(),
                    'lines': [{'line': i + 1, 'text': controller_lines[i]} for i in range(start, stop)],
                    'status': 'Observed source code; not evidence the source branch executed in a native map session'},
                'translation': translation}
    output.mkdir(parents=True)
    (output / 'evidence.local.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection
    fig, axes = plt.subplots(1, 2, figsize=(14, 7))
    colors = ['#2166ac', '#b2182b', '#4d9221', '#762a83']
    for ax, stage in zip(axes, ('akina', 'akagi')):
        for color, (_, name, triangles, points) in zip(colors, [p for p in plot_data if p[0] == stage]):
            edges = triangles[:, [0, 1, 2, 0], :2]
            ax.add_collection(LineCollection(edges, colors=color, alpha=.4, linewidths=.35, label=name))
        ax.autoscale(); ax.set_aspect('equal'); ax.grid(alpha=.2)
        ax.set_title(stage.title() + ': FOUR retained distant-view source instances')
        ax.set_xlabel('World X (m)'); ax.set_ylabel('World Y (m)')
        ax.legend(fontsize=6, loc='upper left')
    fig.suptitle('Analytical XY source-geometry projection — not a game screenshot or visibility proof\nNo geometry/LOD/material changes; four instances do not prove the three reported bands')
    fig.tight_layout(); fig.savefig(output / 'distant_view_footprints.png', dpi=150); plt.close(fig)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    result = run(args.output)
    print(json.dumps({'candidates': len(result['candidates']), 'meshes': len(result['meshes']),
                      'output': args.output, 'rendered_circle_causation': 'Unknown'}))
