"""Finite, source-qualified infrastructure/soil ownership for P4.0R4.

No convex solid is inferred from a hull, and no contact disappears from the
ledger. A closed source shell must first pass exact manifold/orientation and
all-face self-contact tests. A generated soil joint is qualified only below
its actual exposed cap and outside actual road traffic prisms. Open source
support surfaces never acquire this solid exemption. Native behavior remains
unknown; this module reads preserved assets and writes only fresh evidence.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import itertools
from pathlib import Path
import re

import numpy as np
import shapely

from p40r_clearance import (DATA, BASE, BASE_SHA, TerrainIndex, classify_contact,
                           contact_points, load, save, sha, triangle_contacts)
from p40r2_scenery import SourceCache
from p40r3_branches import edge_components


def _facets(value):
    value = np.asarray(value, float)
    if value.ndim != 3 or value.shape[1:] != (3, 3) or not len(value):
        raise ValueError('Nonempty Nx3x3 triangular geometry required')
    if not np.isfinite(value).all():
        raise ValueError('Finite geometry required')
    return value


def facet_digest(triangles):
    return hashlib.sha256(np.asarray(triangles, dtype='<f8').tobytes()).hexdigest()


def qualify_solid(triangles, tolerance=1e-7):
    """Qualify the actual finite shell; shared simplices alone may touch.

    Vertex identities are exact coordinates, not rounded/welded geometry. The
    pair screen includes incident faces: a common edge/vertex is no excuse for
    a second intersection away from that simplex. Topological vertex links
    must be single cycles, rejecting pinched shells. All 3D triangle pairs in
    intersecting finite AABBs are tested, including coplanar overlaps.
    """
    tri = _facets(triangles)
    if not np.isfinite(tolerance) or tolerance <= 0:
        raise ValueError('Finite positive numerical tolerance required')
    v, inverse = np.unique(tri.reshape(-1, 3), axis=0, return_inverse=True)
    t = inverse.reshape(-1, 3)
    normal = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])
    degenerate = np.flatnonzero(np.linalg.norm(normal, axis=1) <= 1e-12)
    directed = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    edges, ids, count = np.unique(np.sort(directed, axis=1), axis=0,
                                  return_inverse=True, return_counts=True)
    orientation = np.where(directed[:, 0] < directed[:, 1], 1, -1)
    sums = np.bincount(ids, weights=orientation, minlength=len(edges))
    links_bad = []
    for i in range(len(v)):
        adjacent = t[np.any(t == i, axis=1)]
        links = [list(face[face != i]) for face in adjacent]
        if any(len(link) != 2 for link in links):
            links_bad.append(i); continue
        adjacency = collections.defaultdict(set)
        for a, b in links:
            adjacency[int(a)].add(int(b)); adjacency[int(b)].add(int(a))
        reached = set()
        stack = [next(iter(adjacency))] if adjacency else []
        while stack:
            n = stack.pop()
            if n not in reached:
                reached.add(n); stack.extend(adjacency[n]-reached)
        if len(reached) != len(adjacency) or any(len(q) != 2 for q in adjacency.values()):
            links_bad.append(i)
    center = v.mean(0)
    volume = float(np.einsum('ij,ij->i', tri[:, 0]-center,
                            np.cross(tri[:, 1]-center, tri[:, 2]-center)).sum()/6.)
    index = TerrainIndex(tri.reshape(-1, 3), np.arange(len(tri)*3).reshape(-1, 3))
    pairs = index.tree.query(index.boxes)
    a, b = pairs[:, pairs[0] < pairs[1]]
    valid = (index.low[a, 2] <= index.high[b, 2]+tolerance) & (index.low[b, 2] <= index.high[a, 2]+tolerance)
    a, b = a[valid], b[valid]
    bad = []
    tested = 0
    for first in range(0, len(a), 2048):
        aa, bb = a[first:first+2048], b[first:first+2048]
        ok = (np.linalg.norm(normal[aa], axis=1) > 1e-12) & (np.linalg.norm(normal[bb], axis=1) > 1e-12)
        aa, bb = aa[ok], bb[ok]
        hits = triangle_contacts(tri[aa], tri[bb], tolerance=tolerance)
        tested += len(aa)
        for i, j in zip(aa[hits], bb[hits]):
            points = contact_points(tri[i], tri[j], tolerance=tolerance)
            common = np.intersect1d(t[i], t[j])
            permitted = False
            if len(common) == 1:
                permitted = len(points) > 0 and bool(np.max(np.linalg.norm(points-v[common[0]], axis=1)) <= tolerance)
            elif len(common) == 2:
                p, q = v[common]; d = q-p
                u = np.clip((points-p)@d/(d@d), 0, 1) if len(points) else np.empty(0)
                permitted = len(points) > 0 and bool(np.max(np.linalg.norm(points-(p+u[:, None]*d), axis=1)) <= tolerance)
            # Three shared vertices is duplicate surface, never legitimate.
            if not permitted:
                bad.append({'faces': [int(i), int(j)], 'shared_vertices': len(common),
                            'classification': classify_contact(tri[i], tri[j])['classification'],
                            'witnesses': points.tolist()})
    components = edge_components(tri)
    passed = (not len(degenerate) and np.all(count == 2) and np.all(sums == 0)
              and not links_bad and not bad and len(set(components)) == 1
              and abs(volume) > 1e-10)
    return {'qualified': bool(passed), 'triangle_sha256': facet_digest(tri), 'faces': len(tri), 'vertices': len(v),
            'closed_edge_incidence': bool(np.all(count == 2)),
            'consistent_edge_orientation': bool(np.all(sums == 0)),
            'invalid_vertex_links': links_bad, 'degenerate_faces': degenerate.tolist(),
            'edge_components': len(set(components)), 'signed_volume_m3': volume,
            'outward_orientation_sign': 1 if volume > 0 else -1,
            'aabb_qualified_self_pairs_tested': tested,
            'self_intersections': bad, 'convex_hull_used': False,
            'native_physical_solid': 'Unknown; finite geometric shell qualification only'}


def plane_height(triangle, xy):
    triangle = np.asarray(triangle, float); xy = np.asarray(xy, float)
    n = np.cross(triangle[1]-triangle[0], triangle[2]-triangle[0])
    if abs(n[2]) <= 1e-12:
        raise ValueError('Vertical face cannot define a scalar branch height')
    return triangle[0, 2]-((xy-triangle[0, :2])@n[:2])/n[2]


def finite_height_overlap(a, b):
    """Exact piecewise-linear Z-difference bounds on finite projected facets."""
    a, b = _facets([a])[0], _facets([b])[0]
    pa, pb = shapely.Polygon(a[:, :2]), shapely.Polygon(b[:, :2])
    if pa.area <= 1e-12 or pb.area <= 1e-12:
        return None
    overlap = pa.intersection(pb)
    if overlap.area <= 1e-12:
        return None
    xy = shapely.get_coordinates(overlap)
    dz = plane_height(a, xy)-plane_height(b, xy)
    return {'projected_area_m2': float(overlap.area), 'minimum_first_minus_second_m': float(dz.min()),
            'maximum_first_minus_second_m': float(dz.max()), 'vertices_xy': xy.tolist()}


def road_prism_conflicts(soil, road, clearance=3., below_tolerance=.05):
    """Finite 3D traffic-prism screen, linear extrema over actual XY polygons.

    Vertical clearance is a declared engineering envelope, not a measured car
    dimension. Unlike vertex-only screens this catches crossings in interiors.
    Original road facets retain independent sheets and exact finite supports.
    """
    soil = _facets(soil)
    if not np.isfinite(clearance) or clearance <= 0 or not np.isfinite(below_tolerance) or below_tolerance < 0:
        raise ValueError('Finite valid traffic prism dimensions required')
    found = []
    for i, face in enumerate(soil):
        candidates = road.bounds_candidates(np.array([face.min(0), face.max(0)]))
        for j in candidates:
            rel = finite_height_overlap(face, road.tri[j])
            if rel and rel['minimum_first_minus_second_m'] < clearance and rel['maximum_first_minus_second_m'] > -below_tolerance:
                found.append({'generated_local_face': i, 'road_face': int(j), **rel})
    return found


def foundation_soil_joint(solid, soil, solid_report, road_index=None,
                          role_evidence=None, tolerance=1e-5):
    """Qualify soil entering a barrier foundation without swallowing its cap.

    This is an explicit generated-design policy for a geometrically verified
    vertical barrier, not retrospective source-soil equivalence. Actual upper
    faces must stay exposed everywhere in the finite affected footprint. Soil
    is required to meet the lower/side shell, not cover an elevated slab. No
    positive-area contact with the actual upper support cap is waived.
    """
    solid, soil = _facets(solid), _facets(soil)
    if not np.isfinite(tolerance) or tolerance <= 0:
        raise ValueError('Finite positive tolerance required')
    if solid_report.get('triangle_sha256') != facet_digest(solid):
        raise ValueError('Topology report does not bind supplied source facets')
    if not solid_report.get('qualified'):
        return {'qualified': False, 'disposition': 'Unqualified actual source solid', 'native': 'Unknown'}
    if not role_evidence or role_evidence.get('role') != 'vertical_barrier':
        return {'qualified': False, 'disposition': 'Missing source-qualified barrier function', 'native': 'Unknown'}
    if road_index is None:
        return {'qualified': False, 'disposition': 'Accessible-space clearance not established', 'native': 'Unknown'}
    n = np.cross(solid[:, 1]-solid[:, 0], solid[:, 2]-solid[:, 0])
    n = n/np.linalg.norm(n, axis=1)[:, None]*solid_report['outward_orientation_sign']
    tops = np.flatnonzero(n[:, 2] > 1e-8)
    bottoms = np.flatnonzero(n[:, 2] < -1e-8)
    top_overlaps, bottom_overlaps = [], []
    for i, face in enumerate(soil):
        for ids, out in ((tops, top_overlaps), (bottoms, bottom_overlaps)):
            for j in ids:
                rel = finite_height_overlap(solid[j], face)
                if rel:
                    out.append({'source_face': int(j), 'generated_local_face': i, **rel})
    minimum_cap = min((r['minimum_first_minus_second_m'] for r in top_overlaps), default=None)
    maximum_above_base = max((-r['minimum_first_minus_second_m'] for r in bottom_overlaps), default=None)
    prism = road_prism_conflicts(soil, road_index)
    qualified = bool(top_overlaps and bottom_overlaps and minimum_cap > tolerance
                     and maximum_above_base > -tolerance and not prism)
    return {'qualified': qualified,
            'disposition': ('Qualified generated soil/barrier-foundation joint' if qualified
                            else 'Exposed cap conflict, absent base contact or accessible-space conflict'),
            'minimum_exposed_cap_clearance_m': minimum_cap,
            'maximum_soil_above_lower_shell_m': maximum_above_base,
            'top_projected_overlap_area_m2': sum(r['projected_area_m2'] for r in top_overlaps),
            'actual_top_overlaps': top_overlaps, 'actual_bottom_overlaps': bottom_overlaps,
            'road_prism_conflicts': prism,
            'role_evidence': role_evidence,
            'source_soil_equivalence': 'Unknown; original soil absent at retained contact witnesses',
            'native': 'Unknown; no native contact, friction or solidity acceptance'}


def local_foundation_sheet_joint(source, soil, topology, road_index=None,
                                 role_evidence=None, tolerance=1e-5):
    """Finite cap/base patch proof, WITHOUT asserting a global source solid.

    Closed authored barriers may self-intersect at remote corners. A local soil
    patch can still be qualified through explicit, unambiguous upper/lower
    facets. The patch excludes every self-contact projection, has exactly one
    cap and one base at every interior XY, preserves a positive exposed cap,
    and clears the actual road prism. This is a local surface-function proof;
    generalized winding/inside tests on an invalid global solid are not used.
    """
    source, soil = _facets(source), _facets(soil)
    if not np.isfinite(tolerance) or tolerance <= 0:
        raise ValueError('Finite positive tolerance required')
    if topology.get('triangle_sha256') != facet_digest(source):
        raise ValueError('Topology report does not bind supplied source facets')
    if not role_evidence or role_evidence.get('role') != 'vertical_barrier':
        return {'qualified': False, 'disposition': 'Missing source-qualified barrier function'}
    if road_index is None:
        return {'qualified': False, 'disposition': 'Accessible-space clearance not established'}
    if (not topology.get('closed_edge_incidence') or not topology.get('consistent_edge_orientation')
            or topology.get('invalid_vertex_links') or topology.get('degenerate_faces')
            or topology.get('edge_components') != 1):
        return {'qualified': False, 'disposition': 'Invalid source surface topology; local extrusion role unavailable'}
    normal = np.cross(source[:, 1]-source[:, 0], source[:, 2]-source[:, 0])
    normal = normal/np.linalg.norm(normal, axis=1)[:, None]*topology['outward_orientation_sign']
    tops = np.flatnonzero(normal[:, 2] > 1e-8)
    bases = np.flatnonzero(normal[:, 2] < -1e-8)
    soil_footprint = shapely.union_all(shapely.polygons(soil[:, :, :2]))
    top_domain = shapely.union_all(shapely.polygons(source[tops, :, :2])).intersection(soil_footprint)
    base_domain = shapely.union_all(shapely.polygons(source[bases, :, :2])).intersection(soil_footprint)
    if top_domain.area <= tolerance**2:
        return {'qualified': False, 'disposition': 'Empty finite source cap/soil footprint'}
    unmatched = float(top_domain.symmetric_difference(base_domain).area)
    bad_projections = []
    for witness in topology['self_intersections']:
        pts = np.unique(np.asarray(witness['witnesses'])[:, :2], axis=0)
        if witness.get('classification') == 'coplanar positive-area overlap':
            ia, ib = witness['faces']
            feature = shapely.Polygon(source[ia, :, :2]).intersection(shapely.Polygon(source[ib, :, :2]))
            # Vertical coplanar intersections may have zero projected area,
            # but their full projected contact segment is still forbidden.
            if feature.is_empty or feature.area <= tolerance**2:
                if len(pts) == 1:
                    feature = shapely.Point(pts[0])
                elif len(pts) >= 2:
                    a, b = max(itertools.combinations(pts, 2), key=lambda pair: np.linalg.norm(pair[1]-pair[0]))
                    feature = shapely.LineString([a, b])
                else:
                    bad_projections.append(witness); continue
        elif len(pts) == 1:
            feature = shapely.Point(pts[0])
        elif len(pts) >= 2:
            # Noncoplanar self contacts are segments; no solid hull is inferred.
            a, b = max(itertools.combinations(pts, 2), key=lambda pair: np.linalg.norm(pair[1]-pair[0]))
            feature = shapely.LineString([a, b])
        else:
            bad_projections.append(witness); continue
        if top_domain.distance(feature) <= tolerance:
            bad_projections.append(witness)
    overlap_caps = []
    for kind, ids in [('upper', tops), ('lower', bases)]:
        for a, b in itertools.combinations(ids, 2):
            shared = shapely.Polygon(source[a, :, :2]).intersection(shapely.Polygon(source[b, :, :2])).intersection(top_domain)
            if shared.area > tolerance**2:
                overlap_caps.append({'kind': kind, 'faces': [int(a), int(b)], 'area_m2': float(shared.area)})
    top_checks, base_checks, thickness = [], [], []
    for i, face in enumerate(soil):
        for ids, out in [(tops, top_checks), (bases, base_checks)]:
            for j in ids:
                rel = finite_height_overlap(source[j], face)
                if rel:
                    out.append({'source_face': int(j), 'generated_local_face': i, **rel})
    for top in tops:
        for base in bases:
            cell = shapely.Polygon(source[top, :, :2]).intersection(shapely.Polygon(source[base, :, :2])).intersection(top_domain)
            if cell.area > tolerance**2:
                xy = shapely.get_coordinates(cell)
                dz = plane_height(source[top], xy)-plane_height(source[base], xy)
                thickness.append({'top': int(top), 'base': int(base), 'area_m2': float(cell.area),
                                  'minimum_thickness_m': float(dz.min()), 'maximum_thickness_m': float(dz.max())})
    clearance = min((r['minimum_first_minus_second_m'] for r in top_checks), default=None)
    above_base = max((-r['minimum_first_minus_second_m'] for r in base_checks), default=None)
    prism = road_prism_conflicts(soil, road_index)
    qualified = bool(unmatched <= tolerance**2 and not bad_projections and not overlap_caps
                     and thickness and min(r['minimum_thickness_m'] for r in thickness) > tolerance
                     and clearance is not None and clearance > tolerance
                     and above_base is not None and above_base >= -tolerance and not prism)
    return {'qualified': qualified,
            'disposition': ('Qualified finite generated soil/barrier-foundation joint'
                            if qualified else 'Local source cap/base/soil interface remains unqualified'),
            'proof_kind': 'Finite oriented surface patch; NO global solid containment',
            'global_source_solid_qualified': topology['qualified'],
            'remote_source_self_contact_pairs': len(topology['self_intersections']),
            'self_contact_projections_in_affected_patch': bad_projections,
            'local_overlapping_caps': overlap_caps,
            'unmatched_cap_base_footprint_m2': unmatched,
            'affected_projected_area_m2': float(top_domain.area),
            'minimum_exposed_cap_clearance_m': clearance,
            'maximum_generated_soil_above_lower_shell_m': above_base,
            'actual_upper_checks': top_checks, 'actual_lower_checks': base_checks,
            'actual_cap_base_thickness': thickness,
            'road_prism_conflicts': prism, 'role_evidence': role_evidence,
            'source_soil_equivalence': 'Unknown; original soil absent at retained contact witnesses',
            'off_road_access': 'Actual exposed barrier cap remains above soil; no new collider or scenery is introduced',
            'native_physical_behavior': 'Unknown; finite geometry policy is not native collision acceptance'}


def classify_open_contact(source_face, generated_face, source_reference=None, tolerance=1e-5):
    """Open authored support may not be exempted by a neighboring closed solid."""
    if not np.isfinite(tolerance) or tolerance <= 0:
        raise ValueError('Finite positive tolerance required')
    _facets([source_face]); _facets([generated_face])
    detail = classify_contact(source_face, generated_face)
    overlap = finite_height_overlap(generated_face, source_face)
    if detail['classification'] == 'coplanar positive-area overlap':
        label = 'Duplicated supporting surface; exact source-owned area disposition required'
    elif overlap and overlap['minimum_first_minus_second_m'] < -tolerance and overlap['maximum_first_minus_second_m'] > tolerance:
        label = 'Exposed open support crossing; generated soil changes sides of source support'
    else:
        label = 'Unqualified open-source contact; physical role or finite interface required'
    return {'disposition': label, 'qualified': False, 'contact': detail,
            'finite_projected_overlap': overlap, 'source_reference': source_reference,
            'generated_correction_required': True}


def retained_road_index(sources):
    """Retained source-qualified original road meshes + frozen physical link.

    Source aliases select known roads; actual finite transformed triangles are
    the collision/envelope authority, never the name or world AABB alone.
    """
    ledger = load(DATA/'p40/context01/source_boundary_ledger.json')
    selected = [r for r in ledger if any(re.search(r'_road[a-z]?_', Path(n).name, re.I)
                                           for n in r['source_names'])]
    parts = [sources.get(r['id'])['triangles'] for r in selected]
    road_path = DATA/'p33/engineering03/haruna_akagi_3_7500_3301/geometry.npz'
    with np.load(road_path) as road:
        parts.append(road['vertices'][road['triangles']])
    all_tri = np.concatenate(parts)
    return TerrainIndex(all_tri.reshape(-1, 3), np.arange(len(all_tri)*3).reshape(-1, 3)), {
        'original_road_consumers': [r['id'] for r in selected],
        'frozen_road_geometry': str(road_path), 'frozen_road_sha256': sha(road_path),
        'actual_road_triangles': len(all_tri), 'traffic_height_design_m': 3.,
        'limitation': 'Actual retained road surfaces; not every off-road pedestrian or scenery-access space'}


def build(output, geometry=None, contacts_path=None):
    output = Path(output)
    if output.exists():
        raise ValueError('Fresh infrastructure evidence directory required')
    geometry = Path(geometry or DATA/'p40r3/source_collision_owner01/geometry.npz')
    contacts_path = Path(contacts_path or DATA/'p40r3/source_collision_owner01/contacts.json')
    evidence = load(contacts_path)
    receipt_path = contacts_path.parent/'review.json'
    if not receipt_path.exists() or load(receipt_path).get('output_geometry_sha256') != sha(geometry):
        raise ValueError('Retained contact face ordinals require the exact reviewed geometry; requery changed geometry first')
    rows = [r for r in evidence['pairs'] if r['kind'] == 'original_scene'
            and r['generated_collision_enabled'] and r['attribution'] == 'Unresolved new contact extent']
    with np.load(geometry) as a:
        v, t = a['vertices'], a['triangles']
        collision = a['collision_enabled'] if 'collision_enabled' in a.files else np.ones(len(t), bool)
    sources = SourceCache()
    try:
        road, road_manifest = retained_road_index(sources)
        components, dispositions = [], []
        for consumer in sorted({r['consumer'] for r in rows}):
            src = sources.get(consumer); relevant = [r for r in rows if r['consumer'] == consumer]
            labels = edge_components(src['triangles'])
            for label in sorted({int(labels[r['source_facet']]) for r in relevant}):
                ids = np.flatnonzero(labels == label)
                local_rows = [r for r in relevant if labels[r['source_facet']] == label]
                solid = src['triangles'][ids]
                # Topological precondition precedes potentially expensive solid reasoning.
                q = qualify_solid(solid)
                gen_ids = sorted({r['generated_face'] for r in local_rows})
                if any(not collision[i] for i in gen_ids):
                    raise ValueError('Retained physical-contact ledger disagrees with actual collision flags')
                part = next(p for p in src['metadata']['geometry_parts'] if p['first_triangle'] <= ids[0] < p['first_triangle']+p['count'])
                role = None
                if consumer == 'p24_akina_2ad2b3a425b128266a0d' and label in (13100, 13160):
                    role = {'role': 'vertical_barrier', 'consumer': consumer,
                            'source_component_first_facet': label,
                            'source_colmesh_node': part['node_path'],
                            'basis': 'Retained exact thin closed vertical 2m-depth authored barrier components, independently identified in source_floor_components01; actual shell qualified here'}
                decision = local_foundation_sheet_joint(solid, v[t[gen_ids]], q, road, role) if role else {
                    'qualified': False, 'disposition': 'No source-qualified foundation role; open support or other infrastructure needs explicit finite interface'}
                component_id = consumer+':component:'+str(label)
                comp = {'id': component_id, 'consumer': consumer, 'source_component': label,
                        'source_facets': ids.tolist(), 'generated_faces': gen_ids,
                        'contact_pair_count': len(local_rows), 'source_shape': src['shape'],
                        'source_collisionType': src['record'].get('collisionType', '<omitted>'),
                        'source_render_enabled': src['record'].get('isRenderEnabled', '<omitted>'),
                        'topology': q, 'physical_disposition': decision}
                components.append(comp)
                for r in local_rows:
                    open_decision = None if decision['qualified'] else classify_open_contact(
                        src['triangles'][r['source_facet']], v[t[r['generated_face']]],
                        {'consumer': consumer, 'source_facet': r['source_facet']})
                    dispositions.append({'consumer': consumer, 'source_facet': r['source_facet'],
                        'generated_face': r['generated_face'], 'component_id': component_id,
                        'retained_attribution': r['attribution'], 'qualified': decision['qualified'],
                        'disposition': decision['disposition'] if decision['qualified'] else open_decision['disposition'],
                        'finite_contact_evidence': open_decision,
                        'source_and_generated_geometry_changed': False})
        output.mkdir(parents=True)
        save(output/'components.json', components)
        save(output/'contacts.json', dispositions)
        result = {'schema': 'nsjt-p40r4-infrastructure-ownership/1',
                  'input_geometry': str(geometry), 'input_geometry_sha256': sha(geometry),
                  'retained_contacts': str(contacts_path), 'retained_contacts_sha256': sha(contacts_path),
                  'source_baseline_sha256': BASE_SHA, 'source_baseline_current_sha256': sha(BASE),
                  'tool_sha256': sha(Path(__file__)),
                  'source_contact_review_sha256': sha(receipt_path),
                  'source_contacts_accounted': len(dispositions),
                  'physical_component_count': len(components),
                  'qualified_contact_pairs': sum(r['qualified'] for r in dispositions),
                  'disposition_counts': dict(collections.Counter(r['disposition'] for r in dispositions)),
                  'unresolved_components': [r['id'] for r in components if not r['physical_disposition']['qualified']],
                  'road_envelope': road_manifest, 'source_geometry_changed': False,
                  'generated_geometry_changed': False, 'native_contact': 'Unknown',
                  'readiness': 'Blocked' if any(not r['qualified'] for r in dispositions) else 'Bounded finite infrastructure policy qualified'}
        save(output/'review.json', result)
        return result
    finally:
        sources.close()


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--geometry', type=Path)
    p.add_argument('--contacts', type=Path)
    args = p.parse_args()
    print(build(args.output, args.geometry, args.contacts))
