"""Explicit generated construction roles and branch-qualified soil sampling.

A role is a contract, not evidence that a failed ordinary facet is acceptable.
Only serialized facets are sampled. Distinct heights without an explicit sheet
selection remain ambiguous; an uppermost-height heuristic is not used.
"""
import numpy as np
import shapely

ROLES = {
    'ordinary_terrain': {'soil': True, 'maximum_slope_degrees': 45., 'construction': 'scalar design field'},
    'roadside_soil': {'soil': True, 'maximum_slope_degrees': 45., 'construction': 'road/source-qualified embankment'},
    'agriculture': {'soil': True, 'maximum_slope_degrees': 45., 'construction': 'qualified soil plus parcel-specific slope limit'},
    'rocky_boundary': {'soil': False, 'maximum_slope_degrees': None, 'construction': 'source-supported finite 3D boundary'},
    'source_owned': {'soil': False, 'maximum_slope_degrees': None, 'construction': 'immutable original finite facets'},
    'lower_transition': {'soil': True, 'maximum_slope_degrees': 45., 'construction': 'explicit lower sheet controls'},
    'upper_transition': {'soil': True, 'maximum_slope_degrees': 45., 'construction': 'explicit upper sheet controls'},
    'distant_visual': {'soil': False, 'maximum_slope_degrees': None, 'construction': 'inherited inaccessible visual coverage; reference error and native appearance remain separate gates'},
}


def construction_contract(role, *, source_facets=(), physical_policy=None,
                          boundary_review=None, clearance_review=None):
    """Describe required qualification; never turn a label into a Passed gate."""
    if role not in ROLES:
        raise ValueError('Unknown construction role')
    if physical_policy not in ('generated_collision', 'source_collision', 'render_only'):
        raise ValueError('Explicit physical ownership required')
    if role in ('rocky_boundary', 'source_owned', 'lower_transition', 'upper_transition') and not source_facets:
        raise ValueError('Three-dimensional source roles require source-qualified finite facets')
    if role == 'distant_visual' and physical_policy != 'render_only':
        raise ValueError('Distant visual role cannot supply physical support')
    return dict(ROLES[role], role=role, source_facets=list(source_facets),
                physical_policy=physical_policy, boundary_review=boundary_review,
                clearance_review=clearance_review, qualification='Unknown until independent geometric review',
                preserves_ordinary_slope_screen=True)


class BranchSoilSampler:
    """Piecewise-linear upward soil facets with explicit branch identities.

    Coplanar adjacent triangles on one sheet are harmless multiplicity. Different
    heights at one XY are not. A requested missing sheet remains missing even if
    another sheet exists there. No source geometry or semantic role is inferred.
    """
    def __init__(self, vertices, triangles, sheets, soil_mask=None, height_tolerance=1e-6):
        self.v = np.asarray(vertices, float)
        self.t = np.asarray(triangles, int)
        self.sheets = np.asarray(sheets)
        if self.v.ndim != 2 or self.v.shape[1] != 3 or self.t.ndim != 2 or self.t.shape[1] != 3:
            raise ValueError('Nx3 vertices and Mx3 triangles required')
        if not np.isfinite(self.v).all() or len(self.sheets) != len(self.t):
            raise ValueError('Finite facets and one sheet identity per facet required')
        if np.any(self.t < 0) or np.any(self.t >= len(self.v)):
            raise ValueError('Facet references missing vertex')
        q = self.v[self.t]
        normal = np.cross(q[:, 1]-q[:, 0], q[:, 2]-q[:, 0])
        length = np.linalg.norm(normal, axis=1)
        if np.any(length <= 1e-12):
            raise ValueError('Degenerate facet')
        self.normal = normal/length[:, None]
        soil = np.ones(len(self.t), bool) if soil_mask is None else np.asarray(soil_mask, bool)
        if soil.shape != (len(self.t),) or not np.isfinite(height_tolerance) or height_tolerance <= 0:
            raise ValueError('Valid soil mask and positive tolerance required')
        self.ids = np.flatnonzero(soil & (self.normal[:, 2] > 1e-6))
        self.tree = shapely.STRtree(shapely.polygons(q[self.ids, :, :2]))
        self.tolerance = height_tolerance

    def sample(self, xy, sheet_ids=None):
        xy = np.asarray(xy, float).reshape(-1, 2)
        if not np.isfinite(xy).all():
            raise ValueError('Finite XY queries required')
        if sheet_ids is not None and len(sheet_ids) != len(xy):
            raise ValueError('One explicit sheet identity per query required')
        count = np.zeros(len(xy), int)
        z = np.full(len(xy), np.nan)
        normal = np.full((len(xy), 3), np.nan)
        facet = np.full(len(xy), -1, int)
        ambiguous = np.zeros(len(xy), bool)
        pairs = self.tree.query(shapely.points(xy), predicate='intersects')
        buckets = {}
        for qi, local in pairs.T:
            ti = int(self.ids[local])
            if sheet_ids is not None and self.sheets[ti] != sheet_ids[qi]:
                continue
            tri = self.v[self.t[ti]]
            uv = np.linalg.solve((tri[1:, :2]-tri[0, :2]).T, xy[qi]-tri[0, :2])
            height = float(tri[0, 2] + uv @ (tri[1:, 2]-tri[0, 2]))
            buckets.setdefault(int(qi), []).append((ti, height))
        for qi, rows in buckets.items():
            rows.sort()
            count[qi] = len(rows)
            heights = [r[1] for r in rows]
            # Even within an explicitly requested sheet, a multivalued fold is
            # not a legitimate scalar-soil answer. It requires another branch.
            if max(heights)-min(heights) > self.tolerance:
                ambiguous[qi] = True
                continue
            ti, height = rows[0]
            z[qi] = height
            normal[qi] = self.normal[ti]
            facet[qi] = ti
        return {'valid': np.isfinite(z), 'z': z, 'normal': normal,
                'triangle_id': facet, 'candidate_count': count, 'ambiguous': ambiguous}
