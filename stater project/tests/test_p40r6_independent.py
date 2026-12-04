"""Independent adversarial finite-interface and root-function regressions.

These fixtures describe physical counterexamples without construction receipts
or expected facet counts. Actual R6 artifacts are reviewed separately on D:.
"""
import sys
import unittest
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from p40r5_verify import boundary_support
from p40r5_infrastructure import finite_cap_rows
from p40r4_roots import qualify_planted_node
from p40r6_composition import compose_generated
from p40r6_joint import standing_crease


def rectangle(x0, x1, y0=-2., y1=2., z=0.):
    v = np.array([[x0, y0, z], [x1, y0, z],
                  [x1, y1, z], [x0, y1, z]], float)
    return v[np.array([[0, 1, 2], [0, 2, 3]])]


def collision_box():
    v = np.array([[-.5, -.5, -1], [.5, -.5, -1], [.5, .5, -1], [-.5, .5, -1],
                  [-.5, -.5, 3], [.5, -.5, 3], [.5, .5, 3], [-.5, .5, 3]])
    return v[np.array([[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7],
                       [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5],
                       [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]])]


class IndependentFiniteInterfaces(unittest.TestCase):
    def support(self, triangles, enabled=None):
        # A required edge runs through the finite supporting triangles. Its
        # endpoints are deliberately separate indexed vertices.
        q = np.asarray(triangles, float)
        v = np.r_[np.array([[0, 0, 0], [1, 0, 0]]), q.reshape(-1, 3)]
        t = 2 + np.arange(q.size // 3).reshape(-1, 3)
        a = {'vertices': v, 'triangles': t,
             'collision_enabled': np.ones(len(t), bool) if enabled is None else enabled}
        return boundary_support(a, [[0, 1]])[0]

    def test_supported_endpoints_do_not_hide_an_unsupported_edge_interior(self):
        q = np.r_[rectangle(-1, .2), rectangle(.8, 2)]
        r = self.support(q)
        self.assertEqual(len(r['coverage']), 2)
        self.assertAlmostEqual(r['coverage'][0][1], .2, delta=2e-7)
        self.assertAlmostEqual(r['coverage'][1][0], .8, delta=2e-7)
        self.assertIn('Incomplete', r['status'])

    def test_disabled_middle_support_cannot_close_a_finite_boundary(self):
        q = np.r_[rectangle(-1, .2), rectangle(.2, .8), rectangle(.8, 2)]
        active = np.array([True, True, False, False, True, True])
        r = self.support(q, active)
        self.assertEqual(len(r['coverage']), 2)
        self.assertIn('Incomplete', r['status'])
        self.assertEqual(self.support(q)['coverage'], [[0., 1.]])

    def test_coplanar_infinite_plane_is_not_a_finite_support(self):
        r = self.support(rectangle(2, 3))
        self.assertEqual(r['coverage'], [])
        self.assertIn('Incomplete', r['status'])

    def test_full_geometric_support_does_not_assert_shared_index_topology(self):
        r = self.support(rectangle(-1, 2))
        self.assertEqual(r['coverage'], [[0., 1.]])
        self.assertIn('indexing not established', r['status'])

    def test_finite_cap_extremum_can_fail_while_all_generated_vertices_are_outside_source(self):
        v = np.array([[0, 0, 1000], [10, 0, 1001], [0, 10, 1000]], float)
        f = np.array([[0, 1, 2]])
        source = np.array([[[1, 1, 1000.15], [2, 1, 1000.15], [1, 2, 1000.15]]])
        matrix, cap, witnesses = finite_cap_rows(v, f, source)
        self.assertTrue(witnesses)
        residual = matrix @ v[:, 2] - cap
        self.assertAlmostEqual(float(residual.max()), .05, places=10)
        # The maximum is at the finite clipped corner x=2, not either
        # triangle centroid and not an extrapolation to a generated corner.
        self.assertTrue(any(np.allclose(w['xy'], [2, 1]) for w in witnesses))
        for w in witnesses:
            self.assertTrue(shapely.Polygon(source[0, :, :2]).covers(shapely.Point(w['xy'])))
        reverse, reverse_cap, _ = finite_cap_rows(v, f[:, ::-1], source[:, ::-1])
        self.assertAlmostEqual(float((reverse @ v[:, 2] - reverse_cap).max()), .05, places=10)


class IndependentJointRootFunction(unittest.TestCase):
    def qualify(self, generated, source=None):
        return qualify_planted_node(collision_box(),
            rectangle(0, 2) if source is None else source, generated,
            branch_id='finite-original-soil', protected_access=shapely.box(10, 10, 20, 20))

    def test_releasing_generated_soil_can_preserve_shared_planted_interface(self):
        generated = rectangle(-2, 0)
        generated[:, :, 2] = .0003 * generated[:, :, 0]
        r = self.qualify(generated)
        self.assertEqual(r['status'], 'Passed', r['reasons'])
        self.assertTrue(r['combined_planted_contour']['qualified'])
        self.assertLess(r['bottom_minus_soil_range_m'][1], -.99)
        self.assertGreater(r['top_minus_soil_range_m'][0], 2.99)

    def test_independent_submillimetre_side_lowering_still_breaks_root_function(self):
        generated = rectangle(-2, 0, z=-.00015)
        r = self.qualify(generated)
        self.assertEqual(r['status'], 'Blocked')
        self.assertGreater(r['maximum_soil_overlap_height_delta_m'], .000149)
        self.assertFalse(r['combined_planted_contour']['qualified'])


class IndependentCompositionAndCreases(unittest.TestCase):
    def base(self):
        return {'vertices': np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], float),
                'triangles': np.array([[0, 1, 2]]), 'owners': np.array([0]),
                'roles': np.array([0]), 'parent_triangle': np.array([0]),
                'collision_enabled': np.array([True])}

    def test_duplicate_identity_cannot_hide_external_deformation_of_new_face(self):
        base = self.base()
        a = {k: v.copy() for k, v in base.items()}
        a['vertices'] = np.r_[a['vertices'], [[1, 1, 0]]]
        a['triangles'] = np.r_[a['triangles'], [[0, 3, 2]]]
        for key in ('owners', 'roles', 'parent_triangle', 'collision_enabled'):
            a[key] = np.r_[a[key], a[key]]
        b = {k: v.copy() for k, v in base.items()}
        b['vertices'][0, 2] = .1
        for names in (('A', 'B'), ('same', 'same')):
            with self.assertRaises(ValueError):
                compose_generated(base, [(names[0], a), (names[1], b)])
        np.testing.assert_array_equal(a['vertices'][0], [0, 0, 0])

    def test_retained_lineage_cannot_be_silently_discarded(self):
        base = self.base()
        branch = {k: v.copy() for k, v in base.items()}
        branch['parent_triangle'][0] = 999
        with self.assertRaises(ValueError):
            compose_generated(base, [('changed_lineage', branch)])

    def test_shared_source_corner_requires_both_finite_incident_faces(self):
        source = np.array([[[0, 0, 0], [1, 0, 1], [0, 0, 2]],
                           [[0, 0, 0], [0, 0, 2], [0, 1, 1]]], float)
        result = standing_crease(source, [0, 0, 1], [[.2, 0, 1], [0, .2, 1]])
        self.assertTrue(result['qualified'])
        self.assertEqual(result['buried_extent_m'], 1.)
        self.assertEqual(result['exposed_extent_m'], 1.)
        for neighbors in ([[.2, 0, 1], [0, 1.1, 1]], [[.2, 0, 1], [.3, 0, 1]]):
            self.assertFalse(standing_crease(source, [0, 0, 1], neighbors)['qualified'])
        self.assertFalse(standing_crease(source, [0, 0, 0],
            [[.1, 0, .1], [0, .1, .1]])['qualified'])


if __name__ == '__main__':
    unittest.main()
