"""Bounded local ordinary-terrain refinement; no global mesh rebuild.

Only declared local domains are evaluated/changed. Interfaces and other sheets
retain their exact height. No failed facet is assigned a new semantic role.
"""
import numpy as np
from p40r_terrain import split_edges


def local_screen(vertices, triangles, active, field, tolerance):
    ids = np.flatnonzero(active)
    if not len(ids):
        return np.zeros(len(triangles)), {'facets': 0, 'sampled_failures': 0,
                'maximum_error_m': None, 'tolerance_m': tolerance}
    q = vertices[triangles[ids]]
    xy = np.concatenate((q[:, [0, 1], :2].mean(1), q[:, [1, 2], :2].mean(1),
                         q[:, [2, 0], :2].mean(1), q[:, :, :2].mean(1)))
    z = np.concatenate((q[:, [0, 1], 2].mean(1), q[:, [1, 2], 2].mean(1),
                        q[:, [2, 0], 2].mean(1), q[:, :, 2].mean(1)))
    target = np.asarray(field(xy), float)
    if target.shape != z.shape or not np.isfinite(target).all():
        raise ValueError('Finite one-to-one design reference required')
    error = abs(target-z)
    ratio = np.zeros(len(triangles))
    if len(ids):
        ratio[ids] = (error/tolerance).reshape(4, -1).max(0)
    return ratio, {'facets': len(ids), 'sampled_failures': int((error > tolerance).sum()),
                   'maximum_error_m': float(error.max(initial=0)), 'tolerance_m': tolerance}


def refine_local(vertices, triangles, roles, domains, field, *, tolerance=2.,
                 maximum_passes=8, maximum_added_triangles=256, maximum_triangles=600000,
                 ordinary_slope_mask=None):
    """Conforming edge splits in explicit XY rectangles; old vertices unchanged.

    domains are [xmin,ymin,xmax,ymax]. Cross-boundary/other-role edge midpoints
    use the old linear surface and cannot adopt a different design-field height.
    Outside acceptance stays unverified by this local operation.
    """
    v = np.asarray(vertices, float).copy()
    t = np.asarray(triangles, int).copy()
    r = np.asarray(roles).copy()
    if v.ndim != 2 or v.shape[1] != 3 or not np.isfinite(v).all() or t.ndim != 2 or t.shape[1] != 3:
        raise ValueError('Finite Nx3 vertices and Mx3 facets required')
    if len(r) != len(t) or np.any(t < 0) or np.any(t >= len(v)):
        raise ValueError('Valid per-facet roles and vertex references required')
    if maximum_passes < 0 or maximum_added_triangles < 0:
        raise ValueError('Nonnegative local construction budget required')
    initial_triangles = t.copy()
    slope_mask = np.ones(len(t),bool) if ordinary_slope_mask is None else np.asarray(ordinary_slope_mask,bool)
    if slope_mask.shape != (len(t),):
        raise ValueError('One declared ordinary slope-domain flag per input facet required')
    origin = np.arange(len(t)); initial = len(t); original_vertices = v.copy()
    domains = np.asarray(domains, float).reshape(-1, 4)
    if not len(domains) or not np.isfinite(domains).all() or np.any(domains[:, 2:] <= domains[:, :2]) or not np.isfinite(tolerance) or tolerance <= 0:
        raise ValueError('Explicit nonempty local domains and positive tolerance required')
    history = []
    for iteration in range(maximum_passes+1):
        q = v[t, :2]
        active = np.zeros(len(t), bool)
        for d in domains:
            active |= np.all((q >= d[:2]) & (q <= d[2:]), axis=(1, 2))
        active &= r == 0
        ratio, report = local_screen(v, t, active, field, tolerance)
        report.update(iteration=iteration, triangles=len(t)); history.append(report)
        if not report['facets'] or not np.any(ratio > 1) or iteration == maximum_passes:
            break
        bad = t[ratio > 1]
        e = np.stack((bad[:, [0, 1]], bad[:, [1, 2]], bad[:, [2, 0]]), axis=1)
        length = np.linalg.norm(v[e[:, :, 1], :2]-v[e[:, :, 0], :2], axis=2)
        marked = {tuple(sorted(map(int, x))) for x in e[np.arange(len(bad)), length.argmax(1)]}
        all_edges = np.sort(np.stack((t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]), axis=1).reshape(-1, 2), axis=1)
        unique, counts = np.unique(all_edges, axis=0, return_counts=True)
        locked = {tuple(e) for e in unique[counts == 1]}
        for f in t[~active]:
            locked.update(tuple(sorted(map(int, e))) for e in (f[[0, 1]], f[[1, 2]], f[[2, 0]]))
        predicted = len(t)+sum(tuple(e) in marked for e in all_edges)
        if predicted > maximum_triangles or predicted-initial > maximum_added_triangles:
            report['stop_reason'] = 'Declared local/global triangle budget exceeded'; break
        xy, newt, parent = split_edges(v[:, :2], t, np.arange(len(t)), marked)
        ordered = sorted(marked)
        z = np.asarray([(v[a, 2]+v[b, 2])*.5 for a, b in ordered])
        free = np.asarray([e not in locked for e in ordered])
        if free.any():
            z[free] = field(xy[len(v):][free])
        v = np.r_[v, np.c_[xy[len(v):], z]]
        t = newt; r = r[parent]; origin = origin[parent]
        report.update(split_edges=len(marked), locked_splits=int((~free).sum()))
    assert np.array_equal(v[:len(original_vertices)], original_vertices)
    def slopes(q):
        n = np.cross(q[:,1]-q[:,0], q[:,2]-q[:,0])
        if np.any(np.linalg.norm(n,axis=1) <= 1e-12):
            raise ValueError('Local refinement produced a degenerate facet')
        return np.degrees(np.arctan2(np.linalg.norm(n[:,:2],axis=1), abs(n[:,2])))
    final_slopes = slopes(v[t])
    prior_slopes = slopes(original_vertices[initial_triangles])[origin]
    increased = (final_slopes > 45.) & (final_slopes > prior_slopes+1e-7)
    new_steep = increased & slope_mask[origin]
    passed = history[-1]['facets'] > 0 and history[-1]['sampled_failures'] == 0 and not new_steep.any()
    return dict(vertices=v, triangles=t, roles=r, input_triangle=origin), {
        'schema': 'nsjt-p40r3-local-ordinary-refinement/1', 'domains_xy': domains.tolist(),
        'history': history, 'added_triangles': len(t)-initial, 'old_vertices_unchanged': True,
        'semantic_roles_changed': False, 'local_accuracy_gate': 'Passed' if passed else 'Blocked',
        'new_ordinary_slope_screen_violations': int(new_steep.sum()),
        'inherited_distant_visual_steepened_faces': int((increased & ~slope_mask[origin]).sum()),
        'outside_domain_accuracy': 'Not established by this local operation',
        'source_clearance': 'Requires actual composed geometry recheck', 'native_acceptance': 'Unknown'}


def run(config_path, output):
    """Reproduce only declared far ordinary patches from retained local data."""
    import time
    from pathlib import Path
    from p40_context import load, save, sha
    from p40r_visibility import verified_context, reconstructed_field
    cfg = load(config_path); output = Path(output)
    if output.exists():
        raise ValueError('Fresh local-refinement output required')
    a = np.load(cfg['starting_geometry']); ctx = verified_context(cfg['context'])
    ownership = load(cfg['starting_ownership'])
    # This policy predates this refinement. Select WHOLE preexisting distant
    # chunks, never failed faces: they already had no physical collision and
    # lie >500m from the frozen connector. Their 2m visual reference still applies.
    distant = {c['owner'] for c in ownership['chunks'] if c['collisionType']=='None'
               and c.get('distance_from_road_m',0.)>500.}
    slope_mask = ~np.isin(a['owners'], list(distant))
    field, dem, replay = reconstructed_field(ctx, load(ctx['candidate_path'])['frames'],
            cfg['reference_terrain'], cfg['reference_code_receipt'])
    start = time.perf_counter()
    try:
        def reference(xy):
            q = field(xy)
            if np.any(q['tolerance_m'] < cfg['local_tolerance_m']):
                raise ValueError('Local domain intersects stricter accuracy band')
            return q['z']
        result, report = refine_local(a['vertices'], a['triangles'], a['roles'],
                cfg['ordinary_local_domains_xy'], reference, tolerance=cfg['local_tolerance_m'],
                maximum_passes=cfg['maximum_local_passes'],
                maximum_added_triangles=cfg['maximum_local_added_triangles'], ordinary_slope_mask=slope_mask)
    finally:
        dem.close()
    parent = result.pop('input_triangle')
    arrays = {k:a[k][parent] if k in ('owners','parent_triangle') else result[k] for k in a.files}
    output.mkdir(parents=True)
    np.savez_compressed(output/'geometry.npz', **arrays, input_triangle=parent)
    report.update(input_geometry_sha256=sha(cfg['starting_geometry']),
            output_geometry_sha256=sha(output/'geometry.npz'), reference=replay,
            elapsed_seconds=time.perf_counter()-start,
            input_hashes={str(p):sha(p) for p in (config_path, cfg['starting_geometry'], cfg['starting_ownership'], __file__)},
            semantic_policy='Complete inherited collision-None chunks >500m from connector retain distant-visual policy; no new collision removal, no failed-face relabel',
            visual_slope_native_acceptance='Unknown; does not provide physical support')
    save(output/'report.json', report)
    return report


if __name__ == '__main__':
    import argparse, json
    p = argparse.ArgumentParser(); p.add_argument('--config', required=True); p.add_argument('--output', required=True)
    a = p.parse_args(); r = run(a.config, a.output)
    print(json.dumps({k:r[k] for k in ('local_accuracy_gate','added_triangles','new_ordinary_slope_screen_violations')}))
