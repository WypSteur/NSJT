"""P4.0 deterministic rural zoning, parcels and a separate generated Forest layer.

This module only reads the accepted world and writes fresh local generated data.
MLIT codes guide broad zones; parcel boundaries and vegetation are design data,
not cadastral/vegetation observations. No native launch or source edit occurs.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import itertools
import json
import math
from pathlib import Path
import uuid
import zipfile

import numpy as np
from scipy.spatial import cKDTree
from shapely import affinity
from shapely.geometry import Point, Polygon, box, mapping, shape
from shapely.ops import unary_union

WORLD = Path(r'D:\NotSoJapanToge_Geodata\p35r\integrated01\not_so_japan_toge.zip')
WORLD_SHA = '73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d'
REGISTRY = WORLD.with_name('registry.json')
BASE = 'levels/not_so_japan_toge/'
DEFAULT = {'schema': 'nsjt-p40-environment-config/1', 'seed': 4001,
           'zone_spacing_m': 60., 'parcel_min_area_m2': 1000.,
           'parcel_max_slope_degrees': 10., 'tree_max_slope_degrees': 42.,
           'vegetation_limit_m_from_road': 650., 'cluster_cell_m': 100.,
           'forest_cluster_probability': .69, 'open_cluster_probability': .20,
           'tree_min_separation_m': 7., 'low_min_separation_m': 2.,
           'original_forest_clearance_m': 2., 'vegetation_budget': 24000,
           'scale_range': [.8, 1.12], 'tree_candidates_per_cluster': 26,
           'low_candidates_per_cluster': 16,
           'road_clearance_design_m': 2., 'generated_ctxid': 0}


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def _rng(seed, label):
    # Independent keyed streams make tile/parcel identities insensitive to order.
    return np.random.default_rng(int.from_bytes(hashlib.sha256(f'{seed}/{label}'.encode()).digest()[:8], 'little'))


def _polygons(geom):
    if geom.is_empty:
        return []
    if geom.geom_type == 'Polygon':
        return [geom]
    if hasattr(geom, 'geoms'):
        return [p for g in geom.geoms for p in _polygons(g)]
    return []


def _mesh_bounds(payload):
    # Bounds include every instantiated primitive/LOD, rather than one selected
    # triangle detail. Reuse the accepted semantic COLLADA reader, never export.
    from p1_geometry import parse_dae
    parsed = parse_dae(payload)
    points = []
    for inst in parsed['instances']:
        matrix = np.asarray(inst['matrix'], float)
        for primitive in parsed['geometries'][inst['geometry_id']]['primitives']:
            triangles = np.asarray(primitive['triangles'], float)
            if triangles.size:
                xyz = triangles.reshape(-1, 3)
                points.append(xyz @ matrix[:3, :3].T + matrix[:3, 3])
    if not points:
        raise ValueError('Forest shape has no measured instantiated triangle bounds')
    points = np.concatenate(points)
    if not np.isfinite(points).all():
        raise ValueError('Nonfinite Forest mesh positions')
    return np.array([points.min(0), points.max(0)])


def vegetation_catalog(world=WORLD, registry=REGISTRY):
    """Inspect all 35 native-verified types, preserving definitions and resources."""
    if file_sha(world) != WORLD_SHA:
        raise ValueError('Accepted P3.5R2 world changed')
    registry = json.loads(Path(registry).read_text())
    sources = {s['source_id']: s for s in registry['sources']}
    resources = {r['runtime_name']: r for r in registry['resources'] if r['resource_type'] == 'forest_type'}
    mesh_resources = {'/'+BASE+r['output_path']: r for r in registry['resources'] if r['resource_type'] == 'mesh'}
    result = []
    with zipfile.ZipFile(world) as z:
        definitions = json.loads(z.read(BASE+'art/forest/managedItemData.json'))
        if len(definitions) != 35 or set(definitions) != set(resources):
            raise ValueError('Accepted Forest type identity/count mismatch')
        for key in sorted(definitions):
            definition = definitions[key]
            names = sorted({sources[s]['original_name'] for s in resources[key]['source_aliases']})
            lowered = ' '.join(names).lower()
            role = ('grass' if any(s in lowered for s in ('grass', 'fern', 'knotweed', 'conyza')) else
                    'bush' if 'bush' in lowered else 'tree')
            path = definition['shapeFile']; payload = z.read(path.lstrip('/'))
            bounds = _mesh_bounds(payload)
            mesh = mesh_resources.get(path)
            if not mesh:
                raise ValueError('Forest shape outside accepted canonical registry')
            materials = sorted(set(mesh.get('dependencies', {}).values()))
            result.append({'canonical_type': key, 'source_names': names, 'role': role,
                           'definition': definition, 'definition_sha256': sha(encoded(definition)),
                           'shape': path, 'shape_sha256': sha(payload), 'material_resource_ids': materials,
                           'local_bounds': bounds.tolist(),
                           'horizontal_radius_m': float(np.linalg.norm(np.max(abs(bounds[:, :2]), axis=0))),
                           'measured_height_m': float(bounds[1, 2]-bounds[0, 2])})
    return {'schema': 'nsjt-p40-vegetation-catalog/1', 'world_sha256': WORLD_SHA,
            'type_count': len(result), 'types': result,
            'native_binding': 'Original definitions/types verified; generated alias registrations require new native acceptance',
            'rights': 'Private local restricted source reuse; rights unknown'}


def native_column_yaw(degrees):
    a = math.radians(float(degrees)); c, s = math.cos(a), math.sin(a)
    # The nine serialized numbers are three native basis columns; scale stays
    # separate. Native source-reference P3.5R witnesses proved this convention.
    return [c, s, 0., -s, c, 0., 0., 0., 1.]


def original_forest_envelopes(catalog, world=WORLD):
    """Reconstruct all accepted original world AABBs with the native column rule.

    Includes every instantiated shape detail in catalog bounds, every original
    rotation and scale; placements are neither moved nor deduplicated.
    """
    if file_sha(world) != WORLD_SHA:
        raise ValueError('Accepted original Forest world changed')
    index = {r['canonical_type']: r for r in catalog['types']}
    envelopes = []; evidence = []
    with zipfile.ZipFile(world) as archive:
        members = sorted(n for n in archive.namelist() if n.endswith('.forest4.json'))
        if len(members) != 35:
            raise ValueError('Original Forest partition count changed')
        for member in members:
            payload = archive.read(member); rows = [json.loads(s) for s in payload.splitlines() if s.strip()]
            key = Path(member).name.removesuffix('.forest4.json')
            if key not in index or any(r['type'] != key for r in rows):
                raise ValueError('Original filename/type identity mismatch')
            b = np.asarray(index[key]['local_bounds'], float)
            corners = np.array(list(itertools.product(*zip(*b))))
            matrices = np.asarray([r['rotationMatrix'] for r in rows]).reshape(-1, 3, 3)
            # Serialized column triplets are transposed to native matrix;
            # row-vector points then multiply that matrix transpose, i.e. S.
            positions = np.asarray([r['pos'] for r in rows]); scales = np.asarray([r['scale'] for r in rows])
            points = np.einsum('kj,njl->nkl', corners, matrices)*scales[:, None, None]+positions[:, None, :]
            envelopes.append(np.stack([points.min(1), points.max(1)], axis=1))
            evidence.append({'member': member, 'sha256': sha(payload), 'count': len(rows), 'type': key})
    result = np.concatenate(envelopes)
    if result.shape != (69337, 2, 3) or not np.isfinite(result).all():
        raise ValueError('Complete finite original Forest envelope scope required')
    return result, evidence


def classify_zone(landuse_code, slope_degrees, config=DEFAULT):
    code = int(landuse_code); slope = float(slope_degrees)
    if not math.isfinite(slope) or slope < 0:
        raise ValueError('Invalid terrain slope')
    if code == 1100:
        return 'water_reference_exclusion'
    if code in (100, 200) and slope <= config['parcel_max_slope_degrees']:
        return 'agriculture'
    if code == 500:
        return 'mountain_forest' if slope >= 18 else 'foothill_forest'
    if slope >= 18:
        return 'foothill_forest'
    if code in (700, 901, 902):
        return 'rural_reference_development_unmodelled'
    return 'open_grassland'


def _validate_samples(sampled, n):
    required = {'z': (n,), 'normal': (n, 3), 'slope_degrees': (n,),
                'landuse_code': (n,), 'source_lonlat': (n, 2), 'valid': (n,)}
    out = {}
    for key, wanted in required.items():
        out[key] = np.asarray(sampled[key])
        if out[key].shape != wanted:
            raise ValueError('Terrain sample shape: '+key)
    mask = out['valid'].astype(bool)
    for key in ('z', 'normal', 'slope_degrees', 'source_lonlat'):
        if not np.isfinite(out[key][mask]).all():
            raise ValueError('Nonfinite valid terrain sample: '+key)
    return out


def zones(domain, sampler, exclusion, config=DEFAULT):
    """Generalized generated zones; connected categorical tiles are NOT fields."""
    spacing = config['zone_spacing_m']; xmin, ymin, xmax, ymax = domain.bounds
    rows = []
    for iy in range(math.floor(ymin/spacing), math.ceil(ymax/spacing)):
        for ix in range(math.floor(xmin/spacing), math.ceil(xmax/spacing)):
            cell = box(ix*spacing, iy*spacing, (ix+1)*spacing, (iy+1)*spacing).intersection(domain)
            if cell.is_empty:
                continue
            center = cell.representative_point()
            rows.append((ix, iy, cell, center.x, center.y))
    if not rows:
        return {'type': 'FeatureCollection', 'features': []}
    sampled = _validate_samples(sampler(np.asarray([[r[3], r[4]] for r in rows])), len(rows))
    groups = {}
    for i, row in enumerate(rows):
        if not sampled['valid'][i]:
            continue
        zone = classify_zone(sampled['landuse_code'][i], sampled['slope_degrees'][i], config)
        groups.setdefault(zone, []).append((row[2], int(sampled['landuse_code'][i])))
    features = []
    for zone in sorted(groups):
        merged = unary_union([x[0] for x in groups[zone]]).difference(exclusion)
        for i, polygon in enumerate(sorted(_polygons(merged), key=lambda p: (p.bounds, p.area))):
            if polygon.area < spacing*spacing*.1:
                continue
            props = {'id': f'p40_zone_{zone}_{i:04d}', 'zone': zone, 'area_m2': polygon.area,
                     'provenance': 'Generated broad zone; mapped MLIT2021 categorical reference plus generated terrain slope',
                     'classification_codes': sorted(set(x[1] for x in groups[zone])),
                     'sampling_spacing_m': spacing, 'is_cadastral_boundary': False}
            features.append({'type': 'Feature', 'properties': props, 'geometry': mapping(polygon)})
    return {'type': 'FeatureCollection', 'features': features}


def agricultural_parcels(zone_collection, sampler, road_exclusion, protected, config=DEFAULT,
                        permitted_surface=None):
    """Generate varied local parcel geometry within broad agriculture masks.

    Off-grid staggered subdivisions have stable keyed dimensions and clipped
    edges. No field is claimed to have an observed cadastral boundary, crop or
    irrigation regime. Cells are not copied directly from the MLIT raster.
    """
    features = []
    forbidden = road_exclusion.union(protected)
    for feature in zone_collection['features']:
        if feature['properties']['zone'] != 'agriculture':
            continue
        polygon = shape(feature['geometry']).difference(forbidden.buffer(3.))
        if permitted_surface is not None:
            # Actual serialized triangle-slope domain, where supplied by the
            # production terrain adapter; prevents steep unobserved interiors.
            polygon = polygon.intersection(permitted_surface)
        if polygon.is_empty:
            continue
        zid = feature['properties']['id']; rng = _rng(config['seed'], 'parcel/'+zid)
        # A stable broad orientation is generated design, not a real parcel bearing.
        angle = float(rng.uniform(-35, 35)); rotated = affinity.rotate(polygon, -angle, origin=(0, 0))
        xmin, ymin, xmax, ymax = rotated.bounds; y = ymin; row = 0
        while y < ymax:
            height = float(rng.uniform(43, 94)); x = xmin-float(rng.uniform(0, 71)); column = 0
            while x < xmax:
                width = float(rng.uniform(55, 148))
                rect = box(x+2, y+2, x+width-2, min(y+height-2, ymax))
                clipped = affinity.rotate(rect, angle, origin=(0, 0)).intersection(polygon)
                for part, field in enumerate(_polygons(clipped)):
                    if field.area < config['parcel_min_area_m2']:
                        continue
                    # Actual sample checks vertices and interior; coarse zone
                    # membership alone cannot admit a steep generated field.
                    pts = np.array([*list(field.exterior.coords)[:-1], list(field.representative_point().coords)[0]])
                    sampled = _validate_samples(sampler(pts), len(pts))
                    if not sampled['valid'].all() or sampled['slope_degrees'].max() > config['parcel_max_slope_degrees']:
                        continue
                    fid = f'{zid}_parcel_{row}_{column}_{part}'
                    features.append({'type': 'Feature', 'geometry': mapping(field),
                                     'properties': {'id': fid, 'zone_id': zid,
                                      'provenance': 'Generated agricultural parcel, MLIT broad zoning only',
                                      'is_cadastral_boundary': False, 'area_m2': field.area,
                                      'max_sampled_slope_degrees': float(sampled['slope_degrees'].max()),
                                      'design_orientation_degrees': angle,
                                      'crop_and_irrigation': 'Unknown; dry visual field prototype'}})
                x += width; column += 1
            y += height; row += 1
    return {'type': 'FeatureCollection', 'features': features}


def _select_assets(catalog):
    selected = {}
    # Exact source identities established in the accepted registry, not guessed
    # incompatible vegetation imported from elsewhere.
    choices = {'tree': ('sm_akina_dry_bunaa_001_', 'sm_akagi_dry_treea01_00_'),
               'bush': ('sm_akina_dry_busha_100_', 'sm_akagi_dry_busha_00_'),
               'grass': ('sm_akina_grass_13_', 'sm_akagi_dry_grassa_00_')}
    for role, prefixes in choices.items():
        rows = []
        for prefix in prefixes:
            matches = [r for r in catalog['types'] if any(n.startswith(prefix) for n in r['source_names'])]
            if len(matches) != 1 or matches[0]['role'] != role:
                raise ValueError('Missing or ambiguous selected canonical vegetation: '+prefix)
            rows.append(matches[0])
        selected[role] = rows
    return selected


def generated_alias(asset):
    key = 'NSJT_P40_FOREST_'+sha(asset['canonical_type'].encode())[:24]
    definition = copy.deepcopy(asset['definition'])
    definition['name'] = definition['internalName'] = key
    if 'persistentId' in definition:
        definition['persistentId'] = str(uuid.uuid5(uuid.NAMESPACE_URL, 'nsjt/p40/forest/'+key))
    return key, definition


def vegetation(domain, sampler, zone_collection, parcels, road_exclusion,
               protected_exclusion, original_forest_bounds, catalog, config=DEFAULT):
    """Clustered generated-only Forest placements with full measured XY envelopes.

    original_forest_bounds is N×2×3 native-correct conservative world bounds,
    not a list of origins. Reject all generated plant horizontal envelopes
    touching those bounds, roads, protected stage footprints or field interiors.
    """
    selected = _select_assets(catalog)
    fields = unary_union([shape(f['geometry']) for f in parcels['features']])
    zones_by_kind = {}
    for f in zone_collection['features']:
        zones_by_kind.setdefault(f['properties']['zone'], []).append(shape(f['geometry']))
    forest_zone = unary_union(zones_by_kind.get('mountain_forest', [])+zones_by_kind.get('foothill_forest', []))
    water = unary_union(zones_by_kind.get('water_reference_exclusion', []))
    base_forbidden = road_exclusion.buffer(config['road_clearance_design_m']).union(protected_exclusion).union(water)
    bounds = np.asarray(original_forest_bounds, float)
    if bounds.size == 0:
        bounds = np.empty((0, 2, 3))
    if bounds.shape[1:] != (2, 3) or not np.isfinite(bounds).all() or (bounds[:, 0] > bounds[:, 1]).any():
        raise ValueError('Measured original Forest bounds N×2×3 required')
    centers = bounds[:, :, :2].mean(1); radii = np.linalg.norm((bounds[:, 1, :2]-bounds[:, 0, :2])/2, axis=1)
    original_index = cKDTree(centers) if len(bounds) else None
    max_original_radius = radii.max(initial=0.)
    step = config['cluster_cell_m']; xmin, ymin, xmax, ymax = domain.bounds
    candidates = []
    for iy in range(math.floor(ymin/step), math.ceil(ymax/step)):
        for ix in range(math.floor(xmin/step), math.ceil(xmax/step)):
            rng = _rng(config['seed'], f'cluster/{ix}/{iy}')
            center = np.array([(ix+rng.uniform(.1, .9))*step, (iy+rng.uniform(.1, .9))*step])
            pt = Point(center); in_forest = forest_zone.covers(pt)
            if not domain.covers(pt) or road_exclusion.distance(pt) > config['vegetation_limit_m_from_road']:
                continue
            probability = config['forest_cluster_probability'] if in_forest else config['open_cluster_probability']
            if rng.random() >= probability:
                continue
            count = config['tree_candidates_per_cluster'] if in_forest else config['low_candidates_per_cluster']
            # Anisotropic groves and edge thickets, rather than uniform scatter.
            heading = rng.uniform(0, 2*math.pi); c, s = math.cos(heading), math.sin(heading)
            rot = np.array([[c, -s], [s, c]])
            offsets = rng.normal(size=(count, 2))*[step*.24, step*.14]
            for j, xy in enumerate(center+offsets@rot.T):
                role = ('tree' if rng.random() < .72 else 'bush') if in_forest else ('bush' if rng.random() < .25 else 'grass')
                asset = selected[role][int(rng.integers(0, len(selected[role])))]
                candidates.append((f'p40_{ix}_{iy}_{j}', xy, role, asset, float(rng.uniform(*config['scale_range'])), float(rng.uniform(0, 360))))
    if not candidates:
        return {}, {}, [], {'candidate_count': 0, 'accepted_count': 0, 'rejections': {}}
    sampled = _validate_samples(sampler(np.array([v[1] for v in candidates])), len(candidates))
    accepted = []; definitions = {}; records = {}; rejected = {}; occupied = {}
    max_generated_radius = max(a['horizontal_radius_m'] for values in selected.values() for a in values)*max(config['scale_range'])
    def reject(reason):
        rejected[reason] = rejected.get(reason, 0)+1
    for i, (identity, xy, role, asset, scale, yaw) in enumerate(candidates):
        if len(accepted) >= config['vegetation_budget']:
            reject('budget'); continue
        if not sampled['valid'][i] or sampled['normal'][i, 2] <= 0:
            reject('no_generated_surface'); continue
        slope_limit = config['tree_max_slope_degrees'] if role == 'tree' else 38.
        if sampled['slope_degrees'][i] > slope_limit:
            reject('slope'); continue
        radius = asset['horizontal_radius_m']*scale
        pt = Point(xy); envelope = pt.buffer(radius, quad_segs=8)
        if not domain.covers(envelope):
            reject('domain'); continue
        if base_forbidden.intersects(envelope):
            reject('road_or_protected_or_water'); continue
        if fields.intersects(envelope):
            reject('field_interior'); continue
        # Recheck all shortlisted original full AABBs using exact circle/box
        # distance. Tree origins alone cannot establish canopy clearance.
        if original_index:
            nearby = original_index.query_ball_point(xy, radius+max_original_radius+config['original_forest_clearance_m'])
            conflict = False
            for k in nearby:
                distance = np.linalg.norm(np.maximum(np.maximum(bounds[k, 0, :2]-xy, xy-bounds[k, 1, :2]), 0))
                if distance <= radius+config['original_forest_clearance_m']:
                    conflict = True; break
            if conflict:
                reject('original_forest_envelope'); continue
        # Spatial bucket test includes both complete generated plant radii.
        bucket_size = 30.; cell = np.floor(xy/bucket_size).astype(int)
        search = math.ceil((radius+max_generated_radius)/bucket_size); collision = False
        for dx in range(-search, search+1):
            for dy in range(-search, search+1):
                for other, other_radius in occupied.get((cell[0]+dx, cell[1]+dy), []):
                    separation = config['tree_min_separation_m'] if role == 'tree' else config['low_min_separation_m']
                    if np.linalg.norm(xy-other) < max(radius+other_radius, separation):
                        collision = True; break
                if collision: break
            if collision: break
        if collision:
            reject('generated_spacing'); continue
        key, definition = generated_alias(asset); definitions[key] = definition
        # Keep trees upright (native yaw only); generated grass/bush normal
        # alignment is not invented. Root follows actual terrain height.
        row = {'type': key, 'pos': [float(xy[0]), float(xy[1]), float(sampled['z'][i])],
               'rotationMatrix': native_column_yaw(yaw), 'scale': scale, 'ctxid': config['generated_ctxid']}
        records.setdefault(key, []).append(row)
        occupied.setdefault(tuple(cell), []).append((xy, radius))
        accepted.append({'id': identity, 'type': key, 'record_index': len(records[key]),
                         'source_canonical_type': asset['canonical_type'], 'role': role,
                         'position': row['pos'], 'native_yaw_degrees': yaw,
                         'horizontal_envelope_radius_m': radius,
                         'source_lonlat': sampled['source_lonlat'][i].tolist(),
                         'reference_landuse_code': int(sampled['landuse_code'][i]),
                         'generated_terrain_normal': sampled['normal'][i].tolist(),
                         'terrain_slope_degrees': float(sampled['slope_degrees'][i]),
                         'provenance': 'P40 generated placement, original canonical shape reused unchanged'})
    return definitions, records, accepted, {'candidate_count': len(candidates), 'accepted_count': len(accepted), 'rejections': rejected}


def generate(output, domain, sampler, road_exclusion, protected_exclusion,
             original_forest_bounds, catalog=None, config=None, provenance=None,
             agricultural_surface=None):
    """Build one fresh generated environment directory, without a whole-world copy."""
    output = Path(output)
    if output.exists():
        raise ValueError('Fresh output required; preserve earlier generated evidence')
    cfg = {**DEFAULT, **(config or {})}
    if cfg['schema'] != DEFAULT['schema'] or cfg['zone_spacing_m'] <= 0 or cfg['cluster_cell_m'] <= 0:
        raise ValueError('Unsupported or invalid environment configuration')
    catalog = catalog or vegetation_catalog()
    exclusions = road_exclusion.union(protected_exclusion)
    zone_collection = zones(domain, sampler, exclusions, cfg)
    parcels = agricultural_parcels(zone_collection, sampler, road_exclusion, protected_exclusion, cfg,
                                  agricultural_surface)
    definitions, records, ledger, report = vegetation(domain, sampler, zone_collection, parcels,
                                                       road_exclusion, protected_exclusion,
                                                       original_forest_bounds, catalog, cfg)
    files = {'catalog.json': encoded(catalog), 'config.json': encoded(cfg),
             'land_use_zones.geojson': encoded(zone_collection), 'agricultural_parcels.geojson': encoded(parcels),
             'generated_managedItemData.json': encoded(definitions),
             'generated_placement_ledger.json': encoded(ledger)}
    for key in sorted(records):
        files['forest/'+key+'.forest4.json'] = b''.join(encoded(row) for row in records[key])
    manifest = {'schema': 'nsjt-p40-rural-environment/1', 'source_world_sha256': WORLD_SHA,
                'original_forest_policy': 'All35definitions/files and69337individualrecords unchanged; generated-only alias files',
                'manager_policy': 'Use existing one Forest owner; no additional Forest scene object',
                'generated_aliases': {k: {'source_type': next(x['source_canonical_type'] for x in ledger if x['type'] == k),
                                          'shape': v['shapeFile'], 'definition_sha256': sha(encoded(v))}
                                      for k, v in definitions.items()},
                'generated_forest_count': len(ledger), 'generated_type_count': len(definitions),
                'zone_count': len(zone_collection['features']), 'parcel_count': len(parcels['features']),
                'parcel_area_m2': sum(f['properties']['area_m2'] for f in parcels['features']),
                'report': report, 'provenance': provenance or {},
                'native_status': 'Unknown; no staging/launch',
                'limits': ['MLIT nominal100m categories are broad zoning, not parcel observations',
                           'Field crops/irrigation/water topology are unverified; dry visual prototype',
                           'New Forest alias registration/material appearance requires native verification',
                           'Generated-only yaw plants stay upright; no source Forest transform changed'],
                'files': {n: {'sha256': sha(b), 'bytes': len(b)} for n, b in sorted(files.items())}}
    output.mkdir(parents=True)
    for name, payload in files.items():
        path = output/name; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(payload)
    (output/'manifest.json').write_bytes(encoded(manifest))
    return manifest


def build_environment(context_path, terrain_dir, output, config=None):
    """Run against accepted original resources and actual serialized P4 terrain."""
    from p40_terrain import TerrainSampler
    context_path = Path(context_path); terrain_dir = Path(terrain_dir)
    context = json.loads(context_path.read_text())
    if context['baseline_sha256'] != WORLD_SHA or context['original_forest_count'] != 69337 or context['original_forest_types'] != 35:
        raise ValueError('Original source scope/context changed')
    pinned_paths = [context_path, Path(context['protected_geojson']),
                    context_path.with_name('source_scene_bounds.json'),
                    terrain_dir/'regional_geometry.npz', terrain_dir/'domain.geojson', terrain_dir/'manifest.json',
                    Path(__file__), REGISTRY, WORLD]
    pins = {str(p): file_sha(p) for p in pinned_paths}
    geo = json.loads(Path(context['protected_geojson']).read_text())
    shapes = {f['properties']['role']: shape(f['geometry']) for f in geo['features']}
    road = shapes['road_lane']
    # Full source mountain/ground footprints protect source-stage vegetation;
    # a generous generated-only margin avoids planting at exposed source seams.
    protected = shapes['source_ground'].buffer(20.)
    obstacles = json.loads(context_path.with_name('source_scene_bounds.json').read_text())
    local_objects = []
    skipped_large = []
    for row in obstacles:
        bounds = np.asarray(row['bounds_m'])
        if row['hidden']:
            continue
        if np.linalg.norm(bounds[1, :2]-bounds[0, :2]) <= 200.:
            local_objects.append(box(*bounds[0, :2], *bounds[1, :2]))
        else:
            skipped_large.append(row['id'])
    protected = protected.union(unary_union(local_objects))
    catalog = vegetation_catalog(); original_bounds, original_files = original_forest_envelopes(catalog)
    sampler = TerrainSampler(terrain_dir)
    triangles = sampler.v[sampler.t]
    normals = np.cross(triangles[:, 1]-triangles[:, 0], triangles[:, 2]-triangles[:, 0])
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    slopes = np.degrees(np.arccos(np.clip(normals[:, 2], -1, 1)))
    parcel_slope_limit = {**DEFAULT, **(config or {})}['parcel_max_slope_degrees']
    permitted_agriculture = unary_union(sampler.polys[slopes <= parcel_slope_limit])
    provenance = {'inputs': pins, 'original_forest_files': original_files,
                  'original_envelope_policy': 'Every original placement measured native-column AABB from all shape details; 69337 preserved independently',
                  'protected_source_policy': 'Actual source-ground union +20m vegetation margin; all nonhidden <=200m XY-diagonal source scene AABBs',
                  'additional_local_source_obstacle_boxes': len(local_objects),
                  'large_source_bounds_not_used_as_blanket_exclusion': skipped_large,
                  'large_source_bounds_limit': 'Large sky/background/source bounds need coordinator independent3D disposition; not collision-free just because AABB omitted',
                  'terrain_policy': 'Height/normal/landuse from actual serialized regional mesh triangles; holes rejected',
                  'parcel_slope_policy': 'Intersect every field with exact serialized triangle union whose face slope <= configured agricultural limit; sampled boundary/interior checks also required',
                  'forest_serialization_evidence': 'P3.5R native source-reference basis column triplets, scale separate',
                  'filename_type_evidence': 'Installed lua/ge/extensions/editor/resourceChecker/resourceUtil.lua forestInternals basename lookup; original native type/partition convention',
                  'water_policy': 'MLIT1100reference zones exclude plants; no invented wetland/river topology'}
    if any(file_sha(p) != h for p, h in pins.items()):
        raise ValueError('Environment input changed during inspection')
    result = generate(output, sampler.coverage, sampler.sample, road, protected, original_bounds,
                      catalog, config, provenance, permitted_agriculture)
    if any(file_sha(p) != h for p, h in pins.items()):
        raise ValueError('Environment input changed during generation; retain outputs as failed evidence')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['catalog', 'build'])
    parser.add_argument('output', type=Path)
    parser.add_argument('--context', type=Path)
    parser.add_argument('--terrain', type=Path)
    parser.add_argument('--config', type=Path)
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit('Fresh output required')
    if args.command == 'catalog':
        catalog = vegetation_catalog(); args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(encoded(catalog)); print(json.dumps({'type_count': catalog['type_count'], 'output': str(args.output)}))
    else:
        if args.context is None or args.terrain is None:
            parser.error('build requires --context and --terrain')
        result = build_environment(args.context, args.terrain, args.output,
                                   None if args.config is None else json.loads(args.config.read_text()))
        print(json.dumps({'generated_forest_count': result['generated_forest_count'],
                          'generated_type_count': result['generated_type_count'],
                          'zone_count': result['zone_count'], 'parcel_count': result['parcel_count'],
                          'parcel_area_m2': result['parcel_area_m2'], 'report': result['report']}))
