"""Source-aware local branch evidence, including zero-XY-area source walls.

This module never projects a vertical wall into a heightfield or authorizes a
generated cliff from its slope alone.  The audit reads frozen source facets and
the retained separated-sheet construction.  It writes only a fresh evidence
directory; it does not change either input or qualify the complete world.
"""
from pathlib import Path
import argparse
import json

import numpy as np
import shapely

from p40_context import DATA, load, save, sha


def edge_components(triangles):
    """Connected components by exact full 3D source edges, never XY coincidence.

    Identity is analytical only: no coordinate is welded, snapped or changed.
    Components may contain walls and floors. Separate consumers remain recorded
    by the caller, even where an identical full geometric edge joins them.
    """
    triangles = np.asarray(triangles, dtype=float)
    if triangles.ndim != 3 or triangles.shape[1:] != (3, 3):
        raise ValueError('Expected finite triangular source facets')
    if not np.isfinite(triangles).all():
        raise ValueError('Nonfinite source geometry')
    count = len(triangles)
    vertices, indexed = np.unique(triangles.reshape(-1, 3), axis=0, return_inverse=True)
    indexed = indexed.reshape(-1, 3)
    edges = np.sort(np.concatenate([indexed[:, [0, 1]], indexed[:, [1, 2]], indexed[:, [2, 0]]]), axis=1)
    _, inverse, incidence = np.unique(edges, axis=0, return_inverse=True, return_counts=True)
    face = np.tile(np.arange(count), 3)
    order = np.argsort(inverse, kind='stable')
    starts = np.r_[0, np.cumsum(incidence)]
    parent = np.arange(count)

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return int(i)

    for edge in np.flatnonzero(incidence > 1):
        linked = face[order[starts[edge]:starts[edge + 1]]]
        root = find(int(linked[0]))
        for item in linked[1:]:
            other = find(int(item))
            if root != other:
                parent[max(root, other)] = min(root, other)
                root = find(root)
    return np.array([find(i) for i in range(count)], dtype=np.int64)


def vertical_wall_mask(triangles, normal_z_tolerance=1e-8, minimum_height_m=1.):
    """Actual nondegenerate vertical facets, retained despite zero XY area."""
    triangles = np.asarray(triangles, dtype=float)
    cross = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    lengths = np.linalg.norm(cross, axis=1)
    return ((lengths > 1e-10)
            & (np.abs(cross[:, 2]) <= normal_z_tolerance * lengths)
            & (np.ptp(triangles[:, :, 2], axis=1) >= minimum_height_m))


def wall_height_interval(triangle, xy, maximum_distance_m=.2):
    """Intersect an actual vertical triangle at nearest XY on its wall line.

    Returns the finite Z interval at that wall station and the lateral gap.
    It does not extrapolate the facet plane or pretend the query lies on it.
    """
    triangle = np.asarray(triangle, dtype=float)
    xy = np.asarray(xy, dtype=float)
    if not vertical_wall_mask(triangle[None])[0]:
        return None
    points = triangle[:, :2]
    distances = np.linalg.norm(points[:, None] - points[None, :], axis=2)
    a, b = np.unravel_index(np.argmax(distances), distances.shape)
    direction = points[b] - points[a]
    length = float(np.linalg.norm(direction))
    if length <= 1e-12:
        return None
    direction /= length
    stations = (points - points[a]) @ direction
    wanted = float(np.clip((xy - points[a]) @ direction, stations.min(), stations.max()))
    point = points[a] + wanted * direction
    gap = float(np.linalg.norm(xy - point))
    if gap > maximum_distance_m:
        return None
    heights = []
    for i in range(3):
        j = (i + 1) % 3
        first, last = float(stations[i]), float(stations[j])
        if abs(first - last) < 1e-12:
            if abs(wanted - first) <= 1e-8:
                heights.extend([float(triangle[i, 2]), float(triangle[j, 2])])
        elif min(first, last) - 1e-8 <= wanted <= max(first, last) + 1e-8:
            fraction = np.clip((wanted - first) / (last - first), 0., 1.)
            heights.append(float(triangle[i, 2] + fraction * (triangle[j, 2] - triangle[i, 2])))
    if not heights:
        return None
    return {'nearest_wall_xy_m': point.tolist(), 'lateral_gap_m': gap,
            'wall_interval_z_m': [min(heights), max(heights)]}


def plane_section(triangles, center, direction, half_length_m=40.):
    """Finite triangle/vertical-plane intersections in station/Z coordinates."""
    triangles = np.asarray(triangles, dtype=float)
    center, direction = np.asarray(center, float), np.asarray(direction, float)
    direction = direction / np.linalg.norm(direction)
    perpendicular = np.array([-direction[1], direction[0]])
    result = []
    for index, triangle in enumerate(triangles):
        side = (triangle[:, :2] - center) @ perpendicular
        points = []
        for i in range(3):
            j = (i + 1) % 3
            if abs(side[i]) <= 1e-8:
                points.append(triangle[i])
            if side[i] * side[j] < 0:
                fraction = side[i] / (side[i] - side[j])
                points.append(triangle[i] + fraction * (triangle[j] - triangle[i]))
        if len(points) < 2:
            continue
        points = np.unique(np.asarray(points), axis=0)
        if len(points) < 2:
            continue
        pair = np.unravel_index(np.argmax(np.linalg.norm(points[:, None] - points[None, :], axis=2)), (len(points), len(points)))
        selected = points[list(pair)]
        stations = (selected[:, :2] - center) @ direction
        if stations.max() < -half_length_m or stations.min() > half_length_m:
            continue
        # Clip in the actual section plane; no Z extrapolation.
        lo, hi = 0., 1.
        ds = stations[1] - stations[0]
        if abs(ds) > 1e-12:
            limits = sorted([(-half_length_m - stations[0]) / ds, (half_length_m - stations[0]) / ds])
            lo, hi = max(lo, limits[0]), min(hi, limits[1])
        if hi < lo:
            continue
        ends = selected[0] + np.array([lo, hi])[:, None] * (selected[1] - selected[0])
        result.append({'local_facet': index, 'station_z_m': np.c_[(ends[:, :2] - center) @ direction, ends[:, 2]].tolist()})
    return result


def audit(output, geometry=None):
    """Bounded four-witness evidence; retains explicit unresolved construction."""
    output = Path(output)
    geometry = Path(geometry or DATA / 'p40r2/layered_ownership03/unified_geometry.npz')
    source_path = DATA / 'p40/context01/boundaries.npz'
    ledger_path = DATA / 'p40/context01/source_boundary_ledger.json'
    historical_path = DATA / 'p40r/boundaries07/conflict_regions.json'
    if output.exists():
        raise ValueError('Fresh branch evidence output required')
    sources = np.load(source_path)['source_triangles']
    generated = np.load(geometry)
    gv, gt = generated['vertices'], generated['triangles']
    source_ledger = load(ledger_path)
    offsets = np.cumsum([0] + [r['triangles'] for r in source_ledger])
    components = edge_components(sources)
    walls = np.flatnonzero(vertical_wall_mask(sources))
    source_tree = shapely.STRtree(shapely.polygons(sources[:, :, :2]))
    generated_polygons = shapely.polygons(gv[gt, :2])
    generated_tree = shapely.STRtree(generated_polygons)
    raw_edges = np.sort(np.concatenate([gt[:, [0, 1]], gt[:, [1, 2]], gt[:, [2, 0]]]), axis=1)
    edges, incidence = np.unique(raw_edges, axis=0, return_counts=True)
    boundary_edges = edges[incidence == 1]
    boundary_tree = shapely.STRtree(shapely.linestrings(gv[boundary_edges, :2]))
    samples = {r['sample_id']: r for r in load(historical_path)['samples']}
    witnesses = [('crossing02', np.array([-7132.802402087, 2164.852092472]), 32893)]
    for name in ('1822', '15', '3'):
        record = samples['p40r_boundary_sample_' + name]
        witnesses.append(('sample' + name, np.array(record['point_world_xyz_m'][:2]), record['source_triangle_index']))
    output.mkdir(parents=True)
    records = []
    for name, point, target in witnesses:
        local_sources = source_tree.query(shapely.Point(point), predicate='dwithin', distance=40.)
        # Degenerate XY polygons remain in STRtree but are not relied upon for
        # identifying walls: finite segment/height tests inspect every wall.
        wall_records = []
        for index in walls:
            hit = wall_height_interval(sources[index], point)
            if hit is None:
                continue
            consumer = int(np.searchsorted(offsets, index, side='right') - 1)
            wall_records.append(dict(hit, source_global_facet=int(index),
                                     source_local_facet=int(index - offsets[consumer]),
                                     consumer=source_ledger[consumer]['id'],
                                     source_component=int(components[index]),
                                     original_wall=True))
        generated_ids = generated_tree.query(shapely.Point(point), predicate='dwithin', distance=40.)
        nearby_edges = boundary_tree.query(shapely.Point(point), predicate='dwithin', distance=.2)
        edge_records = []
        for i in nearby_edges:
            edge = boundary_edges[i]
            coords = gv[edge]
            horizontal = float(np.linalg.norm(coords[1, :2] - coords[0, :2]))
            slope = float(np.degrees(np.arctan2(abs(coords[1, 2] - coords[0, 2]), horizontal)))
            supported = []
            for wall in wall_records:
                interval = wall['wall_interval_z_m']
                if coords[:, 2].min() >= interval[0] - .1 and coords[:, 2].max() <= interval[1] + .1:
                    supported.append(wall['source_global_facet'])
            edge_records.append({'indices': edge.tolist(), 'world_xyz_m': coords.tolist(),
                                 'slope_degrees': slope, 'nearby_spanning_original_wall_facets': supported})
        direction = np.array([1., 0.])
        if wall_records:
            wall = sources[wall_records[0]['source_global_facet']]
            normal = np.cross(wall[1] - wall[0], wall[2] - wall[0])[:2]
            direction = normal / np.linalg.norm(normal)
        elif name == 'crossing02':
            edge = sources[target][[2, 0], :2]
            tangent = edge[1] - edge[0]
            direction = np.array([-tangent[1], tangent[0]]) / np.linalg.norm(tangent)
        source_sections = plane_section(sources[local_sources], point, direction)
        generated_sections = plane_section(gv[gt[generated_ids]], point, direction)
        for row in source_sections:
            row['global_facet'] = int(local_sources[row['local_facet']])
        for row in generated_sections:
            row['global_facet'] = int(generated_ids[row['local_facet']])
        record = {'witness': name, 'xy_m': point.tolist(), 'target_source_facet': int(target),
                  'target_component': int(components[target]), 'original_vertical_wall_facets': wall_records,
                  'nearby_generated_boundary_edges': edge_records,
                  'section_direction_xy': direction.tolist(), 'source_section': source_sections,
                  'generated_section': generated_sections,
                  'full_world_acceptance': False, 'geometry_changed': False}
        if name in ('sample15', 'sample3'):
            record['disposition'] = 'Existing source cliff joins lower floor and upper rim; lower-floor scalar Z is not a mandatory generated upper-surface control. Generated upper-rim continuity and clearance remain separately required.'
        elif name == 'sample1822':
            record['disposition'] = 'Original source wall spans the generated boundary elevation; a scalar match to the upper mountain facet is not the correct sole contract. Abrupt generated boundary slopes and actual wall contact require generated-only ownership/trim qualification.'
        else:
            record['disposition'] = 'Separated source/road elevations are legitimate distinct controls, but the retained generated boundary contains an almost vertical bridge between them without a verified source wall. Reconstruct or conservatively replace generated terrain; do not relabel as rock merely to pass.'
        records.append(record)
        np.savez_compressed(output / (name + '_local_geometry.npz'), source_facets=sources[local_sources],
                            source_global_indices=local_sources, source_components=components[local_sources],
                            generated_facets=gv[gt[generated_ids]], generated_global_indices=generated_ids)
    save(output / 'branches.json', records)
    _preview(records, output)
    summary = {'schema': 'nsjt-p40r3-source-branch-evidence/1', 'status': 'Observed source topology and unresolved generated construction; not complete-world acceptance',
               'source_triangles': len(sources), 'exact_edge_components': int(len(np.unique(components))),
               'source_vertical_facets': len(walls), 'witness_count': len(records),
               'input_hashes': {str(p): sha(p) for p in (source_path, ledger_path, historical_path, geometry, Path(__file__))},
               'artifact_hashes': {p.name: sha(p) for p in output.iterdir() if p.is_file()},
               'source_changed': False, 'generated_input_changed': False, 'native_ready': False}
    save(output / 'manifest.json', summary)
    return summary


def _preview(records, output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    for ax, record in zip(axes.flat, records):
        for key, color, label in [('source_section', '#243e83', 'Original source facets'),
                                  ('generated_section', '#d48520', 'Retained generated facets')]:
            segments = [r['station_z_m'] for r in record[key]]
            ax.add_collection(LineCollection(segments, colors=color, linewidths=1., label=label))
        ax.autoscale()
        ax.set(xlabel='Signed station (m)', ylabel='World elevation (m)', title=record['witness'] + ' — actual vertical-plane section')
        ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(output / 'source_generated_sections.png', dpi=160)
    plt.close(fig)


def crossing_fallback(output, geometry=None):
    """One bounded lower-sheet recovery using the frozen colliding P33 soil.

    The source mountain remains a separate upper sheet.  This changes generated
    heights only; it is deliberately not a reconstruction of a fictional wall
    between coincident source/road XY controls. Output remains an engineering
    candidate pending independent complete source/vehicle/coverage checks.
    """
    from p40r2_ownership import _barycentric
    geometry = Path(geometry or DATA / 'p40r2/layered_ownership03/unified_geometry.npz')
    frozen_path = DATA / 'p33/landscape03/terrain_geometry.npz'
    source_path = DATA / 'p40/context01/boundaries.npz'
    output = Path(output)
    if output.exists():
        raise ValueError('Fresh bounded fallback output required')
    a = np.load(geometry)
    vertices, triangles = a['vertices'].copy(), a['triangles']
    original = vertices.copy()
    frozen = np.load(frozen_path)
    fv, ft = frozen['vertices'], frozen['triangles']
    fp = shapely.polygons(fv[ft, :2])
    tree = shapely.STRtree(fp)
    source = np.load(source_path)['source_triangles'][32893]
    center = np.array([-7132.802402087, 2164.852092472])
    tangent = source[0, :2] - source[2, :2]
    tangent /= np.linalg.norm(tangent)
    inward = np.array([-tangent[1], tangent[0]])
    offset = vertices[:, :2] - center
    along, outward = offset @ tangent, -(offset @ inward)

    def fade(value, inner, outer):
        u = np.clip((value - inner) / (outer - inner), 0., 1.)
        return 1 - u ** 3 * (10 - 15 * u + 6 * u ** 2)

    # Explicit generated design band, one fixed trial; no radius/bearing search.
    # The source edge is not an infinite straight ownership boundary. Actual
    # generated sheets may lie on either side of this local tangent as the
    # authored source contour bends; an artificial half-plane cut would leave
    # a height step. The finite source footprint remains unchanged/excluded by
    # the retained generated topology, not by this approximation to its edge.
    weight = fade(abs(along), 20., 50.) * fade(abs(outward), 6., 30.)
    protected = np.zeros(len(vertices), bool)
    protected[np.unique(triangles[a['roles'] != 0])] = True
    selected = np.flatnonzero((weight > 0) & ~protected)
    missing, ambiguous, values = [], [], {}
    for i in selected:
        point = shapely.Point(vertices[i, :2])
        ids = tree.query(point, predicate='dwithin', distance=1e-6)
        heights = []
        for parent in ids:
            if fp[parent].distance(point) <= 1e-6:
                heights.append(float(_barycentric(vertices[i:i + 1, :2], fv[ft[parent]])[0]))
        if not heights:
            missing.append(int(i))
            continue
        if max(heights) - min(heights) > 1e-5:
            ambiguous.append(int(i))
            continue
        target = float(np.mean(heights))
        # A lower-sheet fallback never raises an accepted/frozen physical plane.
        if target < vertices[i, 2]:
            vertices[i, 2] += weight[i] * (target - vertices[i, 2])
            values[int(i)] = target
    changed = np.any(vertices != original, axis=1)
    affected = np.any(changed[triangles], axis=1)
    facets = vertices[triangles[affected]]
    normals = np.cross(facets[:, 1] - facets[:, 0], facets[:, 2] - facets[:, 0])
    slope = np.degrees(np.arccos(np.clip(abs(normals[:, 2]) / np.linalg.norm(normals, axis=1), 0, 1)))
    old_facets = original[triangles[affected]]
    old_normals = np.cross(old_facets[:, 1] - old_facets[:, 0], old_facets[:, 2] - old_facets[:, 0])
    old_slope = np.degrees(np.arccos(np.clip(abs(old_normals[:, 2]) / np.linalg.norm(old_normals, axis=1), 0, 1)))
    output.mkdir(parents=True)
    fields = {k: a[k] for k in a.files}
    fields['vertices'] = vertices
    np.savez_compressed(output / 'unified_geometry.npz', **fields)
    np.savez_compressed(output / 'changes.npz', changed_vertices=np.flatnonzero(changed),
                        affected_facets=np.flatnonzero(affected), previous_xyz=original[changed],
                        new_xyz=vertices[changed], affected_before_slope=old_slope,
                        affected_after_slope=slope)
    result = {'schema': 'nsjt-p40r3-single-source-informed-fallback/1',
              'construction': 'Generated lower sheet blends to actual frozen P33 soil; unchanged original upper mountain remains separated',
              'design_band_m': {'full_longitudinal_half_length': 20., 'outer_longitudinal_half_length': 50.,
                                'full_outward_inset': 6., 'outer_outward_recovery': 30.},
              'changed_vertices': int(changed.sum()), 'affected_facets': int(affected.sum()),
              'maximum_lowering_m': float(np.max(original[:, 2] - vertices[:, 2])),
              'missing_frozen_reference_vertices': missing, 'ambiguous_frozen_reference_vertices': ambiguous,
              'before_facets_over_45_degrees': int((old_slope > 45.).sum()),
              'after_facets_over_45_degrees': int((slope > 45.).sum()),
              'maximum_after_slope_degrees': float(slope.max(initial=0)),
              'new_or_increased_facets_over_45_degrees': int(((slope > 45.) & (slope > old_slope + 1e-6)).sum()),
              'source_original_changed': False, 'protected_collar_vertices_changed': bool(changed[protected].any()),
              'xy_changed': False, 'topology_changed': False, 'native_ready': False,
              'status': 'Pending complete geometry qualification' if not missing and not ambiguous and not np.any(slope > 45.) else 'Rejected or incomplete bounded candidate; do not activate',
              'mandatory_remaining': ['Finite original-source and vehicle clearance', 'Actual lower/upper boundary ownership',
                                      'Whole composition topology and collision', 'Driver-view coverage', 'Generated environment resampling'],
              'input_hashes': {str(p): sha(p) for p in (geometry, frozen_path, source_path, Path(__file__))},
              'geometry_sha256': sha(output / 'unified_geometry.npz')}
    save(output / 'fallback_manifest.json', result)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--geometry', type=Path)
    parser.add_argument('--fallback', action='store_true')
    args = parser.parse_args()
    print(json.dumps(crossing_fallback(args.output, args.geometry) if args.fallback else audit(args.output, args.geometry)))
