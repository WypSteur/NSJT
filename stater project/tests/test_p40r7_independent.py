"""Independent adversaries for actual export precision and semantic nomination.

Float32 checks are conditional stress, not native BeamNG storage evidence.
Whole-domain nomination never establishes a terrain branch's physical height.
"""
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from p30_backend import NS
from p40_build import Compiler
from p40r7_domains import component_at, classify_source
from p40r7_fallback import cut_frontier, finite_frontier_support
from p40r7_joint import RoundoffPool, shared_arrangement, remesh_small_cells, edge_incidence


class CaptureCompiler(Compiler):
    def __init__(self):
        self.extra_vertices = self.extra_triangles = self.collision_triangles = 0

    def mesh(self, label, raw, material, position, collision, parent):
        self.raw, self.origin = raw, np.asarray(position)
        return raw


def positions(raw, label):
    root = ET.fromstring(raw)
    array = root.find(".//{%s}float_array[@id='%s-positions-array']" % (NS, label))
    return np.fromstring(array.text, sep=' ').reshape(-1, 3)


class IndependentBackendPrecision(unittest.TestCase):
    def test_float64_accepted_serializer_can_still_collapse_local_float32(self):
        # Both remote and tiny triangles are USED in one emitted partition.
        # The tiny double-area exceeds the real backend's 1e-10 guard.
        v = np.array([[0, 0, 0], [1e-7, 0, 0], [0, .002, 0],
                      [1000, 1000, 0], [1001, 1000, 0], [1000, 1001, 0]], float)
        v += [-7676, 2176, 675]
        f = np.array([[0, 1, 2], [3, 4, 5]])
        c = CaptureCompiler()
        c.triangles('precision_adversary', v, f, {'runtime_name': 'QA'}, 'Visible Mesh Final')
        actual = positions(c.raw, 'precision_adversary')
        np.testing.assert_array_equal(actual, v - c.origin)
        q = actual[f]
        self.assertGreater(np.linalg.norm(np.cross(q[0, 1] - q[0, 0], q[0, 2] - q[0, 0])), 1e-10)
        stressed = actual.astype(np.float32).astype(float)[f]
        self.assertEqual(np.linalg.norm(np.cross(stressed[0, 1] - stressed[0, 0],
                                                stressed[0, 2] - stressed[0, 0])), 0.)

    def test_real_compiler_uses_only_used_vertices_for_partition_origin(self):
        v = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [1e9, -1e9, 1e9]], float)
        c = CaptureCompiler()
        c.triangles('used_only', v, [[0, 1, 2]], {'runtime_name': 'QA'})
        np.testing.assert_array_equal(c.origin, v[:3].mean(0))
        self.assertEqual(len(positions(c.raw, 'used_only')), 3)

    def test_actual_backend_rejects_face_that_passes_old_local_1e_12_guard(self):
        v = np.array([[0, 0, 0], [1e-5, 0, 0], [0, 5e-6, 0]])
        twice_area = np.linalg.norm(np.cross(v[1] - v[0], v[2] - v[0]))
        self.assertGreater(twice_area, 1e-12)
        self.assertLess(twice_area, 1e-10)
        with self.assertRaisesRegex(ValueError, 'Degenerate output mesh'):
            CaptureCompiler().triangles('backend_guard', v, [[0, 1, 2]], {'runtime_name': 'QA'})


class IndependentSemanticNomination(unittest.TestCase):
    def test_whole_connected_component_is_not_clipped_to_witness_neighborhood(self):
        complete = shapely.union_all([shapely.box(0, 0, 10000, 2), shapely.box(9998, 0, 10000, 5000)])
        separate = shapely.box(-10, -10, -1, -1)
        result = component_at(shapely.union_all([complete, separate]), shapely.box(.1, .1, .2, .2))
        self.assertEqual(result.symmetric_difference(complete).area, 0.)
        self.assertEqual(result.bounds, complete.bounds)

    def test_required_holes_and_disconnected_unselected_components_survive(self):
        component = shapely.Polygon([(0, 0), (10, 0), (10, 10), (0, 10)],
                                    holes=[[(2, 2), (3, 2), (3, 3), (2, 3)]])
        result = component_at(shapely.union_all([component, shapely.box(20, 20, 30, 30)]),
                              shapely.box(.1, .1, .2, .2))
        self.assertEqual(len(result.interiors), 1)
        self.assertFalse(result.covers(shapely.Point(2.5, 2.5)))
        self.assertEqual(result.area, component.area)

    def test_raised_road_prop_and_disabled_ground_do_not_supply_soil_heights(self):
        active = {'isRenderEnabled': True, 'collisionType': 'Visible Mesh Final'}
        raised = classify_source(active, ['akina_roadother_a00.dae'])
        self.assertFalse(raised['physical_authority'])
        self.assertEqual(raised['semantic_role'], 'non_ground_obstacle')
        for flags in ({'isRenderEnabled': False, 'collisionType': 'None'},
                      {'isRenderEnabled': True, 'collisionType': 'None'}):
            ground = classify_source(flags, ['akina_ground_a00.dae'])
            self.assertFalse(ground['physical_authority'])


class IndependentFiniteFallback(unittest.TestCase):
    def test_equal_xy_separate_sheet_does_not_close_cut(self):
        v = np.array([[0, 0, 1], [1, 0, 1]], float)
        below = np.array([[[-1, -1, 0], [3, -1, 0], [-1, 3, 0]]], float)
        row = finite_frontier_support(v, [[0, 1]], [('lower_separate_sheet', below)])[0]
        self.assertFalse(row['supported'])
        self.assertEqual(row['coverage'], [])

    def test_supported_endpoints_do_not_prove_complete_finite_edge(self):
        v = np.array([[0, 0, 0], [1, 0, 0]], float)
        q = np.array([[[-.1, -.1, 0], [.2, -.1, 0], [-.1, .2, 0]],
                      [[.8, -.1, 0], [1.1, -.1, 0], [1.1, .2, 0]]])
        row = finite_frontier_support(v, [[0, 1]], [('endpoint_patches', q)])[0]
        self.assertFalse(row['supported'])
        self.assertEqual(len(row['coverage']), 2)

    def test_cut_frontier_uses_true_indexed_shared_boundary(self):
        # A geometric XY-coincidence with distinct IDs is not shared topology.
        f = np.array([[0, 1, 2], [1, 3, 2], [4, 5, 6]])
        np.testing.assert_array_equal(cut_frontier(f, [True, False, False]), [[1, 2]])


class IndependentSharedArrangement(unittest.TestCase):
    def test_numeric_identity_never_chains_new_points(self):
        p = RoundoffPool(np.array([[1000., 0, 0], [0., 0, 0]]))
        anchor = np.array([500., 500., 0])
        first = p.point(anchor)
        middle = p.point(anchor + [.75 * p.radius, 0, 0])
        last = p.point(anchor + [1.5 * p.radius, 0, 0])
        self.assertEqual(first, middle)
        self.assertNotEqual(first, last)

    def test_complete_link_also_applies_to_fixed_anchor_clusters(self):
        p = RoundoffPool(np.array([[1000., 0, 0], [0., 0, 0]]))
        original = np.array(p.points).copy()
        first = p.point(np.array([1000. + .75 * p.radius, 0, 0]))
        try:
            second = p.point(np.array([1000. - .75 * p.radius, 0, 0]))
        except ValueError:
            second = None  # Explicit numerical ambiguity rejection is safe.
        self.assertNotEqual(first, second)
        np.testing.assert_array_equal(np.array(p.points)[:2], original)

    def test_dangling_finite_contact_is_retained_or_explicitly_rejected(self):
        v = np.array([[0., 0, 0], [2., 0, 0], [0, 2., 0]])
        source = np.array([[[.5, .2, -1], [.5, .2, 1], [.5, .4, 0]]])
        try:
            p, f, _, locked, _ = shared_arrangement(
                {'vertices': v, 'triangles': np.array([[0, 1, 2]])}, [0], source)
        except ValueError:
            return  # A blocked finite complex must not silently claim coverage.
        for endpoint in [[.5, .2, 0], [.5, .4, 0]]:
            self.assertLess(np.linalg.norm(p[np.unique(f)] - endpoint, axis=1).min(), 1e-12)
        self.assertTrue(locked)
        self.assertTrue(set(locked).issubset(edge_incidence(f)))

    def test_finite_source_crossing_has_one_common_node_on_parent_diagonal(self):
        v = np.array([[0., 0, 0], [2., 0, 0], [2., 2, 0], [0., 2, 0]])
        t = np.array([[0, 1, 2], [0, 2, 3]])
        source = np.array([[[1., -2, -2], [1., 4, -2], [1., 1, 4]]])
        p, f, parents, locked, _ = shared_arrangement({'vertices': v, 'triangles': t}, [0, 1], source)
        np.testing.assert_array_equal(p[:len(v)], v)
        ids = np.flatnonzero(np.linalg.norm(p - [1., 1, 0], axis=1) < 1e-12)
        self.assertEqual(len(ids), 1)
        node = ids[0]
        self.assertIn(node, f[parents == 0])
        self.assertIn(node, f[parents == 1])
        self.assertTrue(locked)
        self.assertTrue(set(locked).issubset(edge_incidence(f)))
        for edge, facets in edge_incidence(f).items():
            midpoint = p[list(edge)].mean(0)
            if np.all(midpoint[:2] > 1e-12) and np.all(midpoint[:2] < 2 - 1e-12):
                self.assertEqual(len(facets), 2)

    def test_disposable_diagonal_flip_repairs_whole_strip_without_node_motion(self):
        v = np.array([[0., 0, 0], [1., 0, 0], [2., 1e-11, 0], [1., 1, 0]])
        f = np.array([[0, 1, 2], [0, 2, 3]])
        copy = v.copy()
        result, proof = remesh_small_cells(v, f)
        self.assertTrue(proof['qualified'])
        self.assertEqual(len(result), len(f))
        np.testing.assert_array_equal(v, copy)
        self.assertEqual({e for e, ids in edge_incidence(f).items() if len(ids) == 1},
                         {e for e, ids in edge_incidence(result).items() if len(ids) == 1})
        before = shapely.union_all(shapely.polygons(v[f, :2]))
        after = shapely.union_all(shapely.polygons(v[result, :2]))
        self.assertLess(before.symmetric_difference(after).area, 1e-14)
        blocked, report = remesh_small_cells(v, f, [(0, 2)])
        self.assertFalse(report['qualified'])
        np.testing.assert_array_equal(blocked, f)


if __name__ == '__main__':
    unittest.main()
