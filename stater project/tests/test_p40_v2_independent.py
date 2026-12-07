"""Independent adversaries for V2's shared physical/soil/export contracts.

Conditional precision screens remain distinct from measured native behavior.
Fixtures use independent geometry arithmetic, not production gate labels.
"""
import sys
import unittest
from unittest.mock import patch
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from p40r3_domains import BranchSoilSampler
from p40r5_constraints import solve_facets
from p40_export import ExportSession, SCHEMA, mesh_fingerprint
from p40_surfaces import SurfaceRegistry
from p40_interfaces import CommonBoundaryGraph
from p40r_terrain import construct_from_boundaries
from p40r2_surface import HybridSampler
from p40_fixture_inputs import FiniteDesignReference


def export_contract(vertices, faces, chunks=None, interfaces=None):
    fingerprint = mesh_fingerprint(vertices, faces)
    return {'schema': SCHEMA, 'geometry_fingerprint': fingerprint,
            'vertex_ids': ['qa_vertex_%d' % i for i in range(len(vertices))],
            'qualified_soil': {'status': 'Passed', 'geometry_fingerprint': fingerprint,
                               'evidence_sha256': 'synthetic-independent-fixture'},
            'face_collisionType': ['Visible Mesh Final'] * len(faces),
            'face_material_roles': ['generated_soil'] * len(faces),
            'material_bindings': {'generated_soil': ['A', 'B', 'QA_MATERIAL']},
            'precision': {'required_models': ['serialized_float64', 'local_float32'],
                          'maximum_vertex_error_m': .001,
                          'maximum_shared_vertex_gap_m': 0.},
            'chunks': chunks or [{'id': 'qa_chunk', 'origin': [0., 0., 0.],
                                  'triangle_range': [0, len(faces)]}],
            'interfaces': interfaces or []}


class IndependentBranchSampling(unittest.TestCase):
    def test_soft_design_extension_has_a_finite_nonnegative_bound(self):
        vertices = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], float)
        for bound in (float('nan'), float('inf'), -1.):
            with self.assertRaises(ValueError):
                FiniteDesignReference(vertices, [[0, 1, 2]], 'soil', maximum_extension_m=bound)

    def test_soft_design_extension_cannot_choose_first_of_incompatible_nearby_sheets(self):
        left = np.array([[0., 0, 0], [1, 0, 0], [1, 1, 0]])
        right = np.array([[1.+1e-8, 0, 10], [2, 0, 10], [1.+1e-8, 1, 10]])
        query = [[1.+.5e-8, .2, 0]]
        for vertices in (np.r_[left, right], np.r_[right, left]):
            reference = FiniteDesignReference(vertices, [[0, 1, 2], [3, 4, 5]], 'soil')
            with self.assertRaisesRegex(ValueError, 'ambiguous|incompatible'):
                reference('soil', query)

    def test_production_environment_rejects_implicit_branch_and_stale_geometry_contract(self):
        vertices = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], float)
        triangles = np.array([[0, 1, 2]])
        contract = {'schema': 'nsjt-generated-soil-contract/2',
                    'geometry_fingerprint': mesh_fingerprint(vertices, triangles),
                    'generated_branches': {'soil': {'qualified_soil': True}}}
        sampler = HybridSampler(vertices, triangles, branch_ids=['soil'], semantic_contract=contract)
        with self.assertRaisesRegex(ValueError, 'explicit branch'):
            sampler.sample([[.2, .2]])
        self.assertTrue(sampler.sample([[.2, .2]], ['soil'])['valid'][0])
        self.assertFalse(sampler.sample([[.2, .2]], ['missing'])['valid'][0])
        changed = vertices.copy()
        changed[:, 2] += 5
        with self.assertRaisesRegex(ValueError, 'actual geometry'):
            HybridSampler(changed, triangles, branch_ids=['soil'], semantic_contract=contract)
        with self.assertRaises(ValueError):
            HybridSampler(vertices, triangles, semantic_contract=contract)

    def test_same_xy_different_branch_is_not_highest_or_first_hit(self):
        lower = np.array([[0, 0, 10], [4, 0, 10], [0, 4, 10]], float)
        upper = lower + [0, 0, 80]
        for vertices, sheets in ((np.r_[lower, upper], ['soil', 'bridge']),
                                  (np.r_[upper, lower], ['bridge', 'soil'])):
            sampler = BranchSoilSampler(vertices, [[0, 1, 2], [3, 4, 5]], sheets)
            unspecified = sampler.sample([[1, 1]])
            self.assertFalse(unspecified['valid'][0])
            self.assertTrue(unspecified['ambiguous'][0])
            self.assertEqual(sampler.sample([[1, 1]], ['soil'])['z'][0], 10.)
            self.assertEqual(sampler.sample([[1, 1]], ['bridge'])['z'][0], 90.)
            self.assertFalse(sampler.sample([[1, 1]], ['absent'])['valid'][0])

    def test_one_branch_cannot_conceal_a_fold_under_its_own_name(self):
        low = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], float)
        sampler = BranchSoilSampler(np.r_[low, low + [0, 0, 1]],
                                    [[0, 1, 2], [3, 4, 5]], ['soil', 'soil'])
        result = sampler.sample([[.2, .2]], ['soil'])
        self.assertTrue(result['ambiguous'][0])
        self.assertFalse(result['valid'][0])

    def test_only_qualified_soil_can_supply_environment_height(self):
        low = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], float)
        sampler = BranchSoilSampler(np.r_[low, low + [0, 0, .05]],
                                    [[0, 1, 2], [3, 4, 5]], ['soil', 'obstacle'],
                                    soil_mask=[True, False])
        result = sampler.sample([[.2, .2]])
        self.assertTrue(result['valid'][0])
        self.assertEqual(result['z'][0], 0.)
        self.assertFalse(sampler.sample([[.2, .2]], ['obstacle'])['valid'][0])


class IndependentSemanticAuthority(unittest.TestCase):
    ground = np.array([[[0., 0, 0], [2, 0, 0], [0, 2, 0]]])
    active = {'collisionType': 'Visible Mesh Final', 'isRenderEnabled': False}
    evidence = {'reviewed': True, 'basis': 'finite_facet_review',
                'reference': 'independent_synthetic_surface_review'}

    def test_filename_and_explicit_disabled_reference_never_supply_soil(self):
        registry = SurfaceRegistry(activation_review={'reviewed': True})
        hinted = registry.register('ground_road_filename', self.ground,
                                   branch_id='hint', names=['ground_road.dae'], record=self.active)
        self.assertFalse(hinted.physical_support)
        self.assertFalse(registry.sample([[.1, .1]], branch_ids=['hint'])['valid'][0])
        disabled = registry.register('disabled', self.ground, branch_id='disabled', role='ground',
                                     record={'collisionType': 'None', 'isRenderEnabled': False},
                                     evidence=self.evidence)
        self.assertFalse(disabled.physical_support)
        self.assertFalse(registry.sample([[.1, .1]], branch_ids=['disabled'])['valid'][0])
        with self.assertRaises(ValueError):
            registry.register('mislabelled', self.ground, branch_id='mislabelled', role='ground',
                              record=self.active,
                              evidence={'reviewed': True, 'basis': 'filename', 'reference': 'ground.dae'})

    def test_reviewed_raised_obstacle_is_clearance_not_a_ground_height(self):
        registry = SurfaceRegistry(activation_review={'reviewed': True})
        patch = registry.register('raised_ground_named_prop', self.ground + [0, 0, 2],
                                  branch_id='raised', role='obstacle', record=self.active,
                                  evidence=self.evidence, names=['ground.dae'])
        self.assertTrue(patch.clearance_obstacle)
        self.assertFalse(patch.physical_support)
        self.assertFalse(registry.sample([[.1, .1]], branch_ids=['raised'])['valid'][0])

    def test_finite_support_uses_true_height_and_finite_triangle_not_projected_mask(self):
        registry = SurfaceRegistry(activation_review={'reviewed': True})
        patch = registry.register('actual_ground', self.ground, branch_id='lower', role='ground',
                                  record=self.active, evidence=self.evidence)
        self.assertTrue(patch.physical_support)
        result = registry.finite_support([[.2, .2, 0], [.2, .2, 1], [1.5, 1.5, 0]],
                                         branch_id='lower')
        self.assertTrue(result[0])
        self.assertFalse(result[1])
        self.assertFalse(result[2])
        self.assertFalse(patch.contract()['native_contact_qualified'])

    def test_source_facet_identity_cannot_silently_truncate_or_be_negative(self):
        for facet_ids in ([1.5], [-1], [float('nan')]):
            registry = SurfaceRegistry(activation_review={'reviewed': True})
            with self.assertRaises((ValueError, TypeError)):
                registry.register('source', self.ground, branch_id='soil', role='ground',
                                  facet_ids=facet_ids, record=self.active, evidence=self.evidence)

    def test_retained_patch_cannot_mutate_an_unreviewed_role_into_authority(self):
        registry = SurfaceRegistry(activation_review={'reviewed': True})
        patch = registry.register('source', self.ground, branch_id='soil', role='ground',
                                  record=self.active)
        self.assertFalse(patch.physical_support)
        try:
            patch.evidence.update(self.evidence)
        except (TypeError, AttributeError):
            pass
        self.assertFalse(patch.physical_support)


class IndependentConstrainedConstruction(unittest.TestCase):
    def test_analytic_gradient_and_fixed_anchors_survive_large_world_origin(self):
        xy = np.array([[0, 0], [4, 0], [4, 4], [0, 4], [2, 2]], float)
        faces = np.array([[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]])
        xy += [-8200, 1900]
        target = np.array([675., 675.4, 675.8, 675.4, 900.])
        fixed = {i: target[i] for i in range(4)}
        z, report = solve_facets(xy, faces, target, fixed, maximum_grade=.5)
        self.assertIsNotNone(z, report)
        np.testing.assert_array_equal(z[:4], target[:4])
        gradients = []
        for face in faces:
            q = xy[face]
            # Direct independent two-equation PL derivative, not report values.
            gradients.append(np.linalg.solve(q[1:] - q[0], z[face[1:]] - z[face[0]]))
        self.assertLessEqual(np.linalg.norm(gradients, axis=1).max(), .5 + 1e-7)
        self.assertLess(z[4], 677.)

    def test_hard_boundary_contradiction_is_not_relabelled_as_qualified_soil(self):
        xy = np.array([[0, 0], [2, 0], [0, 2]], float)
        z, report = solve_facets(xy, [[0, 1, 2]], [0, 2, 2],
                                {0: 0., 1: 2., 2: 2.}, maximum_grade=1.)
        self.assertIsNone(z)
        self.assertFalse(report['candidate_passed'])
        self.assertIn('L2-infeasible', report['status'])


class IndependentCommonBoundary(unittest.TestCase):
    def test_solver_timeout_retains_only_an_explicit_unqualified_last_mesh(self):
        graph = CommonBoundaryGraph('4' * 64)
        for i, point in enumerate([(0, 0), (4, 0), (4, 4), (0, 4)]):
            graph.add_vertex(str(i), [*point, 0], protected=True)
        graph.add_interface('outer', ['0', '1', '2', '3', '0'], branches=['soil'])
        graph.add_domain('soil', 'soil', [[('outer', True)]])
        def target(branch, world):
            x, y = world[:, :2].T
            return .01*x*(4-x)*y*(4-y)
        calls = []
        def bounded_solver(*args, **kwargs):
            calls.append(1)
            if len(calls) == 1:
                return solve_facets(*args, **kwargs)
            return None, {'solver_status': 1, 'candidate_passed': False,
                          'status': 'Time limit reached; independent failure-path fixture'}
        with patch('p40r5_constraints.solve_facets', side_effect=bounded_solver):
            geometry, report = construct_from_boundaries(graph, target)
        self.assertEqual(len(calls), 2)
        self.assertIsNotNone(geometry)
        self.assertFalse(report['construction_qualified'])
        self.assertTrue(report['engineering_preview_only'])
        self.assertFalse(report['complete_domain_coverage_qualified'])
        self.assertFalse(report['native_ready'])
        self.assertIn('budget', report['failed_invariant'].lower())
        self.assertNotIn('infeasible', report['failed_invariant'].lower())
        self.assertEqual(report['preview_iteration'], 0)
        self.assertEqual(len(geometry['triangles']), 2)
        self.assertLess(geometry['triangles'].max(), len(geometry['vertices']))
        self.assertEqual(len(geometry['vertex_ids']), len(geometry['vertices']))
        np.testing.assert_array_equal(geometry['vertices'][:, 2], np.zeros(4))

    def test_simplifying_closed_generated_cycle_cannot_destroy_its_domain(self):
        graph = CommonBoundaryGraph('3' * 64)
        for key, point in {'a': [0, 0, 0], 'b': [1, .00002, 0], 'c': [2, 0, 0]}.items():
            graph.add_vertex(key, point)
        graph.add_interface('thin_triangle', ['a', 'b', 'c', 'a'], branches=['soil'])
        graph.add_domain('soil', 'soil', [[('thin_triangle', True)]])
        graph.simplify_generated_chains(maximum_deviation_m=.0001)
        result = graph.seal()
        ring = result['domains'][0]['vertex_rings'][0]
        self.assertGreaterEqual(len(set(ring)), 3)
        positions = {v['id']: v['xyz'] for v in result['vertices']}
        polygon = shapely.Polygon([positions[i][:2] for i in ring])
        self.assertTrue(polygon.is_valid)
        self.assertGreater(polygon.area, 0)

    def test_initial_triangulation_obeys_actual_global_budget_without_refinement(self):
        graph = CommonBoundaryGraph('2' * 64)
        for i, point in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
            graph.add_vertex(str(i), [*point, 0], protected=True)
        graph.add_interface('outer', ['0', '1', '2', '3', '0'], branches=['soil'])
        graph.add_domain('soil', 'soil', [[('outer', True)]])
        try:
            geometry, report = construct_from_boundaries(graph,
                lambda branch, world: np.zeros(len(world)), config={'maximum_triangles': 1})
        except ValueError as error:
            self.assertRegex(str(error).lower(), 'cap|budget|triangle')
            return
        self.assertIsNone(geometry)
        self.assertFalse(report['construction_qualified'])

    def test_smooth_feasible_field_can_release_disposable_internal_diagonals(self):
        graph = CommonBoundaryGraph('1' * 64)
        for component, offset in enumerate([0., 512.]):
            ids = []
            for i, point in enumerate([(0, 0), (4, 0), (4, 4), (0, 4)]):
                key = '%s_%s' % (component, i)
                graph.add_vertex(key, [point[0]+offset, point[1], 0], protected=True)
                ids.append(key)
            graph.add_interface(str(component), ids + ids[:1], branches=['soil'])
            graph.add_domain(str(component), 'soil', [[(str(component), True)]])
        def target(branch, world):
            x = np.mod(world[:, 0], 512.)
            y = world[:, 1]
            return .01*x*(4-x)*y*(4-y)
        # This source-boundary-compatible polynomial has |dz/dx|<=.16,
        # |dz/dy|<=.16, so its slope is far inside the declared grade 1.
        geometry, report = construct_from_boundaries(graph, target,
            config={'target_error_m': .1, 'maximum_refinement_passes': 6})
        self.assertIsNotNone(geometry, report)
        self.assertTrue(report['construction_qualified'])
        self.assertEqual(len(set(geometry['vertex_ids'])), len(geometry['vertex_ids']))
        q = geometry['vertices'][geometry['triangles']]
        expected = target('soil', q.mean(1))
        self.assertLessEqual(np.max(abs(expected-q[:, :, 2].mean(1))), .1)
        n = np.cross(q[:, 1]-q[:, 0], q[:, 2]-q[:, 0])
        self.assertLessEqual((np.linalg.norm(n[:, :2], axis=1)/abs(n[:, 2])).max(), 1+1e-7)

    def test_constructed_domain_preserves_actual_hole_area_and_finite_boundary(self):
        graph = CommonBoundaryGraph('0' * 64)
        boundaries = {'outer': [(0, 0), (4, 0), (4, 4), (0, 4)],
                      'hole': [(1, 1), (1, 3), (3, 3), (3, 1)]}
        for label, points in boundaries.items():
            ids = []
            for i, point in enumerate(points):
                key = label + str(i)
                graph.add_vertex(key, [*point, 675.], protected=True)
                ids.append(key)
            graph.add_interface(label, ids + ids[:1], branches=['soil'])
        graph.add_domain('soil', 'soil', [[('outer', True)], [('hole', True)]])
        geometry, report = construct_from_boundaries(
            graph, lambda branch, world: np.full(len(world), 675.))
        self.assertIsNotNone(geometry, report)
        q = geometry['vertices'][geometry['triangles']]
        actual = shapely.union_all(shapely.polygons(q[:, :, :2]))
        expected = shapely.Polygon(boundaries['outer'], holes=[boundaries['hole']])
        self.assertEqual(actual.symmetric_difference(expected).area, 0.)
        self.assertEqual(actual.area, 12.)
        self.assertFalse(actual.covers(shapely.Point(2, 2)))
        self.assertTrue(report['protected_vertices_exact'])

    def test_incident_domains_reconcile_different_sampling_before_meshing(self):
        graph = CommonBoundaryGraph('a' * 64)
        for key, xyz in {'a': [0, 0, 0], 'b': [1, 0, 0], 'c': [1, 2, 0],
                         'd': [0, 2, 0], 'e': [2, 0, 0], 'f': [2, 2, 0]}.items():
            graph.add_vertex(key, xyz)
        graph.add_interface('common', ['b', 'c'], branches=['soil'])
        graph.add_interface('left_outer', ['c', 'd', 'a', 'b'], branches=['soil'])
        graph.add_interface('right_outer', ['b', 'e', 'f', 'c'], branches=['soil'])
        graph.add_domain('left', 'soil', [[('common', True), ('left_outer', True)]])
        graph.add_domain('right', 'soil', [[('right_outer', True), ('common', False)]])
        graph.request_samples('common', [.25, .5])
        graph.request_samples('common', [.75, .5])
        contract = graph.seal()
        common = next(i for i in contract['interfaces'] if i['id'] == 'common')['sampled_vertex_ids']
        self.assertEqual(len(common), 5)
        self.assertEqual(len(set(common)), 5)
        domains = {d['id']: d for d in contract['domains']}
        self.assertEqual(domains['left']['vertex_rings'][0][:5], common)
        self.assertEqual(domains['right']['vertex_rings'][0][-5:], common[::-1])
        contract['vertices'][0]['xyz'][2] = 1000.
        self.assertNotEqual(graph.seal()['vertices'][0]['xyz'][2], 1000.)
        with self.assertRaises(ValueError):
            graph.add_vertex('later_mutation', [0, 0, 0])
        with self.assertRaises(ValueError):
            CommonBoundaryGraph.from_contract(contract)

    def test_generated_sampling_identity_cannot_overwrite_a_protected_anchor(self):
        graph = CommonBoundaryGraph('b' * 64)
        collision = 'interface/outer/' + float(.125).hex()
        graph.add_vertex('a', [0, 0, 0])
        graph.add_vertex('b', [1, 0, 0])
        graph.add_vertex(collision, [1, 1, 0], protected=True,
                         source={'consumer': 'source_anchor', 'facet': 5})
        graph.add_vertex('d', [0, 1, 0])
        graph.add_interface('outer', ['a', 'b', collision, 'd', 'a'], branches=['soil'])
        graph.add_domain('soil', 'soil', [[('outer', True)]])
        graph.request_samples('outer', [.125])
        try:
            result = graph.seal()
        except ValueError:
            return  # Explicit identity collision rejection is correct.
        anchor = next(v for v in result['vertices'] if v['id'] == collision)
        self.assertEqual(anchor['xyz'], [1., 1., 0.])
        self.assertTrue(anchor['protected'])

    def test_simplification_keeps_fixed_source_and_bounds_the_whole_generated_chain(self):
        graph = CommonBoundaryGraph('c' * 64)
        points = np.array([[i, .00006*i*i, 0] for i in range(6)])
        for i, point in enumerate(points):
            graph.add_vertex(str(i), point, protected=(i == 2),
                             source={'source_facet': 1} if i == 3 else None)
        graph.add_interface('chain', [str(i) for i in range(6)], branches=['soil'])
        graph.simplify_generated_chains(maximum_deviation_m=.0001)
        ids = graph.interfaces['chain']['vertex_ids']
        self.assertIn('2', ids)
        self.assertIn('3', ids)
        simplified = shapely.LineString([graph.vertices[i]['xyz'][:2] for i in ids])
        self.assertLessEqual(max(shapely.distance(shapely.Point(p[:2]), simplified)
                                 for p in points), .0001)

    def test_same_xy_different_heights_keep_explicit_independent_identities(self):
        graph = CommonBoundaryGraph('d' * 64)
        for branch, height in [('lower', 0), ('upper', 10)]:
            ids = []
            for i, xy in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
                key = branch + str(i)
                ids.append(key)
                graph.add_vertex(key, [*xy, height], protected=True)
            graph.add_interface(branch, ids + ids[:1], branches=[branch])
            graph.add_domain(branch, branch, [[(branch, True)]])
        result = graph.seal()
        self.assertEqual(len(result['vertices']), 8)
        positions = [v['xyz'] for v in result['vertices']]
        self.assertIn([0., 0., 0.], positions)
        self.assertIn([0., 0., 10.], positions)

    def test_later_branch_fit_cannot_invalidate_earlier_shared_interface(self):
        graph = CommonBoundaryGraph('e' * 64)
        for key, point in {'a': [0, 0, 0], 'b': [1, 0, 0], 'c': [1, 1, 0],
                           'd': [0, 1, 0], 'e': [2, 0, 0], 'f': [2, 1, 0]}.items():
            graph.add_vertex(key, point)
        graph.add_interface('common', ['b', 'c'], branches=['left', 'right'])
        graph.add_interface('left_outer', ['c', 'd', 'a', 'b'], branches=['left'])
        graph.add_interface('right_outer', ['b', 'e', 'f', 'c'], branches=['right'])
        graph.add_domain('left', 'left', [[('common', True), ('left_outer', True)]])
        graph.add_domain('right', 'right', [[('right_outer', True), ('common', False)]])
        target = lambda branch, world: np.full(len(world), 0. if branch == 'left' else 10.)
        try:
            geometry, report = construct_from_boundaries(graph, target,
                                    config={'maximum_refinement_passes': 0})
        except ValueError as error:
            self.assertRegex(str(error).lower(), 'branch|interface|shared')
            return
        if geometry is None:
            self.assertFalse(report['construction_qualified'])
            return
        # A success claim has to describe the final shared coordinates, not
        # the earlier branch's now-stale local LP solution.
        q = geometry['vertices'][geometry['triangles']]
        n = np.cross(q[:, 1]-q[:, 0], q[:, 2]-q[:, 0])
        self.assertLessEqual((np.linalg.norm(n[:, :2], axis=1)/abs(n[:, 2])).max(), 1+1e-7)
        intended = np.where(geometry['branch_ids'] == 'left', 0., 10.)
        self.assertLessEqual(np.max(abs(q[:, :, 2].mean(1)-intended)), .1)

    def test_protected_anchor_cannot_be_fitted_away_in_a_hidden_local_solution(self):
        graph = CommonBoundaryGraph('f' * 64)
        for key, point in {'a': [0, 0, 0], 'b': [1, 0, 0], 'c': [0, 1, 0]}.items():
            try:
                graph.add_vertex(key, point, protected=True, fixed_height=False,
                                 source={'consumer': 'source_anchor'})
            except ValueError as error:
                self.assertRegex(str(error).lower(), 'protected|anchor|fixed')
                return
        graph.add_interface('outer', ['a', 'b', 'c', 'a'], branches=['soil'])
        graph.add_domain('soil', 'soil', [[('outer', True)]])
        try:
            geometry, report = construct_from_boundaries(graph,
                                lambda branch, world: np.full(len(world), 10.),
                                config={'maximum_refinement_passes': 0})
        except ValueError as error:
            self.assertRegex(str(error).lower(), 'protected|anchor|fixed')
            return
        self.assertIsNone(geometry, 'Protected source XYZ cannot satisfy the asserted 10m design fit')
        self.assertFalse(report['construction_qualified'])


class IndependentSerializedPartitions(unittest.TestCase):
    vertices = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], float)
    faces = np.array([[0, 1, 2], [0, 2, 3]])

    def test_partition_cannot_duplicate_a_qualified_facet_in_one_call(self):
        session = ExportSession(self.vertices, self.faces,
                                export_contract(self.vertices, self.faces))
        with self.assertRaises(ValueError):
            session.partition('duplicate', [[0, 1, 2], [0, 1, 2]],
                              'QA_MATERIAL', 'Visible Mesh Final', 'qa_chunk')

    def test_material_collision_partition_origins_are_shared_and_actual_xml_bound(self):
        session = ExportSession(self.vertices, self.faces,
                                export_contract(self.vertices, self.faces))
        _, origin_a = session.partition('first', self.faces[:1], 'A', 'Visible Mesh Final', 'qa_chunk')
        _, origin_b = session.partition('second', self.faces[1:], 'B', 'Visible Mesh Final', 'qa_chunk')
        np.testing.assert_array_equal(origin_a, origin_b)
        result = session.verify()
        self.assertEqual(result['export_validity'], 'Passed')
        self.assertEqual(result['maximum_shared_vertex_gap_m']['serialized_float64'], 0.)
        self.assertEqual(result['maximum_shared_vertex_gap_m']['local_float32'], 0.)
        self.assertIn('Unknown', result['native_precision_and_contact'])

    def test_registered_material_or_geometry_cannot_replace_physical_disposition(self):
        for material, collision in [('QA_MATERIAL', 'None'),
                                    ('UNBOUND_MATERIAL', 'Visible Mesh Final')]:
            session = ExportSession(self.vertices, self.faces,
                                    export_contract(self.vertices, self.faces))
            with self.assertRaises(ValueError):
                session.partition('wrong_binding', self.faces[:1], material, collision, 'qa_chunk')

    def test_cross_chunk_float32_seam_can_fail_despite_each_chunk_retaining_area(self):
        vertices = self.vertices.copy() + [10000.0003, -3000.0007, 675.0001]
        # Two different origins create different local-float32 rounding on the
        # same semantic edge. Each face remains nondegenerate independently.
        chunks = [{'id': 'a', 'origin': vertices[0].tolist(), 'triangle_range': [0, 1]},
                  {'id': 'b', 'origin': (vertices[0] + [.123456789, 0, 0]).tolist(),
                   'triangle_range': [1, 2]}]
        interfaces = [{'vertex_ids': ['qa_vertex_0', 'qa_vertex_2'], 'chunks': ['a', 'b']}]
        session = ExportSession(vertices, self.faces,
                                export_contract(vertices, self.faces, chunks, interfaces))
        session.partition('first', self.faces[:1], 'A', 'Visible Mesh Final', 'a')
        session.partition('second', self.faces[1:], 'B', 'Visible Mesh Final', 'b')
        with self.assertRaisesRegex(ValueError, 'shared vertex precision'):
            session.verify()

    def test_shared_vertex_budget_covers_every_pair_not_only_first_occurrence(self):
        vertices = np.array([[0, 0, 0], [1, 0, 0], [.5, .5, 0],
                             [0, 1, 0], [-.5, .5, 0], [-1, -1, 0], [1, -1, 0]], float)
        vertices += [10000.0003, -3000., 675.]
        faces = np.array([[0, 1, 2], [0, 3, 4], [0, 5, 6]])
        chunks = [{'id': str(i), 'origin': (vertices[0] + [offset, 0, 0]).tolist(),
                   'triangle_range': [i, i + 1]}
                  for i, offset in enumerate([0, 1.123456789, -1.123456789])]
        contract = export_contract(vertices, faces, chunks)
        contract['precision']['maximum_shared_vertex_gap_m'] = 6e-8
        session = ExportSession(vertices, faces, contract)
        for i in range(3):
            session.partition('part_%d' % i, faces[i:i+1], 'A', 'Visible Mesh Final', str(i))
        # The first occurrence is between the others: both first-distance
        # errors pass 6e-8, while the actual opposite pair exceeds 9e-8.
        points = [p['worlds']['local_float32'][p['vertex_ids'].index('qa_vertex_0')]
                  for p in session.partitions]
        self.assertLess(max(np.linalg.norm(p-points[0]) for p in points), 6e-8)
        self.assertGreater(np.linalg.norm(points[1]-points[2]), 9e-8)
        with self.assertRaisesRegex(ValueError, 'shared vertex precision'):
            session.verify()


if __name__ == '__main__':
    unittest.main()
