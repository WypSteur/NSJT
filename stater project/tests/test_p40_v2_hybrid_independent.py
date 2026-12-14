"""Independent physical/topological adversaries for retained hybrid terrain."""
import sys
import unittest
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
from p40_remesh import remesh_generated, edge_incidence
from p40_components import FiniteComponent, hybrid_interface_contract, construct_common_interface, reconcile_declared_interfaces
from p40_interfaces import CommonBoundaryGraph
from p40_hybrid import normalize_descendant, bind_component_edges, design_domain_graph, mutable_reconstruction_plan, rebuild_mutable_neighborhood, common_source_contact
from p40_surfaces import SurfaceRegistry
from p40r7_domains import boundary_contract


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


class IndependentMutableFrontierPolicy(unittest.TestCase):
    @staticmethod
    def rows(kind):
        xyz=np.array([[0.,0.,0.],[1,0,5],[1,1,1],[0,1,0],[0,0,0]])
        return [{'component':0,'ring':0,'xy_m':xyz[i:i+2,:2].tolist(),'branches':[
            {'height_endpoints_m':xyz[i:i+2,2].tolist(),
             'supports':[{'kind':kind,'identity':i,'hard':True}]}]}for i in range(4)]

    def test_historical_generated_height_does_not_become_an_immutable_anchor(self):
        import copy
        rows=self.rows('actual_generated_soil_interface');before=copy.deepcopy(rows)
        graph,report=design_domain_graph(rows,[Polygon([[0,0],[1,0],[1,1],[0,1]])],'5'*64)
        contract=graph.seal()
        self.assertEqual(rows,before,'Source evidence rows are immutable inputs to generated construction')
        self.assertFalse(any(v['protected']or v['fixed_height']for v in contract['vertices']),
            'Old generated steep neighbor controls require reconstruction, not immutable source authority')
        self.assertTrue(all(not r['physical_integration_qualified']for r in report['domains']))

    def test_actual_reviewed_source_heights_remain_hard_and_exact(self):
        rows=self.rows('reviewed_finite_source:source_ground')
        graph,_=design_domain_graph(rows,[Polygon([[0,0],[1,0],[1,1],[0,1]])],'5'*64)
        contract=graph.seal();expected={tuple(r['xy_m'][0]):r['branches'][0]['height_endpoints_m'][0]for r in rows}
        self.assertTrue(contract['vertices'])
        for vertex in contract['vertices']:
            self.assertTrue(vertex['protected']and vertex['fixed_height'])
            self.assertEqual(vertex['xyz'][2],expected[tuple(vertex['xyz'][:2])])


class IndependentCommonSubdivision(unittest.TestCase):
    @staticmethod
    def sides():
        left={'vertices':np.array([[0.,0.,0.],[2,0,0],[0,2,0]]),
            'triangles':np.array([[0,1,2]]),'vertex_ids':np.array(['source/start','left/end','left/top']),
            'face_attributes':{'collisionType':np.array(['Visible Mesh Final']),'material':np.array(['ground_a'])},
            'branch_ids':np.array(['upper_soil']),'face_parent_indices':np.array([101])}
        right={'vertices':np.array([[0.,0.,0.],[.5,0,0],[1.5,0,0],[2,0,0],[1,-1,0]]),
            'triangles':np.array([[0,4,1],[1,4,2],[2,4,3]]),'vertex_ids':np.array(['right/a','right/b','right/c','right/d','right/lower']),
            'face_attributes':{'collisionType':np.array(['Visible Mesh Final','None','Visible Mesh Final']),
                'material':np.array(['a','source_delegated','b'])},'branch_ids':np.array(['lower_soil']*3),
            'face_parent_indices':np.array([400,900,1700])}
        return left,right

    @staticmethod
    def run_interface(left,right,**kwargs):
        return construct_common_interface(left,right,interface_id='join',branch_id='common_soil',
            left_chain=['source/start','left/end'],right_chain=['right/a','right/b','right/c','right/d'],**kwargs)

    def test_both_actual_meshes_share_union_segments_and_keep_typed_parent_attributes(self):
        import copy
        left,right=self.sides();before=copy.deepcopy((left,right))
        a,b,proof=self.run_interface(left,right,protected_vertex_ids={'left':['source/start']})
        self.assertEqual(proof['subdivision_segments'],3)
        for output,original,old in zip((a,b),(left,right),before):
            for key in ('vertices','triangles','vertex_ids'):
                np.testing.assert_array_equal(original[key],old[key])
            for key,values in original['face_attributes'].items():
                np.testing.assert_array_equal(output['face_attributes'][key],values[output['immediate_face_parent_indices']])
            np.testing.assert_array_equal(output['branch_ids'],original['branch_ids'][output['immediate_face_parent_indices']])
            np.testing.assert_array_equal(output['face_parent_indices'],
                original['face_parent_indices'][output['immediate_face_parent_indices']])
        start=np.flatnonzero(a['vertex_ids']=='source/start');self.assertEqual(start.tolist(),[0])
        np.testing.assert_array_equal(a['vertices'][start[0]],left['vertices'][0])
        def oriented_edges(mesh):
            return {(str(mesh['vertex_ids'][x]),str(mesh['vertex_ids'][y]))for face in mesh['triangles']for x,y in zip(face,np.roll(face,-1))}
        ea,eb=oriented_edges(a),oriented_edges(b)
        for x,y in zip(proof['vertex_ids'],proof['vertex_ids'][1:]):
            self.assertTrue(((x,y)in ea and(y,x)in eb)or((y,x)in ea and(x,y)in eb))
            for mesh in (a,b):
                indices={str(i):j for j,i in enumerate(mesh['vertex_ids'])}
                edge=tuple(sorted((indices[x],indices[y])))
                self.assertEqual(len(edge_incidence(mesh['triangles'])[edge]),1)
        self.assertFalse(proof['native_ready']or proof['whole_clearance_qualified']or proof['export_precision_qualified'])

    def test_separate_height_branch_cannot_be_joined_through_equal_xy(self):
        left,right=self.sides();right['vertices'][:,2]=1
        with self.assertRaisesRegex(ValueError,'3D|finite'):
            self.run_interface(left,right)

    def test_immutable_face_cannot_be_subdivided_to_match_generated_neighbor(self):
        left,right=self.sides()
        with self.assertRaisesRegex(ValueError,'immutable|frozen'):
            self.run_interface(left,right,protected_face_ids={'left':[0]})

    def test_distinct_source_anchor_identities_cannot_be_merged_at_same_xyz(self):
        left,right=self.sides()
        with self.assertRaisesRegex(ValueError,'protected|anchors'):
            self.run_interface(left,right,protected_vertex_ids={'left':['source/start'],'right':['right/a']})

    def test_sequential_subdivision_keeps_protected_original_face_identity(self):
        left={'vertices':np.array([[0.,0,0],[2,0,0],[2,2,0],[0,2,0]]),
            'triangles':np.array([[0,1,3],[1,2,3]]),'vertex_ids':np.array(['a','junction','c','d'])}
        right={'vertices':np.array([[0.,0,0],[1,0,0],[2,0,0],[1,-1,0],[2,1,0],[2,2,0],[3,1,0]]),
            'triangles':np.array([[0,3,1],[1,3,2],[2,6,4],[4,6,5]]),
            'vertex_ids':np.array(['ra','rm','rjunction','lower','right_mid','rc','outer'])}
        declarations=[{'interface_id':'bottom','branch_id':'soil','left_chain':['a','junction'],
                           'right_chain':['ra','rm','rjunction']},
                      {'interface_id':'right','branch_id':'soil','left_chain':['junction','c'],
                           'right_chain':['rjunction','right_mid','rc']}]
        with self.assertRaisesRegex(ValueError,'immutable|frozen'):
            reconcile_declared_interfaces(left,right,declarations,protected_face_ids={'left':[1]})


class IndependentMutableCavitySelection(unittest.TestCase):
    @staticmethod
    def stacked():
        v=np.array([[0.,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,10],[1,0,10],[1,1,10],[0,1,10]])
        t=np.array([[0,1,2],[0,2,3],[4,5,6],[4,6,7]])
        return {'vertices':v,'triangles':t,'branch_ids':np.array(['low','low','high','high']),
            'roles':np.zeros(4,int),'collision_enabled':np.ones(4,bool)}

    @staticmethod
    def registry():
        registry=SurfaceRegistry(activation_review={'reviewed':True})
        registry.register('actual_low_ground',np.array([[[-2.,-2,0],[4,-2,0],[-2,4,0]]]),
            branch_id='low_source',role='ground',record={'collisionType':'Visible Mesh Final','isRenderEnabled':False},
            evidence={'reviewed':True,'basis':'Finite geometric function review','reference':'independent source fixture'})
        return registry

    def test_explicit_lower_branch_replacement_does_not_remove_stacked_upper_geometry(self):
        mesh=self.stacked();before_v=mesh['vertices'].copy();before_t=mesh['triangles'].copy()
        plan,proof=mutable_reconstruction_plan(mesh,Polygon([[0,0],[1,0],[1,1],[0,1]]),self.registry(),
            ordinary_face_ids=[0,1],ordinary_branch_id='low')
        self.assertIsNotNone(plan)
        self.assertEqual(plan['removed_face_ids'].tolist(),[0,1])
        np.testing.assert_array_equal(mesh['vertices'],before_v);np.testing.assert_array_equal(mesh['triangles'],before_t)
        self.assertFalse(proof['other_branch_faces_removed'])
        self.assertFalse(proof['native_ready'])
        for node in plan['graph'].seal()['vertices']:
            if node['source']['immutable']:
                self.assertEqual(node['xyz'][2],0.)

    def test_unqualified_xy_selection_and_foreign_branch_seed_reject(self):
        mesh=self.stacked();demand=Polygon([[0,0],[1,0],[1,1],[0,1]])
        with self.assertRaisesRegex(ValueError,'branch|disposition'):
            mutable_reconstruction_plan(mesh,demand,self.registry())
        with self.assertRaisesRegex(ValueError,'branch|disposition'):
            mutable_reconstruction_plan(mesh,demand,self.registry(),ordinary_face_ids=[0,1],ordinary_branch_id='low',initial_faces=[2])

    def test_explicit_ordinary_label_cannot_override_actual_typed_branch_or_collision(self):
        demand=Polygon([[0,0],[1,0],[1,1],[0,1]])
        for field,value,pattern in [('roles',7,'finite 3D'),('collision_enabled',False,'Delegated|visual'),
                                    ('branch_ids','high','height branches')]:
            with self.subTest(field=field):
                mesh=self.stacked();mesh[field][0]=value
                with self.assertRaisesRegex(ValueError,pattern):
                    mutable_reconstruction_plan(mesh,demand,self.registry(),ordinary_face_ids=[0,1],ordinary_branch_id='low')

    def test_unrelated_source_height_is_not_a_new_cavity_height_authority(self):
        registry=SurfaceRegistry(activation_review={'reviewed':True})
        patch=registry.register('actual_steep_source',np.array([[[-2.,-2,90],[4,-2,120],[-2,4,90]]]),
            branch_id='source_slope',role='ground',record={'collisionType':'Visible Mesh Final','isRenderEnabled':False},
            evidence={'reviewed':True,'basis':'Finite geometric function review','reference':'independent source fixture'})
        before=patch.triangles.copy()
        plan,proof=mutable_reconstruction_plan(self.stacked(),Polygon([[0,0],[1,0],[1,1],[0,1]]),registry,
            ordinary_face_ids=[0,1],ordinary_branch_id='low')
        self.assertFalse(any(r['kind'].startswith('immutable_')for r in proof.get('witnesses',[])),
            'An unrelated finite source sheet above the same XY remains clearance, not a demanded soil height')
        if plan is not None:
            self.assertFalse(any(v['source'].get('immutable')for v in plan['graph'].seal()['vertices']))
        np.testing.assert_array_equal(patch.triangles,before)

    def test_actual_coincident_source_seam_keeps_its_incompatible_immutable_grade(self):
        registry=SurfaceRegistry(activation_review={'reviewed':True})
        patch=registry.register('coincident_source',np.array([[[-2.,-2,-10],[4,-2,20],[-2,4,-10]]]),
            branch_id='source_slope',role='ground',record={'collisionType':'Visible Mesh Final','isRenderEnabled':False},
            evidence={'reviewed':True,'basis':'Finite geometric function review','reference':'independent source fixture'})
        mesh=self.stacked();mesh['vertices'][:4,2]=5*mesh['vertices'][:4,0]
        before=patch.triangles.copy()
        plan,proof=mutable_reconstruction_plan(mesh,Polygon([[0,0],[1,0],[1,1],[0,1]]),registry,
            ordinary_face_ids=[0,1],ordinary_branch_id='low')
        self.assertIsNone(plan)
        self.assertTrue(any(r['kind']=='immutable_interface_requires_finite_3d_bank'for r in proof['witnesses']))
        self.assertFalse(proof['immutable_geometry_changed'])
        np.testing.assert_array_equal(patch.triangles,before)


class IndependentWholeNeighborReplacement(unittest.TestCase):
    def test_coarse_cavity_and_fine_retained_neighbor_share_actual_segments_and_metadata(self):
        v=np.array([[0.,0,0],[1,0,0],[1,1,0],[0,1,0],[2,0,0],[2,1,0],[1,.5,0]])
        t=np.array([[0,1,2],[0,2,3],[1,4,6],[4,5,6],[5,2,6]])
        geometry={'vertices':v,'triangles':t,'owners':np.array([0,0,1,1,1]),'roles':np.zeros(5,int),
            'parent_triangle':np.arange(5),'collision_enabled':np.array([True,True,True,False,True]),
            'branch_ids':np.array(['cavity','cavity','neighbor_branch','neighbor_branch','neighbor_branch'])}
        before_v=v.copy();before_t=t.copy()
        g=CommonBoundaryGraph('6'*64)
        for i,p in enumerate(v[:4]):
            g.add_vertex('graph/'+str(i),p,fixed_height=i in(1,2),source={'immutable':False})
        for i,(a,b,neighbors)in enumerate([(0,1,[]),(1,2,[2,4]),(2,3,[]),(3,0,[])]):
            g.add_interface('edge/'+str(i),['graph/'+str(a),'graph/'+str(b)],branches=['soil'],
                source={'retained_generated_neighbor_faces':neighbors,'immutable':False})
        g.add_domain('soil','soil',[[('edge/'+str(i),True)for i in range(4)]])
        plan={'graph':g,'removed_face_ids':np.array([0,1]),'region':Polygon(v[:4,:2])}
        output,proof=rebuild_mutable_neighborhood(geometry,plan,lambda branch,p:np.zeros(len(p)))
        self.assertTrue(proof['construction_qualified']);self.assertFalse(proof['all_global_gates_qualified'])
        np.testing.assert_array_equal(geometry['vertices'],before_v);np.testing.assert_array_equal(geometry['triangles'],before_t)
        retained=output['input_face']>=0
        for field in ('owners','roles','parent_triangle','collision_enabled'):
            np.testing.assert_array_equal(output[field][retained],geometry[field][output['input_face'][retained]])
        np.testing.assert_array_equal(output['branch_ids'][retained],geometry['branch_ids'][output['input_face'][retained]])
        self.assertEqual(set(output['input_face'][retained]),{2,3,4})
        incidence=edge_incidence(output['triangles']);lookup={str(k):i for i,k in enumerate(output['vertex_ids'])}
        self.assertEqual(len(proof['common_interfaces']['interfaces']),1)
        common=proof['common_interfaces']['interfaces'][0]['vertex_ids']
        self.assertEqual(len(common),3)
        for a,b in zip(common,common[1:]):
            key=tuple(sorted((lookup[a],lookup[b])));rows=incidence[key]
            self.assertEqual(len(rows),2)
            directed=[(int(x),int(y))for i in rows for x,y in zip(output['triangles'][i],np.roll(output['triangles'][i],-1))
                if tuple(sorted((int(x),int(y))))==key]
            self.assertEqual(directed[0],directed[1][::-1])


class IndependentNonzeroBoundaryIntervals(unittest.TestCase):
    def test_short_authored_ring_edge_is_topology_not_a_contact_tolerance_waiver(self):
        delta=5e-8
        polygon=Polygon([[0.,0.],[delta,0.],[1,0],[1,1],[0,1]])
        rows=boundary_contract(polygon,[],polygon,topology_complete=True)
        self.assertTrue(any(np.array_equal(r['xy_m'],[[0.,0.],[delta,0.]])for r in rows))
        for row,following in zip(rows,rows[1:]+rows[:1]):
            np.testing.assert_array_equal(row['xy_m'][1],following['xy_m'][0])
        self.assertTrue(all(not r['branches']for r in rows))

    def test_small_finite_facet_cut_interval_remains_explicit(self):
        delta=5e-8
        polygon=Polygon([[0.,0.],[1,0],[1,1],[0,1]])
        facet=np.array([[[.5,0.,2.],[.5+delta,0,2],[.5,-1,2]]])
        rows=boundary_contract(polygon,[('explicit_finite_reference',facet,[42],False)],polygon,topology_complete=True)
        tiny=[r for r in rows if np.array_equal(r['xy_m'],[[.5,0.],[.5+delta,0.]])]
        self.assertEqual(len(tiny),1)
        self.assertTrue(any(s['identity']==42 for b in tiny[0]['branches']for s in b['supports']))
        self.assertGreater(tiny[0]['length_m'],0.)
        for row,following in zip(rows,rows[1:]+rows[:1]):
            np.testing.assert_array_equal(row['xy_m'][1],following['xy_m'][0])


class IndependentDerivedSourceContacts(unittest.TestCase):
    @staticmethod
    def row(height,facet,branch='source_branch'):
        return {'points':np.array([[2.,3.,height],[2.,3.,height]]),
            'contact_source_supports':[{'identity':{'branch_id':branch,'facet_id':facet},
                'endpoint_provenance':[{'kind':'finite_source_edge_interpolation'}]*2}]}

    def test_one_declared_derived_contact_is_deterministic_without_moving_inputs(self):
        import copy
        a=self.row(10.+5e-8,0);b=self.row(10.,5);before=copy.deepcopy((a,b))
        common,proof=common_source_contact(a,b)
        reverse,_=common_source_contact(b,a)
        np.testing.assert_array_equal(common,reverse)
        self.assertEqual(common[2],a['points'][1,2], 'Authority follows provenance; it is not lowest/highest sampling')
        np.testing.assert_array_equal(a['points'],before[0]['points']);np.testing.assert_array_equal(b['points'],before[1]['points'])
        self.assertLessEqual(proof['maximum_contact_residual_m'],1e-7)
        self.assertFalse(proof['source_payloads_moved']or proof['original_vertex_identities_merged'])

    def test_contact_bound_does_not_authorize_xy_welding_or_separate_height_branches(self):
        a=self.row(10.,0);b=self.row(10.+5e-8,5,branch='another_branch')
        self.assertIsNone(common_source_contact(a,b))
        b=self.row(10.+5e-8,5);b['points'][0,0]+=1e-12
        self.assertIsNone(common_source_contact(a,b))
        b=self.row(10.+2e-7,5)
        self.assertIsNone(common_source_contact(a,b))

    def test_invalid_contact_bound_cannot_bypass_separate_height_rejection(self):
        a=self.row(10.,0);b=self.row(11.,5)
        for bound in (np.nan,np.inf,0.,-1.):
            with self.subTest(bound=bound),self.assertRaises(ValueError):
                common_source_contact(a,b,contact_bound_m=bound)

    def test_exact_source_vertex_takes_precedence_over_a_derived_contact(self):
        a=self.row(10.+5e-8,0);b=self.row(10.,5)
        b['contact_source_supports'][0]['endpoint_provenance']=[
            {'kind':'exact_source_vertex','source_xyz_m':[2.,3.,10.]}for _ in range(2)]
        common,proof=common_source_contact(a,b)
        np.testing.assert_array_equal(common,[2.,3.,10.])
        self.assertTrue(proof['exact_source_vertex_retained'])

    def test_distinct_exact_source_vertices_cannot_be_canonicalized_as_derived_contacts(self):
        a=self.row(10.+5e-8,0);b=self.row(10.,5)
        for row in (a,b):
            row['contact_source_supports'][0]['endpoint_provenance']=[
                {'kind':'exact_source_vertex','source_xyz_m':row['points'][i].tolist()}for i in range(2)]
        self.assertIsNone(common_source_contact(a,b))


if __name__ == '__main__':
    unittest.main()
