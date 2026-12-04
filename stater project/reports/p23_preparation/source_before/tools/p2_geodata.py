"""Bounded read-only GSI/OSM study, NOT a road designer or BeamNG exporter.

fetch is explicit; run/verify use cached hashed files and never access the network.
Only the official XYZ inverse and fixed cos(latitude) local scale are implemented;
this diagnostic frame has no certified projected CRS or datum transformation.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import io
import json
import math
from pathlib import Path
import platform
import urllib.parse
import urllib.request

import numpy as np
import networkx as nx
import matplotlib
import PIL
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
NEIGHBORS = ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1))
RADIUS = 6378137.0  # EPSG:3857 sphere; local cos correction is approximate.


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")


def tile_lonlat(x, y, zoom):
    n = 2 ** zoom
    return x / n * 360 - 180, math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))


def study_bounds(config):
    west, north = tile_lonlat(min(config['tile_x']), min(config['tile_y']), config['zoom'])
    east, south = tile_lonlat(max(config['tile_x']) + 1, max(config['tile_y']) + 1, config['zoom'])
    return [west, south, east, north]


def decode_dem(png_bytes):
    image = np.asarray(Image.open(io.BytesIO(png_bytes)).convert('RGB'), dtype=np.int64)
    if image.shape != (256, 256, 3):
        raise ValueError('GSI DEM must be 256x256 RGB')
    encoded = image[:, :, 0] * 65536 + image[:, :, 1] * 256 + image[:, :, 2]
    z = np.where(encoded > 8388608, encoded - 16777216, encoded).astype(float) * .01
    z[encoded == 8388608] = np.nan
    return z


def coarsen(z, stride):
    """Mean complete blocks only. Any noData pixel makes whole block forbidden."""
    if stride < 1 or z.shape[0] % stride or z.shape[1] % stride:
        raise ValueError('stride must divide raster dimensions')
    return z.reshape(z.shape[0] // stride, stride, z.shape[1] // stride, stride).mean(axis=(1, 3))


def get_bytes(url, limit, data=None):
    request = urllib.request.Request(url, data=data, headers={'User-Agent': 'BeamNGJapanLocalP2Study/1.0 (bounded educational diagnostic)'})
    with urllib.request.urlopen(request, timeout=45) as response:
        value = response.read(limit + 1)
        if len(value) > limit:
            raise ValueError('bounded download limit exceeded')
        return value, {'url': url, 'status': response.status, 'headers': dict(response.headers)}


def fetch(config, cache):
    cache.mkdir(parents=True, exist_ok=True)
    if len(config['tile_x']) * len(config['tile_y']) > 4:
        raise ValueError('study capped at four tiles')
    manifest = {'study_id': config['study_id'], 'fetched_at_utc': datetime.now(timezone.utc).isoformat(),
                'bounds_wgs84_like_lonlat': study_bounds(config), 'sources': [], 'osm_status': 'unknown',
                'gsi_license': 'PDL1.0 subject to GSI terms and Survey Act applicability',
                'gsi_terms_url': 'https://www.gsi.go.jp/kikakuchousei/kikakuchousei40182.html',
                'gsi_spec_url': 'https://maps.gsi.go.jp/development/demtile.html',
                'gsi_horizontal': 'XYZ Mercator; GSI tile specification identifies JGD2011; current per-tile epoch not certified',
                'gsi_vertical': 'GSI Japan elevation metres, not ellipsoidal; family revised March2026; per-tile survey/release epoch unencoded and unknown',
                'gsi_resolution': 'DEM5A nominal5m source, smoothed/regridded PNG; .01m encoding is not accuracy',
                'osm_license': 'ODbL1.0; https://www.openstreetmap.org/copyright'}
    for y in config['tile_y']:
        for x in config['tile_x']:
            name = f"{config['tile_layer']}_{config['zoom']}_{x}_{y}.png"
            url = f"https://cyberjapandata.gsi.go.jp/xyz/{config['tile_layer']}/{config['zoom']}/{x}/{y}.png"
            value, record = get_bytes(url, 300000)
            z = decode_dem(value)
            (cache / name).write_bytes(value)
            record.update(file=name, sha256=digest(value), size=len(value), nodata_pixels=int(np.isnan(z).sum()),
                          valid_pixels=int(np.isfinite(z).sum()), valid_elevation_min_m=float(np.nanmin(z)),
                          valid_elevation_max_m=float(np.nanmax(z)))
            manifest['sources'].append(record)
    w, s, e, n = study_bounds(config)
    bbox = f'{s:.8f},{w:.8f},{n:.8f},{e:.8f}'
    query = ('[out:json][timeout:25][maxsize:5000000];('
             f'way[highway]({bbox});way[natural=water]({bbox});relation[natural=water]({bbox});'
             f'way[waterway]({bbox});way[building]({bbox});way[landuse]({bbox});'
             ');out body geom;')
    (cache / 'osm_query.txt').write_text(query, encoding='utf-8')
    manifest['osm_query_sha256'] = digest(query.encode())
    failures = []
    for endpoint in (config['osm_endpoint'], config['osm_fallback_endpoint']):
        try:
            value, record = get_bytes(endpoint, 5000000, urllib.parse.urlencode({'data': query}).encode())
            payload = json.loads(value)
            if 'remark' in payload:
                raise ValueError('Overpass incomplete/error remark: ' + payload['remark'])
            (cache / 'osm.json').write_bytes(value)
            record.update(file='osm.json', sha256=digest(value), size=len(value), osm_base=payload.get('osm3s', {}).get('timestamp_osm_base'),
                          elements=len(payload.get('elements', [])))
            manifest['sources'].append(record)
            manifest['osm_status'] = 'observed bounded extract; completeness unknown'
            break
        except Exception as exc:
            failures.append({'url': endpoint, 'error': str(exc)})
    manifest['osm_download_failures'] = failures
    write_json(cache / 'manifest.json', manifest)
    return manifest


def local_xy(lon, lat, center):
    """Approximate cos-corrected Mercator; explicit diagnostic-only metric frame."""
    lon, lat = np.asarray(lon), np.asarray(lat)
    scale = math.cos(math.radians(center[1]))
    x = RADIUS * np.radians(lon - center[0]) * scale
    y = RADIUS * (np.log(np.tan(np.pi / 4 + np.radians(lat) / 2)) - math.log(math.tan(math.pi / 4 + math.radians(center[1]) / 2))) * scale
    return x, y


def load_grid(config, cache):
    manifest = json.loads((cache / 'manifest.json').read_text(encoding='utf-8'))
    names = [s['file'] for s in manifest['sources']]
    if len(names) != len(set(names)):
        raise ValueError('Duplicate manifest source records')
    for source in manifest['sources']:
        if digest((cache / source['file']).read_bytes()) != source['sha256']:
            raise ValueError('Cached source hash mismatch: ' + source['file'])
    expected_tiles = {f"{config['tile_layer']}_{config['zoom']}_{x}_{y}.png"
                      for x in config['tile_x'] for y in config['tile_y']}
    recorded = {s['file'] for s in manifest['sources']}
    if not expected_tiles.issubset(recorded) or manifest['bounds_wgs84_like_lonlat'] != study_bounds(config):
        raise ValueError('Config extent is not covered by the hashed source manifest')
    for key in ('tile_x', 'tile_y'):
        sequence = config[key]
        if sequence != list(range(min(sequence), max(sequence) + 1)):
            raise ValueError('Tile coordinates must be sorted, unique and consecutive')
    if digest((cache / 'osm_query.txt').read_bytes()) != manifest['osm_query_sha256']:
        raise ValueError('Cached Overpass query hash mismatch')
    rows = []
    for y in config['tile_y']:
        rows.append(np.concatenate([decode_dem((cache / f"{config['tile_layer']}_{config['zoom']}_{x}_{y}.png").read_bytes()) for x in config['tile_x']], axis=1))
    z = coarsen(np.concatenate(rows), config['coarsen_stride'])
    w, s, e, n = study_bounds(config)
    center = [(w + e) / 2, (s + n) / 2]
    left, top = local_xy(w, n, center)
    right, bottom = local_xy(e, s, center)
    spacing = float((right - left) / z.shape[1])
    x = float(left) + (np.arange(z.shape[1]) + .5) * spacing
    y = float(top) - (np.arange(z.shape[0]) + .5) * spacing
    return z, x, y, center, manifest


def joined_rings(segments):
    """Assemble exact OSM member endpoints, retaining unknown open components."""
    pending = [list(s) for s in segments if len(s) > 1]
    rings, incomplete = [], []
    while pending:
        ring = pending.pop(0)
        progress = True
        while ring[0] != ring[-1] and progress:
            progress = False
            for i, segment in enumerate(pending):
                if ring[-1] == segment[0]:
                    ring.extend(segment[1:])
                elif ring[-1] == segment[-1]:
                    ring.extend(segment[-2::-1])
                elif ring[0] == segment[-1]:
                    ring = segment[:-1] + ring
                elif ring[0] == segment[0]:
                    ring = segment[:0:-1] + ring
                else:
                    continue
                pending.pop(i)
                progress = True
                break
        (rings if ring[0] == ring[-1] else incomplete).append(ring)
    return rings, incomplete


def segment_distance(points, a, b):
    delta = b - a
    norm = float(delta @ delta)
    if norm == 0:
        return np.linalg.norm(points - a, axis=1)
    t = np.clip((points - a) @ delta / norm, 0, 1)
    return np.linalg.norm(points - (a + t[:, None] * delta), axis=1)


def osm_constraints(payload, x, y, center, road_nearness, urban_buffer):
    from matplotlib.path import Path as PolygonPath
    xx, yy = np.meshgrid(x, y)
    points = np.column_stack([xx.ravel(), yy.ravel()])
    water = np.zeros(len(points), dtype=bool)
    urban = np.zeros(len(points), dtype=bool)
    road_distance = np.full(len(points), np.inf)
    lines, water_rings, counts = [], [], {}
    incomplete_water = 0
    source_ids = {'water': [], 'roads': [], 'built': []}

    def coords(geometry):
        return [(g['lon'], g['lat']) for g in geometry if 'lon' in g and 'lat' in g]

    def xy(poly):
        a = np.asarray(poly)
        return np.column_stack(local_xy(a[:, 0], a[:, 1], center))

    for element in sorted(payload.get('elements', []), key=lambda e: (e['type'], e['id'])):
        tags = element.get('tags', {})
        geometry = coords(element.get('geometry', []))
        identifier = f"{element['type']}/{element['id']}"
        if element['type'] == 'way' and 'highway' in tags and len(geometry) > 1:
            counts[tags['highway']] = counts.get(tags['highway'], 0) + 1
            line = xy(geometry)
            lines.append({'id': identifier, 'tags': tags, 'xy': line.tolist()})
            source_ids['roads'].append(identifier)
            if tags['highway'] not in ('footway', 'path', 'steps', 'cycleway', 'bridleway', 'construction', 'proposed'):
                for a, b in zip(line[:-1], line[1:]):
                    road_distance = np.minimum(road_distance, segment_distance(points, a, b))
        if tags.get('natural') == 'water':
            if element['type'] == 'relation':
                segments = [coords(m.get('geometry', [])) for m in element.get('members', []) if m.get('role') in ('outer', '')]
            else:
                segments = [geometry]
            rings, open_parts = joined_rings(segments)
            incomplete_water += len(open_parts)
            for ring in rings:
                polygon = xy(ring)
                water |= PolygonPath(polygon).contains_points(points, radius=1e-7)
                water_rings.append(polygon.tolist())
                source_ids['water'].append(identifier)
        if geometry and ('building' in tags or tags.get('landuse') in ('residential', 'commercial', 'industrial', 'retail')):
            line = xy(geometry)
            if geometry[0] == geometry[-1] and len(geometry) > 3:
                urban |= PolygonPath(line).contains_points(points, radius=1e-7)
            for a, b in zip(line[:-1], line[1:]):
                urban |= segment_distance(points, a, b) <= urban_buffer
            source_ids['built'].append(identifier)
    shape = (len(y), len(x))
    # Conservative grid buffer: center-water plus one full cell around polygon edges.
    cellsize = abs(float(x[1] - x[0]))
    for ring in water_rings:
        a = np.asarray(ring)
        for p, q in zip(a[:-1], a[1:]):
            water |= segment_distance(points, p, q) <= cellsize
    road_features = [e for e in payload.get('elements', []) if 'highway' in e.get('tags', {})]
    tag_counts = {key: sum(key in e.get('tags', {}) for e in road_features)
                  for key in ('surface', 'width', 'lanes', 'maxspeed', 'bridge', 'tunnel', 'layer', 'oneway', 'access')}
    return {'water': water.reshape(shape), 'urban': urban.reshape(shape),
            'road_near': (road_distance <= road_nearness).reshape(shape), 'lines': lines, 'water_rings': water_rings,
            'summary': {'highway_classes': counts, 'source_ids': source_ids, 'incomplete_water_components': incomplete_water,
                        'observed_road_property_tag_counts': tag_counts,
                        'waterway_line_features_not_modeled': sum('waterway' in e.get('tags', {}) for e in payload.get('elements', [])),
                        'relation_inner_holes': 'Conservatively filled; not treated as available land',
                        'coverage': 'Tagged returned features only; missing is unknown, not evidence of absence'}}


def edge_terms(z, slope, u, v, spacing, road_near, urban, weights):
    length = spacing * math.hypot(v[0] - u[0], v[1] - u[1])
    grade = abs(float(z[v] - z[u])) / length
    return {'distance': length, 'terrain': length * weights['slope_weight'] * float((slope[u] ** 2 + slope[v] ** 2) / 2),
            'grade': length * weights['grade_weight'] * grade ** 2,
            'road_departure': length * weights['road_weight'] * (1 - (int(road_near[u]) + int(road_near[v])) / 2),
            'built': length * weights['urban_weight'] * (int(urban[u]) + int(urban[v])) / 2}


def route(z, spacing, forbidden, road_near, urban, weights, start, goal):
    if spacing <= 0 or any(weights[k] < 0 for k in ('slope_weight', 'grade_weight', 'road_weight', 'urban_weight')):
        raise ValueError('spacing must be positive and all cost weights nonnegative')
    start, goal = tuple(start), tuple(goal)
    valid = np.isfinite(z) & ~forbidden
    if not (0 <= start[0] < z.shape[0] and 0 <= start[1] < z.shape[1] and 0 <= goal[0] < z.shape[0] and 0 <= goal[1] < z.shape[1]):
        return {'status': 'no_path', 'reason': 'endpoint outside grid'}
    if not valid[start] or not valid[goal]:
        return {'status': 'no_path', 'reason': 'endpoint forbidden or noData'}
    dy, dx = np.gradient(z, spacing)
    slope = np.hypot(dx, dy)
    # Neighbor derivatives adjacent to noData are unknown: forbid conservatively.
    valid &= np.isfinite(slope)
    graph = nx.Graph()
    for r, c in np.ndindex(z.shape):
        u = (r, c)
        if not valid[u]:
            continue
        graph.add_node(u)
        for dr, dc in NEIGHBORS:
            v = (r + dr, c + dc)
            if not (0 <= v[0] < z.shape[0] and 0 <= v[1] < z.shape[1]) or not valid[v] or v <= u:
                continue
            if dr and dc and (not valid[r, v[1]] or not valid[v[0], c]):
                continue  # No diagonal shortcut across forbidden/noData corners.
            if weights.get('max_grade_ratio') is not None:
                length = spacing * math.hypot(dr, dc)
                if abs(float(z[v] - z[u])) / length > weights['max_grade_ratio']:
                    continue
            graph.add_edge(u, v, weight=sum(edge_terms(z, slope, u, v, spacing, road_near, urban, weights).values()))
    try:
        path = nx.dijkstra_path(graph, start, goal)
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        return {'status': 'no_path', 'reason': 'disconnected permitted cells'}
    terms = dict.fromkeys(('distance', 'terrain', 'grade', 'road_departure', 'built'), 0.)
    grades = []
    for u, v in zip(path[:-1], path[1:]):
        values = edge_terms(z, slope, u, v, spacing, road_near, urban, weights)
        grades.append(abs(float(z[v] - z[u])) / values['distance'])
        for key, value in values.items():
            terms[key] += value
    return {'status': 'found_grid_diagnostic_only', 'path_rc': [list(p) for p in path],
            'objective_terms': terms, 'total_cost': sum(terms.values()), 'horizontal_length_m_approx': terms['distance'],
            'max_sampled_terrain_following_grade_pct': 100 * max(grades, default=0),
            'mean_sampled_terrain_slope_pct': 100 * float(np.mean([slope[p] for p in path])),
            'max_sampled_terrain_slope_pct': 100 * float(max(slope[p] for p in path)),
            'elevation_start_m': float(z[start]), 'elevation_end_m': float(z[goal]),
            'near_existing_road_fraction': sum(int(road_near[p]) for p in path) / len(path),
            'status_caveat': 'Terrain-following grid line; no road width, curve radius, earthworks or physical validation'}


def analyze(config, cache):
    z, x, y, center, manifest = load_grid(config, cache)
    osm_source = next((s for s in manifest['sources'] if s['file'] == 'osm.json'), None)
    osm = json.loads((cache / 'osm.json').read_text(encoding='utf-8')) if osm_source else {'elements': []}
    masks = osm_constraints(osm, x, y, center, config['road_nearness_m'], config['urban_buffer_m'])
    spacing = float(x[1] - x[0])
    result = {'schema_version': 1, 'model_version': config['model_version'], 'study_id': config['study_id'],
              'config_sha256': digest(json.dumps(config, sort_keys=True).encode()),
              'inputs': [{'file': s['file'], 'sha256': s['sha256']} for s in manifest['sources']],
              'library_versions': {'python': platform.python_version(), 'numpy': np.__version__, 'networkx': nx.__version__,
                                   'pillow': PIL.__version__, 'matplotlib': matplotlib.__version__},
              'determinism': {'seed': config['seed'], 'seed_usage': 'No randomness; seed reserved, does not affect this model',
                              'node_order': 'row then column', 'neighbor_order': [list(p) for p in NEIGHBORS],
                              'solver': 'NetworkX Dijkstra, pinned observed library version recorded'},
              'frame': {'type': 'cos(latitude0)-corrected spherical Mercator diagnostic approximation',
                        'origin_lonlat': center, 'axes': 'x east, y north, z source GSI elevation metres',
                        'source': 'GSI XYZ/JGD2011 specification; OSM lonlat not datum-shifted',
                        'certified_crs_transform': False, 'metric_scale_variation_bound_pct':
                            100 * max(abs(math.cos(math.radians(lat)) / math.cos(math.radians(center[1])) - 1) for lat in (study_bounds(config)[1], study_bounds(config)[3]))},
              'grid': {'shape_rc': list(z.shape), 'approx_spacing_m': spacing, 'coarsen': 'complete-block arithmetic mean; any noData invalidates block',
                       'sample_alignment': 'coarse cell centers (+0.5); mean of source pixel blocks; not surveyed alignment',
                       'valid_cells': int(np.isfinite(z).sum()), 'nodata_cells': int(np.isnan(z).sum()),
                       'water_forbidden_cells': int(masks['water'].sum()), 'built_soft_cost_cells': int(masks['urban'].sum())},
              'source_bounds_lonlat': study_bounds(config), 'osm': masks['summary'],
              'endpoint_status': config['endpoint_status'], 'candidates': [],
              'preservation_corridors': 'Not mapped: no real-world registration exists for port stages. No stage data consumed.',
              'infrastructure': 'Surface-only study; water forbidden. Bridges/tunnels/viaduct generation absent; source tags retained only.',
              'unknowns': ['Data gaps, terrain survey epoch/accuracy', 'Complete hydrography/buildings/urban coverage',
                           'Road widths/surface/lanes/bridge heights unless explicitly tagged', 'Drivable grade/curvature/earthworks',
                           'Any stage-geographic alignment or approved artistic layout']}
    for variant in config['variants']:
        candidate = route(z, spacing, masks['water'], masks['road_near'], masks['urban'], variant, config['start_rc'], config['goal_rc'])
        candidate.update(id=variant['id'], weights=variant)
        if 'path_rc' in candidate:
            candidate['path_xy_approx_m'] = [[float(x[c]), float(y[r]), float(z[r, c])] for r, c in candidate['path_rc']]
        result['candidates'].append(candidate)
    # Explicitly distinguish a cost optimum from terrain-following feasibility.
    strict = dict(config['variants'][1], max_grade_ratio=.12)
    result['feasibility_probe'] = route(z, spacing, masks['water'], masks['road_near'], masks['urban'], strict,
                                        config['start_rc'], config['goal_rc'])
    result['feasibility_probe']['max_grade_ratio'] = .12
    result['feasibility_probe']['status_caveat'] = 'Analytical 12% test threshold only; not an artistic or physical acceptance target'
    return result, (z, x, y, masks)


def grid_extent(x, y):
    half_x, half_y = abs(x[1] - x[0]) / 2, abs(y[1] - y[0]) / 2
    return (float(x[0] - half_x), float(x[-1] + half_x), float(y[-1] - half_y), float(y[0] + half_y))


def preview(result, arrays, destination=None):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    z, x, y, masks = arrays
    fig, axes = plt.subplots(1, 2, figsize=(15, 7))
    extent = grid_extent(x, y)  # imshow expects pixel edges; x/y are centers.
    im = axes[0].imshow(z, extent=extent, cmap='terrain')
    fig.colorbar(im, ax=axes[0], label='GSI elevation m; per-tile datum epoch unknown', shrink=.65)
    dy, dx = np.gradient(z, x[1] - x[0])
    im2 = axes[1].imshow(np.hypot(dx, dy) * 100, extent=extent, cmap='magma', vmin=0, vmax=80)
    fig.colorbar(im2, ax=axes[1], label='Terrain slope %, grid derivative', shrink=.65)
    for ax in axes:
        water = np.ma.masked_where(~masks['water'], masks['water'])
        ax.imshow(water, extent=extent, cmap=matplotlib.colors.ListedColormap(['#63b5ff']), vmin=0, vmax=1, alpha=.85)
        for line in masks['lines']:
            a = np.asarray(line['xy'])
            ax.plot(a[:, 0], a[:, 1], color='#444444', linewidth=.6, alpha=.6)
        for candidate, color in zip(result['candidates'], ('#f52550', '#ffb600', '#00a18b')):
            if 'path_xy_approx_m' not in candidate:
                continue
            a = np.asarray(candidate['path_xy_approx_m'])
            ax.plot(a[:, 0], a[:, 1], color=color, linewidth=2, label=candidate['id'])
            ax.scatter(a[[0, -1], 0], a[[0, -1], 1], c='white', edgecolors='black', s=45, zorder=8)
        ax.set_xlim(extent[0], extent[1]); ax.set_ylim(extent[2], extent[3])
        ax.set_xlabel('Approximate local east m'); ax.set_ylabel('Approximate local north m')
        ax.legend(fontsize=8); ax.set_aspect('equal')
    axes[0].set_title('Haruna bounded geographic study: elevation + corridors')
    axes[1].set_title('Terrain slope; blue = conservatively forbidden OSM water')
    fig.suptitle('P2 grid diagnostics only: arbitrary endpoints; no stage alignment or road design', fontsize=13)
    fig.text(.02, .015, 'Processed GSI elevation tiles (PDL1.0): maps.gsi.go.jp/development/ichiran.html | © OpenStreetMap contributors (ODbL): openstreetmap.org/copyright', fontsize=8)
    fig.tight_layout(rect=(0, .035, 1, .95))
    buffer = io.BytesIO()
    fig.savefig(buffer, format='png', dpi=140, metadata={'Software': 'p2_geodata deterministic diagnostic'})
    plt.close(fig)
    value = buffer.getvalue()
    if destination is not None:
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(value)
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('fetch', 'run', 'verify'))
    parser.add_argument('--config', type=Path, default=ROOT / 'configs/geodata_study.json')
    parser.add_argument('--cache', type=Path, default=ROOT / 'data/geodata/haruna_sample')
    parser.add_argument('--output', type=Path, default=ROOT / 'reports/p2/geodata')
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding='utf-8'))
    if args.action == 'fetch':
        manifest = fetch(config, args.cache)
        print(json.dumps({'sources': len(manifest['sources']), 'osm_status': manifest['osm_status']}))
        return
    result, arrays = analyze(config, args.cache)
    if args.action == 'run':
        write_json(args.output / 'study_results.json', result)
        preview(result, arrays, args.output / 'corridor_diagnostic.png')
        print(json.dumps({'candidates': [(c['id'], c['status']) for c in result['candidates']], 'grid': result['grid']}))
    else:
        previous = json.loads((args.output / 'study_results.json').read_text(encoding='utf-8'))
        if result != previous:
            raise ValueError('Recomputed study differs from saved output')
        result2, _ = analyze(config, args.cache)
        if result2 != result:
            raise ValueError('Two analyses differ')
        preview_bytes = preview(result, arrays)
        if preview_bytes != (args.output / 'corridor_diagnostic.png').read_bytes():
            raise ValueError('Recomputed preview differs from saved PNG')
        check = {'status': 'Verified by test', 'source_hashes_valid': True, 'saved_result_equal': True,
                 'two_analysis_results_equal': True, 'result_sha256': digest(json.dumps(result, sort_keys=True).encode()),
                 'candidate_paths_distinct': len({json.dumps(c.get('path_rc')) for c in result['candidates']}),
                 'preview_bytes_equal': True, 'preview_sha256': digest(preview_bytes),
                 'network_access': False}
        write_json(args.output / 'verification.json', check)
        print(json.dumps(check))


if __name__ == '__main__':
    main()
