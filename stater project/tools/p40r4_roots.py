"""Finite per-node planted-soil ownership; no Forest or source mutation.

A root is qualified by its actual closed collision node and a continuous,
branch-qualified finite soil sheet. No placement origin or generic root-height
threshold supplies a soil level. Historical contact curves remain evidence;
they need not contain an added, valid generated-side soil extension.

This bounded policy proves static interface/support and protected-access
separation. It never establishes native tree collision behavior.
"""
from __future__ import annotations
import argparse, collections, itertools
from pathlib import Path
import numpy as np
import shapely
from scipy.spatial import cKDTree
from p40r_clearance import DATA, BASE, BASE_SHA, TerrainIndex, contact_points, classify_contact, load, save, sha, triangle_contacts
from p40r2_scenery import SourceCache
from p40r3_contacts import collision_facet_ids


def _triangles(value):
    q = np.asarray(value, float)
    if q.ndim != 3 or q.shape[1:] != (3, 3) or not len(q) or not np.isfinite(q).all():
        raise ValueError('Nonempty finite Nx3x3 actual facets required')
    if np.any(np.linalg.norm(np.cross(q[:, 1]-q[:, 0], q[:, 2]-q[:, 0]), axis=1) <= 1e-12):
        raise ValueError('Degenerate facet requires separate disposition')
    return q


def collision_node_topology(triangles):
    """Qualify actual finite node, never a hull or a presumed cylinder."""
    q = _triangles(triangles)
    v, inverse = np.unique(q.reshape(-1, 3), axis=0, return_inverse=True)
    t = inverse.reshape(-1, 3)
    edges = collections.defaultdict(list)
    for i, face in enumerate(t):
        for a, b in zip(face, np.roll(face, -1)):
            edges[tuple(sorted((int(a), int(b))))].append((i, 1 if a < b else -1))
    closed = all(len(x) == 2 for x in edges.values())
    oriented = all(len(x) == 2 and x[0][1] == -x[1][1] for x in edges.values())
    adjacency = collections.defaultdict(set)
    for rows in edges.values():
        for a, b in itertools.combinations(rows, 2):
            adjacency[a[0]].add(b[0]); adjacency[b[0]].add(a[0])
    visited = set(); components = 0
    for seed in range(len(t)):
        if seed in visited: continue
        components += 1; todo = [seed]
        while todo:
            a = todo.pop()
            if a in visited: continue
            visited.add(a); todo.extend(adjacency[a]-visited)
    pairs = [(i, j) for i in range(len(t)) for j in range(i+1, len(t))]
    transverse = []
    if pairs:
        a, b = np.asarray(pairs).T
        hits = triangle_contacts(q[a], q[b], tolerance=0.)
        for (i, j), hit in zip(pairs, hits):
            if not hit: continue
            shared = sorted(set(t[i]) & set(t[j]))
            points = contact_points(q[i], q[j])
            if not shared:
                transverse.append([i, j]); continue
            if len(shared) == 1:
                outside = len(points) and np.max(np.linalg.norm(points-v[shared[0]], axis=1)) > 1e-7
            elif len(shared) == 2:
                a, b = v[shared]; d = b-a
                u = np.clip((points-a)@d/(d@d), 0, 1)
                outside = len(points) and np.max(np.linalg.norm(points-a-u[:, None]*d, axis=1)) > 1e-7
            else: outside = True
            if outside: transverse.append([i, j])
    origin = v.mean(0)
    signed_volume = float(np.einsum('ij,ij->i', q[:, 0]-origin,
                          np.cross(q[:, 1]-origin, q[:, 2]-origin)).sum()/6)
    return {'closed_two_manifold': closed, 'consistent_edge_orientation': oriented,
            'connected_components': components, 'nonadjacent_self_contacts': transverse,
            'signed_volume_m3': signed_volume, 'vertex_count': len(v), 'facet_count': len(q),
            'qualified': bool(closed and oriented and components == 1 and not transverse and abs(signed_volume) > 1e-10)}


def _height(tri, xy):
    tri = np.asarray(tri)
    uv = np.linalg.solve((tri[1:, :2]-tri[0, :2]).T, (np.asarray(xy)-tri[0, :2]).T).T
    return tri[0, 2] + uv @ (tri[1:, 2]-tri[0, 2])


def _contour(node, soil, tolerance):
    """Actual triangle/triangle intersections, welded only in 3D tolerance."""
    index = TerrainIndex(soil.reshape(-1, 3), np.arange(len(soil)*3).reshape(-1, 3))
    pairs = index.compare_triangles(node, include_all_pairs=True, burial_screen=False)['all_contact_pairs']
    segments = []; contacts = []
    for ni, si in pairs:
        points = contact_points(node[ni], soil[si])
        if len(points) < 2: continue
        a, b = max(itertools.combinations(points, 2), key=lambda x: np.linalg.norm(x[1]-x[0]))
        if np.linalg.norm(b-a) <= tolerance: continue
        segments.append([a, b]); contacts.append({'node_facet': int(ni), 'soil_facet': int(si),
                                                  'segment_m': [a.tolist(), b.tolist()]})
    if not segments:
        return {'qualified': False, 'reason': 'No finite planted contour', 'contacts': contacts}
    points = np.asarray(segments).reshape(-1, 3)
    parent = np.arange(len(points))
    def find(i):
        while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
        return int(i)
    for i, j in sorted(cKDTree(points).query_pairs(tolerance)):
        a, b = find(i), find(j); parent[max(a, b)] = min(a, b)
    groups = collections.defaultdict(list)
    for i, point in enumerate(points): groups[find(i)].append(point)
    maximum_weld = max((float(np.max(np.linalg.norm(np.asarray(group)[:, None]-np.asarray(group)[None, :], axis=2)))
                        for group in groups.values()), default=0.)
    edges = {tuple(sorted((find(i), find(i+1)))) for i in range(0, len(points), 2) if find(i) != find(i+1)}
    adjacency = collections.defaultdict(set)
    for a, b in edges: adjacency[a].add(b); adjacency[b].add(a)
    seen = set(); components = 0
    for seed in adjacency:
        if seed in seen: continue
        components += 1; todo = [seed]
        while todo:
            i = todo.pop()
            if i in seen: continue
            seen.add(i); todo.extend(adjacency[i]-seen)
    failures = {str(i): len(v) for i, v in adjacency.items() if len(v) != 2}
    return {'qualified': bool(components == 1 and not failures and maximum_weld <= tolerance), 'connected_contours': components,
            'contour_vertex_count': len(adjacency), 'non_degree_two_vertices': failures,
            'contacts': contacts, 'endpoint_weld_tolerance_m': tolerance,
            'maximum_actual_endpoint_weld_m': maximum_weld}


def qualify_planted_node(node_triangles, source_soil, generated_soil, *, branch_id,
                         protected_access, tolerance_m=1e-5, area_tolerance_m2=1e-8):
    """Conservative root/soil-extension contract for one unchanged source node.

    All passed-in source soil must belong to the explicit, physical source
    branch. The caller supplies *all* physical soil over the node footprint;
    multivalued/overlapping incompatible sheets reject. Generated soil extends
    finite original soil, never replaces/lowers it or buries the whole tree.
    One closed interface around the original node proves rooted continuity.
    Required accessible space is supplied explicitly, never inferred from an
    origin or absence of known obstacles.
    """
    if not branch_id: raise ValueError('Explicit source-qualified soil branch required')
    if not np.isfinite(tolerance_m) or tolerance_m <= 0 or not np.isfinite(area_tolerance_m2) or area_tolerance_m2 <= 0:
        raise ValueError('Finite positive numerical tolerances required')
    if protected_access is None or protected_access.is_empty or not protected_access.is_valid:
        raise ValueError('Explicit finite nonempty protected-access geometry required')
    node, source, generated = map(_triangles, (node_triangles, source_soil, generated_soil))
    topology = collision_node_topology(node)
    reasons = []
    if not topology['qualified']: reasons.append('Collision node is not a qualified finite simple closed component')
    soil = np.concatenate((source, generated))
    n = np.cross(soil[:, 1]-soil[:, 0], soil[:, 2]-soil[:, 0])
    if np.any(abs(n[:, 2]) <= 1e-10):
        return {'status': 'Blocked', 'reasons': reasons+['Non-scalar soil requires a different branch'], 'node_topology': topology}
    polys = shapely.polygons(soil[:, :, :2]); footprint = shapely.union_all(shapely.polygons(node[:, :, :2]))
    domain = shapely.union_all(polys)
    uncovered = float(footprint.difference(domain).area)
    if uncovered > area_tolerance_m2: reasons.append('Finite soil does not support full actual node footprint')
    overlap_errors = []; generated_duplicates = []; maximum_overlap_delta = 0.
    # Pairwise linear-height extrema occur at clipped polygon vertices. This
    # checks all overlap interiors, not only origins, centroids or contacts.
    tree = shapely.STRtree(polys)
    for i, poly in enumerate(polys):
        for j in tree.query(poly, predicate='intersects'):
            j = int(j)
            if j <= i: continue
            overlap = poly.intersection(polys[j]).intersection(footprint)
            if overlap.is_empty: continue
            coordinates = shapely.get_coordinates(overlap)
            if not len(coordinates): continue
            delta = float(np.max(abs(_height(soil[i], coordinates)-_height(soil[j], coordinates))))
            maximum_overlap_delta = max(maximum_overlap_delta, delta)
            if delta > tolerance_m: overlap_errors.append({'soil_facets': [i, j], 'maximum_height_conflict_m': delta})
            if i >= len(source) and overlap.area > area_tolerance_m2:
                # Interior duplicate generated support is a distinct defect,
                # even where its numerical elevation happens to match.
                generated_duplicates.append({'soil_facets': [i, j], 'overlap_area_m2': float(overlap.area)})
    if overlap_errors: reasons.append('Soil branch has a multivalued or discontinuous interface')
    if generated_duplicates: reasons.append('Duplicate generated support surfaces require local topology/ownership repair')
    generated_domain = shapely.union_all(polys[len(source):])
    source_domain = shapely.union_all(polys[:len(source)])
    duplicate = source_domain.intersection(generated_domain).intersection(footprint)
    source_generated_overlap = float(duplicate.area)
    # Coincident source/generator surfaces need separate owner attribution; this
    # policy is a root continuation, not a duplicate-ground collision waiver.
    # Serialized source-boundary rounding can create a nanometre-wide strip.
    # Its *entire* finite geometry must lie in both numerical boundary rims;
    # an area-only threshold cannot pardon a genuine interior duplicate.
    outside_rim = duplicate.difference(source_domain.boundary.buffer(tolerance_m)).union(
        duplicate.difference(generated_domain.boundary.buffer(tolerance_m)))
    outside_rim_area = float(outside_rim.area)
    if source_generated_overlap > area_tolerance_m2 and outside_rim_area > 1e-15:
        reasons.append('Positive-area duplicate soil requires separate physical ownership')
    protected_overlap = float(footprint.intersection(protected_access).area)
    protected_distance = float(footprint.distance(protected_access))
    if footprint.intersects(protected_access): reasons.append('Original collision node intrudes into protected accessible space')
    source_contacts = _contour(node, source, tolerance_m)
    generated_contacts = _contour(node, generated, tolerance_m)
    full_contour = _contour(node, soil, tolerance_m)
    if not source_contacts['contacts']: reasons.append('No actual finite source soil/node planting witness')
    if not full_contour['qualified']: reasons.append('Source and generated soil do not form one closed planted contour')
    # This is an additional conservative source-derived collar bound, not an
    # origin-relative generic root-height permission. Even a single smooth new
    # soil sheet cannot creep above the actually observed planted collar into
    # the trunk/crown and claim success merely because a loop still exists.
    native_collar_top = max((p[2] for c in source_contacts['contacts'] for p in c['segment_m']), default=None)
    generated_collar_top = max((p[2] for c in generated_contacts['contacts'] for p in c['segment_m']), default=None)
    if native_collar_top is not None and generated_collar_top is not None and generated_collar_top > native_collar_top+tolerance_m:
        reasons.append('New generated soil contact rises above actual source-planted collar')
    vertices = np.unique(node.reshape(-1, 3), axis=0)
    index = TerrainIndex(soil.reshape(-1, 3), np.arange(len(soil)*3).reshape(-1, 3))
    samples = index.sample(vertices)
    signed = []
    for p, values in zip(vertices, samples):
        heights = [z for _, z in values]
        if not heights or max(heights)-min(heights) > tolerance_m:
            reasons.append('Node vertex has missing or ambiguous actual soil'); continue
        signed.append(float(p[2]-heights[0]))
    bottom = vertices[abs(vertices[:, 2]-vertices[:, 2].min()) <= tolerance_m]
    top = vertices[abs(vertices[:, 2]-vertices[:, 2].max()) <= tolerance_m]
    def extreme_depth(points):
        results = index.sample(points); vals = []
        for p, rows in zip(points, results):
            if not rows: return None
            vals.extend(p[2]-z for _, z in rows)
        return [float(min(vals)), float(max(vals))]
    bottom_signed = extreme_depth(bottom); top_signed = extreme_depth(top)
    if bottom_signed is None or bottom_signed[1] >= -tolerance_m: reasons.append('Actual node bottom is not buried/supported')
    if top_signed is None or top_signed[0] <= tolerance_m: reasons.append('Actual node top is buried; not a planted extension')
    return {'schema': 'nsjt-p40r4-per-node-root-soil/1', 'status': 'Passed' if not reasons else 'Blocked',
            'reasons': sorted(set(reasons)), 'source_branch': branch_id, 'node_topology': topology,
            'actual_node_projected_area_m2': float(footprint.area), 'uncovered_soil_area_m2': uncovered,
            'source_generated_duplicate_soil_area_m2': source_generated_overlap,
            'duplicate_soil_area_outside_numerical_shared_rim_m2': outside_rim_area,
            'maximum_soil_overlap_height_delta_m': maximum_overlap_delta, 'soil_conflicts': overlap_errors,
            'generated_soil_duplicate_pairs': generated_duplicates,
            'protected_access_overlap_m2': protected_overlap, 'protected_access_distance_m': protected_distance,
            'original_source_contour': source_contacts, 'combined_planted_contour': full_contour,
            'generated_side_contour': generated_contacts,
            'actual_source_collar_top_z_m': native_collar_top, 'generated_collar_top_z_m': generated_collar_top,
            'bottom_minus_soil_range_m': bottom_signed, 'top_minus_soil_range_m': top_signed,
            'node_vertex_minus_soil_range_m': [min(signed), max(signed)] if signed else None,
            'origin_used_as_soil': False, 'source_geometry_changed': False, 'placements_changed': False,
            'policy': 'Finite generated-side soil extension; original finite soil/collision retained, one source-anchored planted interface, bottom buried/top exposed, no protected-access intrusion. No root-height or exact-old-curve exemption.',
            'native_collision_and_visual_acceptance': 'Unknown; static geometry only'}


def build(output, geometry=None, contacts=None):
    output = Path(output)
    if output.exists(): raise ValueError('Fresh root evidence output required')
    geometry = Path(geometry or DATA/'p40r3/source_collision_owner01/geometry.npz')
    contacts = Path(contacts or DATA/'p40r3/source_collision_owner01/contacts.json')
    a = np.load(geometry)
    if 'collision_enabled' not in a: raise ValueError('Actual generated collision policy required')
    q = a['vertices'][a['triangles']]; enabled = a['collision_enabled']
    source_path = DATA/'p40/context01/boundaries.npz'
    source_ground = np.load(source_path)['source_triangles']
    ledger_path = DATA/'p40/context01/source_boundary_ledger.json'; ledger = load(ledger_path)
    ends = np.cumsum([r['triangles'] for r in ledger])
    if ends[-1] != len(source_ground): raise ValueError('Source soil ledger cardinality mismatch')
    source_index = TerrainIndex(source_ground.reshape(-1, 3), np.arange(len(source_ground)*3).reshape(-1, 3))
    generated_index = TerrainIndex(a['vertices'], a['triangles'])
    road = []; start = 0
    for row, end in zip(ledger, ends):
        if any('_road_' in name.lower() for name in row['source_names']): road.extend(source_ground[start:end])
        start = int(end)
    if not road: raise ValueError('Actual original road geometry missing')
    candidate_path = DATA/'p33/engineering03/haruna_akagi_3_7500_3301/candidate.json'
    frames = load(candidate_path)['frames']
    lane = shapely.Polygon([f['cross_section'][0][:2] for f in frames]+[f['cross_section'][-1][:2] for f in frames[::-1]])
    access = shapely.union_all([shapely.union_all(shapely.polygons(np.asarray(road)[:, :, :2])), lane])
    historical = load(contacts); cache = SourceCache(); rows = []
    try:
        for consumer in sorted(r['consumer'] for r in historical['consumers'] if r['source_kind'] == 'original_forest'):
            src = cache.get(consumer); ids = collision_facet_ids(src); node = src['triangles'][ids]
            old = [r for r in historical['pairs'] if r['consumer'] == consumer]
            found = generated_index.compare_triangles(node, include_all_pairs=True, burial_screen=False)
            current = [{'source_facet': int(ids[ni]), 'generated_face': int(gi),
                        'generated_collision_enabled': bool(enabled[gi]),
                        'contact': classify_contact(node[ni], q[gi])}
                       for ni, gi in found['all_contact_pairs']]
            physical = [r for r in current if r['generated_collision_enabled']]
            node_paths = {tuple(p['node_path']) for p in src['metadata']['geometry_parts'] if any(str(n).startswith('colmesh') for n in p['node_path'])}
            if len(node_paths) != 1: raise ValueError('One explicit collision node per region required; split consumers by actual node')
            base = {'consumer': consumer, 'source_shape': src['shape'], 'source_node_path': list(next(iter(node_paths))),
                    'source_collision_facet_ids': ids.tolist(), 'historical_contact_pairs': old,
                    'actual_requeried_contact_pairs': current,
                    'actual_physical_generated_contact_pairs': len(physical), 'source_and_forest_unchanged': True}
            if not physical:
                base.update(status='No active generated collision contact under inherited whole-chunk policy',
                            physical_disposition='Source node and native support remain immutable; these generated render-only contacts are not physical terrain/collider penetrations. Visual burial/appearance remains Unknown.',
                            new_collision_disable=False, source_node_topology=collision_node_topology(node))
                rows.append(base); continue
            footprint = shapely.union_all(shapely.polygons(node[:, :, :2]))
            source_ids = source_index.tree.query(footprint, predicate='intersects')
            generated_ids = generated_index.tree.query(footprint, predicate='intersects')
            generated_ids = generated_ids[enabled[generated_ids]]
            # Select by actual finite footprint, never by common first-hit,
            # maximum Z or similarity to a historical root height.
            owners = sorted(set(int(np.searchsorted(ends, i, side='right')) for i in source_ids))
            evidence = []
            for owner in owners:
                obj = cache.scene[ledger[owner]['id']]['record']
                evidence.append({'source_consumer': ledger[owner]['id'], 'source_names': ledger[owner]['source_names'],
                                 'collisionType': obj.get('collisionType', 'omitted')})
            if any(row['collisionType'] != 'Visible Mesh Final' for row in evidence):
                base.update(status='Blocked', reasons=['Selected source soil physical ownership is not explicit'])
            else:
                branch = '|'.join(row['source_consumer'] for row in evidence)
                result = qualify_planted_node(node, source_ground[source_ids], q[generated_ids], branch_id=branch, protected_access=access)
                base.update(result)
                # Local contour indices explicitly reference actual global node,
                # source and generated facets for independent replay.
                base.update(source_soil_facet_ids=source_ids.tolist(), generated_soil_facet_ids=generated_ids.tolist(),
                            source_soil_ownership=evidence)
            rows.append(base)
    finally: cache.close()
    result = {'schema': 'nsjt-p40r4-root-disposition-catalog/1', 'regions': rows,
              'physical_regions': sum(r['actual_physical_generated_contact_pairs'] > 0 for r in rows),
              'qualified_physical_regions': sum(r.get('status') == 'Passed' for r in rows),
              'blocked_physical_regions': [r['consumer'] for r in rows if r.get('status') == 'Blocked'],
              'protected_access_scope': 'Actual original road triangles and entire frozen connector lane; no claim to enumerate future/new gameplay access areas',
              'query_scope': 'All actual collision facets of the seven retained Forest contact regions; not an enumeration of every original placement',
              'source_geometry_changed': False, 'forest_placements_changed': False, 'native_acceptance': 'Unknown',
              'accepted_immutable_source': {'path': str(BASE), 'verified_sha256': BASE_SHA},
              'policy_code_sha256': sha(Path(__file__)),
              'evidence_hashes': {str(p): sha(p) for p in (geometry, contacts, source_path, ledger_path, candidate_path)}}
    output.mkdir(parents=True)
    save(output/'root_catalog.json', result)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--geometry', type=Path); parser.add_argument('--contacts', type=Path)
    args = parser.parse_args(); result = build(args.output, args.geometry, args.contacts)
    print({k: result[k] for k in ('physical_regions', 'qualified_physical_regions', 'blocked_physical_regions')})
