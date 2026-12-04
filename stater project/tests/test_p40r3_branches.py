"""Regressions for actual vertical source geometry lost by XY-only ownership."""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from p40_context import DATA
from p40r3_branches import edge_components, plane_section, vertical_wall_mask, wall_height_interval


class BranchTopologyTests(unittest.TestCase):
    def test_full_xyz_edges_keep_overlapping_xy_sheets_separate(self):
        lower = np.array([[[0., 0., 0.], [1., 0., 0.], [0., 1., 0.]]])
        upper = lower + np.array([0., 0., 10.])
        components = edge_components(np.concatenate([lower, upper]))
        self.assertNotEqual(components[0], components[1])

    def test_vertical_wall_joins_floor_through_real_full_edge(self):
        facets = np.array([[[0, 0, 0], [1, 0, 0], [0, 1, 0]],
                           [[0, 0, 0], [1, 0, 0], [0, 0, 10]],
                           [[1, 0, 0], [1, 0, 10], [0, 0, 10]],
                           [[0, 0, 10], [1, 0, 10], [0, 1, 10]]], float)
        self.assertEqual(len(np.unique(edge_components(facets))), 1)
        np.testing.assert_array_equal(vertical_wall_mask(facets), [False, True, True, False])

    def test_wall_interval_uses_actual_triangle_not_extrapolated_plane(self):
        wall = np.array([[0, 0, 0], [4, 0, 0], [0, 0, 10]], float)
        hit = wall_height_interval(wall, [2, .08])
        self.assertAlmostEqual(hit['lateral_gap_m'], .08)
        np.testing.assert_allclose(hit['wall_interval_z_m'], [0, 5])
        self.assertIsNone(wall_height_interval(wall, [2, .5]))
        self.assertIsNone(wall_height_interval(wall + [0, 0, -10], [5, .08]))

    def test_section_retains_vertical_faces_and_clips_real_geometry(self):
        wall = np.array([[[0, -2, 0], [0, 2, 0], [0, -2, 10]]], float)
        section = plane_section(wall, [0, 0], [1, 0], 5.)
        self.assertEqual(len(section), 1)
        np.testing.assert_allclose(np.sort(np.array(section[0]['station_z_m'])[:, 1]), [0, 5])
        np.testing.assert_allclose(np.array(section[0]['station_z_m'])[:, 0], [0, 0])

    def test_nonfinite_source_rejected_without_welding(self):
        with self.assertRaises(ValueError):
            edge_components(np.full((1, 3, 3), np.nan))


class ActualSourceWallTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = DATA / 'p40/context01/boundaries.npz'
        if not path.exists():
            raise unittest.SkipTest('Private retained original-source context required')
        cls.source = np.load(path)['source_triangles']

    def test_sample1822_upper_edge_is_exactly_original_wall_edge(self):
        upper = self.source[43757]
        wall = self.source[44440]
        self.assertTrue(vertical_wall_mask(wall[None])[0])
        for point in upper[[0, 2]]:
            self.assertTrue(np.any(np.all(wall == point, axis=1)))
        self.assertAlmostEqual(wall[:, 2].max() - wall[:, 2].min(), 25.)

    def test_lower_cliff_source_walls_really_span_twenty_five_metres(self):
        selected = self.source[[45851, 45852, 45853, 45854]]
        self.assertTrue(vertical_wall_mask(selected).all())
        # 25 m walls use exactly shared source XYZ; no generated repair needed
        # merely to connect the lower floor to its own upper rim.
        connected = edge_components(self.source[[45667, 45669, 45851, 45852, 45853, 45854]])
        self.assertEqual(len(np.unique(connected)), 1)
        at_corner = self.source[45853, 0, :2]
        interval = wall_height_interval(self.source[45853], at_corner)
        np.testing.assert_allclose(interval['wall_interval_z_m'], [981.65, 1006.65])

    def test_crossing02_mountain_facet_is_not_a_source_vertical_wall(self):
        self.assertFalse(vertical_wall_mask(self.source[[32893]])[0])
        self.assertIsNone(wall_height_interval(self.source[32893], [-7132.802402087, 2164.852092472]))


if __name__ == '__main__':
    unittest.main()
