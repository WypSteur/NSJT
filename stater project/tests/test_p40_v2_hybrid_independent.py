"""Independent physical/topological adversaries for retained hybrid terrain."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
from p40_remesh import remesh_generated, edge_incidence
from p40_components import FiniteComponent, hybrid_interface_contract
from p40_interfaces import CommonBoundaryGraph
from p40_hybrid import normalize_descendant, bind_component_edges


class IndependentProtectedCavities(unittest.TestCase):
    def test_free_vertex_stars_cannot_erase_a_protected_interior_anchor(self):
        epsilon = 1e-8
        v = np.array([[2, -2, 0], [6, 2, 0], [2, 6, 0], [-2, 2, 0], [2, 2, 0],
                      [2, 2-epsilon, 0], [2+epsilon, 2, 0],
                      [2, 2+epsilon, 0], [2-epsilon, 2, 0]], float)
        t = []
        for i in range(4):
            following = (i+1) % 4
            t.extend([[4, 5+i, 5+following], [i, following, 5+following],
                      [i, 5+following, 5+i]])
        t = np.array(t)
        ids = ['vertex_%d' % i for i in range(len(v))]
        before = v.copy()
        try:
            after, faces, report = remesh_generated(v, t, ids,
                protected_vertex_ids=['vertex_4'], origin=[0, 0, 0],
                maximum_grade=1., maximum_design_deviation_m=0.)
        except ValueError as error:
            self.assertRegex(str(error).lower(), 'protected|anchor')
            return  # Rejecting an unrepresentable protected cavity is safe.
        np.testing.assert_array_equal(v, before)
        np.testing.assert_array_equal(after, before)
        self.assertIn(4, np.unique(faces), 'A retained coordinate array alone does not retain an active shared anchor')
        self.assertTrue(report['protected_anchors_and_shared_edges_exact'])
        self.assertEqual({e for e, incidence in edge_incidence(t).items() if len(incidence) == 1},
                         {e for e, incidence in edge_incidence(faces).items() if len(incidence) == 1})


class IndependentFiniteInterfaces(unittest.TestCase):
    def test_present_vertices_do_not_prove_a_finite_component_boundary(self):
        v = np.array([[0., 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]])
        c = FiniteComponent.from_selection(v, np.array([[0, 1, 2], [0, 2, 3]]), [0, 1],
            component_id='bank', branch_id='bank', source_geometry_sha256='1'*64,
            local_qualification={}, source_vertex_ids=['a', 'b', 'c', 'd'])
        for pair in [('b', 'd'), ('a', 'c')]:
            # b-d is no component edge; a-c is an interior edge with two faces.
            # Both have exact common IDs and XYZ, which is insufficient.
            with self.subTest(pair=pair):
                g = CommonBoundaryGraph('2'*64)
                lookup = dict(zip(['a', 'b', 'c', 'd'], v))
                for key in pair:
                    g.add_vertex(key, lookup[key])
                g.add_vertex('outside', [2., 1., 0.])
                g.add_interface('claimed', pair, branches=['soil'])
                g.add_interface('tail', [pair[1], 'outside'], branches=['soil'])
                g.add_interface('head', ['outside', pair[0]], branches=['soil'])
                g.add_domain('ordinary', 'soil', [[('claimed', True), ('tail', True), ('head', True)]])
                try:
                    report = hybrid_interface_contract(c, g.seal())
                except ValueError:
                    continue
                self.assertNotIn('claimed', [r['interface_id'] for r in report['shared_interfaces']],
                    'Finite shared boundary identity must be backed by actual component boundary topology')


class IndependentAncestorComposition(unittest.TestCase):
    @staticmethod
    def data(vertices, triangles):
        return dict(vertices=np.array(vertices, float), triangles=np.array(triangles, int),
            owners=np.zeros(len(triangles), int), roles=np.zeros(len(triangles), int),
            parent_triangle=np.arange(len(triangles)), collision_enabled=np.ones(len(triangles), bool))

    def test_descendant_cannot_silently_deform_a_prior_private_facet(self):
        data=self.data
        ancestor=data([[0,0,0],[1,0,0],[0,1,0]],[[0,1,2]])
        current=data([[0,0,0],[1,0,0],[0,1,0],[0,-1,0]],[[0,1,2],[0,3,1]])
        descendant=data([[0,0,.1],[1,0,0],[0,1,0]],[[0,1,2]])
        with self.assertRaisesRegex(ValueError, 'independent|coupl|private|constructed'):
            normalize_descendant(ancestor,current,descendant)

    def test_existing_identical_generated_edit_is_not_a_private_facet_deformation(self):
        data=self.data
        ancestor=data([[0,0,0],[1,0,0],[0,1,0]],[[0,1,2]])
        current=data([[0,0,.1],[1,0,0],[0,1,0],[0,-1,0]],[[0,1,2],[0,3,1]])
        descendant=data([[0,0,.1],[1,0,0],[0,1,0]],[[0,1,2]])
        result,_=normalize_descendant(ancestor,current,descendant)
        np.testing.assert_array_equal(result['vertices'],current['vertices'])
        np.testing.assert_array_equal(result['triangles'],current['triangles'])


class IndependentExactEdgeBinding(unittest.TestCase):
    @staticmethod
    def ordinary(points, sample=False):
        graph=CommonBoundaryGraph('3'*64)
        for key,p in zip(['source/a','source/b','source/c'],points):
            graph.add_vertex(key,p,protected=True,source={'source_qualified_id':key})
        for key,a,b in [('ab','source/a','source/b'),('bc','source/b','source/c'),('ca','source/c','source/a')]:
            graph.add_interface(key,[a,b],branches=['soil'])
        if sample:graph.request_samples('ab',[.5])
        graph.add_domain('soil','soil',[[('ab',True),('bc',True),('ca',True)]])
        return graph

    @staticmethod
    def component(identity='component', points=None):
        if points is None:points=[[0.,0.,0.],[1,0,0],[0,-1,0]]
        return FiniteComponent.from_selection(np.asarray(points),np.array([[0,2,1]]),[0],
            component_id=identity,branch_id=identity,source_geometry_sha256='4'*64,
            local_qualification={},source_vertex_ids=[identity+'/a',identity+'/b',identity+'/c'])

    def test_exact_edge_binding_keeps_source_provenance_xyz_and_inputs(self):
        graph=self.ordinary([[0.,0,0],[1,0,0],[0,1,0]])
        component=self.component();before=graph.seal();source_component=component.contract()
        bound,proof=bind_component_edges(graph,[component]);after=bound.seal()
        self.assertEqual(graph.seal(),before);self.assertEqual(component.contract(),source_component)
        self.assertEqual(proof['matched_interfaces'],['ab']);self.assertEqual(proof['coordinates_moved'],0)
        lookup={r['id']:r for r in after['vertices']}
        for old,new in proof['vertex_bindings'].items():
            original=next(r for r in before['vertices']if r['id']==old)
            self.assertEqual(lookup[new]['xyz'],original['xyz'])
            self.assertEqual(lookup[new]['source'],original['source'])
            self.assertTrue(lookup[new]['protected'])
        self.assertNotIn('native_ready',proof)  # Binding is never a runtime readiness claim.

    def test_shared_point_and_partial_edge_do_not_bind(self):
        graph=self.ordinary([[0.,0,0],[.5,0,0],[0,1,0]])
        bound,proof=bind_component_edges(graph,[self.component()])
        self.assertEqual(proof['vertex_bindings'],{})
        self.assertEqual(bound.seal(),graph.seal())

    def test_distinct_components_at_same_exact_edge_are_not_arbitrarily_selected(self):
        graph=self.ordinary([[0.,0,0],[1,0,0],[0,1,0]])
        with self.assertRaisesRegex(ValueError,'Ambiguous'):
            bind_component_edges(graph,[self.component('one'),self.component('two')])

    def test_endpoint_binding_does_not_claim_subdivided_component_interface(self):
        graph=self.ordinary([[0.,0,0],[1,0,0],[0,1,0]],sample=True)
        c=self.component();bound,proof=bind_component_edges(graph,[c])
        self.assertEqual(proof['matched_interfaces'],[])
        self.assertIn('ab',proof['interfaces_requiring_common_subdivision'])
        companion=hybrid_interface_contract(c,bound.seal())
        self.assertNotIn('ab',[r['interface_id']for r in companion['shared_interfaces']])
        self.assertTrue(companion['remaining_boundary_disposition_required'])
        self.assertFalse(companion['native_ready'])


if __name__ == '__main__':
    unittest.main()
