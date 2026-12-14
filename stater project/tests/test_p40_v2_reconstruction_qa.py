"""Independent branch/anchor adversaries for V2 derived boundary sampling."""
import copy
import json
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from p40r7_domains import coalesce_generated_boundary
from p40_hybrid import required_mutable_frontier
from p40_interfaces import CommonBoundaryGraph


class DerivedBoundaryQualification(unittest.TestCase):
    @staticmethod
    def row(a, b, *, branch='ground', anchor_at_end=False, neighbor=False):
        a = np.asarray(a, float)
        b = np.asarray(b, float)
        provenance = [{'kind': 'finite_source_facet_interpolation'} for _ in range(2)]
        if anchor_at_end:
            provenance[1] = {'kind': 'exact_source_vertex', 'source_xyz_m': b.tolist()}
        return {'points': np.array([a, b]), 'immutable': True,
                'ring_segment_xy_m': [[0., 0.], [1., 0.]],
                'neighbor_faces': [42] if neighbor else [],
                'contact_source_supports': [{'kind': 'reviewed_finite_source:registry',
                    'identity': {'surface_id': 'source', 'branch_id': branch},
                    'endpoint_provenance': provenance}]}

    def test_microcuts_are_removed_without_changing_source_or_ring_endpoints(self):
        # All are disposable finite-contact samples; the 50 nm cut is not an
        # original source anchor. Contact tolerance must not become XY welding.
        rows = [self.row([0, 0, 10], [5e-8, 0, 10 + 5e-9]),
                self.row([5e-8, 0, 10 + 5e-9], [1, 0, 10.1])]
        before = copy.deepcopy(rows)
        actual, proof = coalesce_generated_boundary(rows, source_contact_bound_m=1e-7)
        self.assertEqual(len(actual), 1)
        np.testing.assert_array_equal(actual[0]['points'], [[0, 0, 10], [1, 0, 10.1]])
        self.assertEqual(proof['removed_generated_sampling_vertices'], 1)
        self.assertFalse(proof['source_geometry_changed'])
        for row, original in zip(rows, before):
            np.testing.assert_array_equal(row['points'], original['points'])
            self.assertEqual(row['contact_source_supports'], original['contact_source_supports'])

    def test_exact_source_anchor_survives_even_when_geometrically_redundant(self):
        rows = [self.row([0, 0, 0], [.5, 0, .05], anchor_at_end=True),
                self.row([.5, 0, .05], [1, 0, .1])]
        actual, _ = coalesce_generated_boundary(rows, source_contact_bound_m=1e-7)
        self.assertEqual(len(actual), 2)


        np.testing.assert_array_equal(actual[0]['points'][1], [.5, 0, .05])

    def test_distinct_branches_do_not_coalesce_despite_equal_height(self):
        rows = [self.row([0, 0, 0], [.5, 0, 0], branch='upper'),
                self.row([.5, 0, 0], [1, 0, 0], branch='lower')]
        actual, _ = coalesce_generated_boundary(rows, source_contact_bound_m=1e-7)
        self.assertEqual(len(actual), 2)

    def test_generated_neighbor_samples_require_two_sided_reconstruction(self):
        rows = [self.row([0, 0, 0], [.5, 0, 0], neighbor=True),
                self.row([.5, 0, 0], [1, 0, 0], neighbor=True)]
        actual, _ = coalesce_generated_boundary(rows, source_contact_bound_m=1e-7)
        self.assertEqual(len(actual), 2)

    def test_noncollinear_source_height_detail_cannot_be_erased_to_force_export(self):
        rows = [self.row([0, 0, 0], [.5, 0, 2e-6]),
                self.row([.5, 0, 2e-6], [1, 0, 0])]
        actual, proof = coalesce_generated_boundary(rows, source_contact_bound_m=1e-7)
        self.assertEqual(len(actual), 2)
        self.assertIn('Replacement exceeds existing finite source-contact bound', proof['stopped_at'])

    def test_explicit_generated_design_bound_covers_samples_on_same_xy_segment(self):
        rows = [self.row([0, 0, 0], [.5, 0, .05]),
                self.row([.5, 0, .05], [1, 0, 0])]
        for row in rows:
            row['immutable'] = False
            row['contact_source_supports'] = []
        actual, _ = coalesce_generated_boundary(rows, source_contact_bound_m=1e-7,
            maximum_generated_boundary_deviation_m=.01)
        # A soft historical target can be replaced, but an explicitly declared
        # 1 cm simplification contract cannot report a 5 cm deviation as met.
        self.assertEqual(len(actual), 2)


class RequiredFiniteFrontierQualification(unittest.TestCase):
    @staticmethod
    def geometry(delta):
        return {'vertices': np.array([[1., 1, 1], [1. + delta, 1, 1], [1, 2, 1], [1, 0, 1]]),
                'triangles': np.array([[0, 1, 2], [1, 0, 3]]),
                'roles': np.zeros(2, int), 'collision_enabled': np.ones(2, bool)}

    def test_tiny_distinct_frontier_cannot_pass_with_no_declared_interval(self):
        actual = required_mutable_frontier(self.geometry(1e-15), np.array([0]), CommonBoundaryGraph('a' * 64))
        self.assertFalse(actual['construction_scope_complete'])
        self.assertEqual(actual['missing_physical_interfaces'], 1)
        self.assertEqual(actual['interfaces'][0]['declared_common_interface_ids'], [])

    def test_frontier_receipt_is_json_serializable_for_missing_coverage(self):
        actual = required_mutable_frontier(self.geometry(1.), np.array([0]), CommonBoundaryGraph('a' * 64))
        round_trip = json.loads(json.dumps(actual, allow_nan=False))
        self.assertFalse(round_trip['construction_scope_complete'])
        self.assertIs(round_trip['interfaces'][0]['complete_xyz_coverage'], False)


if __name__ == '__main__':
    unittest.main()
