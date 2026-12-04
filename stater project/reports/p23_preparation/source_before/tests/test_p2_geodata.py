"""Tests actual ingestion, masks and shortest-path behavior; no engine claims."""
from pathlib import Path
import io
import json
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from p2_geodata import (decode_dem, coarsen, tile_lonlat, joined_rings,
                        osm_constraints, edge_terms, route, load_grid, digest, local_xy, grid_extent)

ZERO = dict(slope_weight=0, grade_weight=0, road_weight=0, urban_weight=0)


class GeographicStudyTests(unittest.TestCase):
    def test_gsi_rgb_signed_nodata_and_centimetres(self):
        rgb = np.zeros((256, 256, 3), dtype=np.uint8)
        rgb[0, 0] = [0, 0, 123]
        rgb[0, 1] = [255, 255, 156]  # signed -100 -> -1.00m
        rgb[0, 2] = [128, 0, 0]
        stream = io.BytesIO()
        Image.fromarray(rgb).save(stream, format='PNG')
        z = decode_dem(stream.getvalue())
        self.assertEqual(z[0, 0], 1.23)
        self.assertEqual(z[0, 1], -1.)
        self.assertTrue(np.isnan(z[0, 2]))

    def test_wrong_tile_size_rejected(self):
        stream = io.BytesIO()
        Image.new('RGB', (8, 8)).save(stream, format='PNG')
        with self.assertRaisesRegex(ValueError, '256'):
            decode_dem(stream.getvalue())

    def test_complete_block_average_preserves_any_nodata(self):
        z = np.arange(16, dtype=float).reshape(4, 4)
        z[0, 0] = np.nan
        coarse = coarsen(z, 2)
        self.assertTrue(np.isnan(coarse[0, 0]))
        self.assertEqual(coarse[1, 1], 12.5)

    def test_xyz_landmarks_and_local_axes(self):
        self.assertEqual(tile_lonlat(1, 1, 1), (0, 0.))
        x, y = local_xy([138, 138.01], [36, 36.01], [138, 36])
        self.assertAlmostEqual(x[0], 0)
        self.assertAlmostEqual(y[0], 0)
        self.assertGreater(x[1], 0)
        self.assertGreater(y[1], 0)

    def test_raster_extent_keeps_vectors_on_pixel_centers(self):
        x = np.array([-5., 5.]); y = np.array([5., -5.])
        extent = grid_extent(x, y)
        self.assertEqual(extent, (-10., 10., -10., 10.))
        self.assertEqual(extent[0] + (extent[1] - extent[0]) / 4, x[0])
        self.assertEqual(extent[3] - (extent[3] - extent[2]) / 4, y[0])

    def test_closed_and_reversed_relation_member_assembly(self):
        a, b, c = (1, 1), (2, 1), (2, 2)
        rings, open_parts = joined_rings([[a, b], [c, b], [c, a], [(9, 9), (10, 10)]])
        self.assertEqual(len(rings), 1)
        self.assertEqual(rings[0][0], rings[0][-1])
        self.assertEqual(len(open_parts), 1)

    def test_water_is_hard_mask_and_road_class_is_not_invented(self):
        x = np.arange(-100, 101, 20.)
        y = x[::-1]
        payload = {'elements': [
            {'type': 'way', 'id': 1, 'tags': {'natural': 'water'}, 'geometry':
             [{'lon': a, 'lat': b} for a, b in [(-.0004, -.0004), (.0004, -.0004), (.0004, .0004), (-.0004, .0004), (-.0004, -.0004)]]},
            {'type': 'way', 'id': 2, 'tags': {'highway': 'footway'}, 'geometry': [{'lon': -.001, 'lat': 0}, {'lon': .001, 'lat': 0}]},
        ]}
        masks = osm_constraints(payload, x, y, [0, 0], 25, 20)
        self.assertTrue(masks['water'][5, 5])
        self.assertFalse(masks['road_near'].any())  # path is not promoted to motor road
        self.assertEqual(masks['summary']['highway_classes'], {'footway': 1})

    def test_endpoint_forbidden_and_out_of_bounds_no_path(self):
        z = np.zeros((4, 4)); blank = np.zeros_like(z, dtype=bool)
        blocked = blank.copy(); blocked[0, 0] = True
        self.assertEqual(route(z, 10, blocked, blank, blank, ZERO, [0, 0], [3, 3])['status'], 'no_path')
        self.assertEqual(route(z, 10, blank, blank, blank, ZERO, [-1, 0], [3, 3])['status'], 'no_path')

    def test_no_diagonal_corner_cut_across_hard_constraint(self):
        z = np.zeros((3, 3)); blank = np.zeros_like(z, dtype=bool)
        blocked = blank.copy(); blocked[0, 1] = True; blocked[1, 0] = True
        self.assertEqual(route(z, 1, blocked, blank, blank, ZERO, [0, 0], [2, 2])['status'], 'no_path')

    def test_nodata_barrier_is_not_interpolated(self):
        z = np.zeros((7, 7)); z[3, :] = np.nan
        blank = np.zeros_like(z, dtype=bool)
        self.assertEqual(route(z, 1, blank, blank, blank, ZERO, [0, 0], [6, 6])['status'], 'no_path')

    def test_explicit_grade_cap_can_make_terrain_following_route_infeasible(self):
        z = np.zeros((5, 5)); z[:, 3:] = 10
        blank = np.zeros_like(z, dtype=bool)
        soft = route(z, 10, blank, blank, blank, ZERO, [2, 0], [2, 4])
        strict = route(z, 10, blank, blank, blank, dict(ZERO, max_grade_ratio=.12), [2, 0], [2, 4])
        self.assertEqual(soft['status'], 'found_grid_diagnostic_only')
        self.assertEqual(strict['status'], 'no_path')

    def test_negative_cost_weights_rejected(self):
        z = np.zeros((3, 3)); blank = np.zeros_like(z, dtype=bool)
        with self.assertRaisesRegex(ValueError, 'nonnegative'):
            route(z, 10, blank, blank, blank, dict(ZERO, slope_weight=-1), [0, 0], [2, 2])

    def test_slope_and_grade_have_independent_positive_costs(self):
        z = np.tile(np.arange(3) * 2., (3, 1))
        slope = np.full_like(z, .2); blank = np.zeros_like(z, dtype=bool)
        terms = edge_terms(z, slope, (0, 0), (0, 1), 10, blank, blank,
                           dict(slope_weight=5, grade_weight=25, road_weight=0, urban_weight=0))
        self.assertAlmostEqual(terms['terrain'], 2.)
        self.assertAlmostEqual(terms['grade'], 10.)
        self.assertEqual(terms['distance'], 10.)

    def test_terrain_penalty_changes_real_solver_choice(self):
        z = np.zeros((7, 9)); z[2:5, 4] = 10
        blank = np.zeros_like(z, dtype=bool)
        straight = route(z, 10, blank, blank, blank, ZERO, [3, 0], [3, 8])
        weighted = route(z, 10, blank, blank, blank,
                         dict(slope_weight=20, grade_weight=100, road_weight=0, urban_weight=0), [3, 0], [3, 8])
        self.assertNotEqual(straight['path_rc'], weighted['path_rc'])
        self.assertLess(weighted['max_sampled_terrain_following_grade_pct'], straight['max_sampled_terrain_following_grade_pct'])

    def test_road_guidance_changes_solver_without_negative_weights(self):
        z = np.zeros((7, 9)); blank = np.zeros_like(z, dtype=bool)
        near = blank.copy(); near[1, :] = True; near[1:4, [0, 8]] = True
        straight = route(z, 10, blank, near, blank, ZERO, [3, 0], [3, 8])
        guided = route(z, 10, blank, near, blank,
                       dict(slope_weight=0, grade_weight=0, road_weight=10, urban_weight=0), [3, 0], [3, 8])
        self.assertNotEqual(straight['path_rc'], guided['path_rc'])
        self.assertGreater(guided['near_existing_road_fraction'], straight['near_existing_road_fraction'])

    def test_identical_input_exact_result_and_valid_path(self):
        z = np.zeros((6, 6)); blank = np.zeros_like(z, dtype=bool)
        blocked = blank.copy(); blocked[2:4, 2:4] = True
        a = route(z, 10, blocked, blank, blank, ZERO, [0, 0], [5, 5])
        b = route(z, 10, blocked, blank, blank, ZERO, [0, 0], [5, 5])
        self.assertEqual(a, b)
        for r, c in a['path_rc']:
            self.assertFalse(blocked[r, c])
        self.assertEqual(a['path_rc'][0], [0, 0]); self.assertEqual(a['path_rc'][-1], [5, 5])

    def test_cached_source_hash_mismatch_rejected_before_parsing(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            (p / 'bad.png').write_bytes(b'changed')
            (p / 'manifest.json').write_text(json.dumps({'sources': [{'file': 'bad.png', 'sha256': digest(b'old')}]}))
            with self.assertRaisesRegex(ValueError, 'hash mismatch'):
                load_grid({}, p)

    def test_unmanifested_config_extent_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            (p / 'manifest.json').write_text(json.dumps({'sources': [], 'bounds_wgs84_like_lonlat': [0, 0, 0, 0]}))
            config = dict(tile_x=[0], tile_y=[0], tile_layer='dem5a_png', zoom=1)
            with self.assertRaisesRegex(ValueError, 'hashed source manifest'):
                load_grid(config, p)

    def test_duplicate_source_records_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            row = {'file': 'a', 'sha256': digest(b'a')}
            (p / 'manifest.json').write_text(json.dumps({'sources': [row, row]}))
            with self.assertRaisesRegex(ValueError, 'Duplicate manifest'):
                load_grid({}, p)


if __name__ == '__main__':
    unittest.main()
