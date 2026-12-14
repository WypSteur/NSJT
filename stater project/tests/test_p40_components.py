"""Finite 3D component reuse without scalar projection or implicit welding."""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40_components import (FiniteComponent,attach_component,qualify_boundary,
                            finite_cap_check,hybrid_interface_contract,orient_component_to_interfaces,
                            component_boundary_graph,construct_common_interface,reconcile_declared_interfaces,edge_incidence)
from p40_surfaces import SurfaceRegistry
from p40_interfaces import CommonBoundaryGraph

SHA='1'*64
ACTIVE={'collisionType':'Visible Mesh Final','isRenderEnabled':False}
PROOF={'reviewed':True,'basis':'Finite geometric function review','reference':'actual fixture'}


def component(v=None,t=None,ids=None):
    v=np.array([[1.,0.,0.],[1.,1.,0.],[0.,1.,0.]])if v is None else np.asarray(v,float)
    t=np.array([[0,1,2]])if t is None else np.asarray(t,int)
    return FiniteComponent.from_selection(v,t,np.arange(len(t)),component_id='fixture',branch_id='bank',
        source_geometry_sha256=SHA,local_qualification={'qualified':True,'scope':'Local only'},source_vertex_ids=ids)


def regional():return {'vertices':np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]]),
    'triangles':np.array([[0,1,2]]),'vertex_ids':np.array(['a','b','c'])}


class ComponentTests(unittest.TestCase):
    @staticmethod
    def interface_side(stations,side=1.,*,height=0.,prefix='a',vertical=False):
        # A fan whose finite interface is actually present in indexed topology.
        q=np.array([[s,0.,height]for s in stations]+[[.5,side,height]])
        if vertical:q=q[:,[0,2,1]]
        t=np.array([[i,i+1,len(stations)]for i in range(len(stations)-1)])
        return {'vertices':q,'triangles':t,'vertex_ids':[prefix+str(i)for i in range(len(q))],
                'face_attributes':{'material':[prefix]*len(t),'collision':[True]*len(t)},
                'branch_ids':[prefix+'-branch']*len(t)}

    def test_common_subdivision_retriangulates_both_generated_sides(self):
        a=self.interface_side([0.,.5,1.],prefix='a');b=self.interface_side([0.,.25,.75,1.],-1.,prefix='b')
        aa,bb,proof=construct_common_interface(a,b,interface_id='join',branch_id='ground',
            left_chain=a['vertex_ids'][:-1],right_chain=b['vertex_ids'][:-1])
        self.assertEqual(proof['subdivision_segments'],4);self.assertEqual(len(aa['triangles']),4);self.assertEqual(len(bb['triangles']),4)
        self.assertTrue(proof['shared_xyz_exact']);self.assertTrue(proof['left']['retriangulated_input_faces'])
        self.assertTrue(proof['right']['retriangulated_input_faces'])
        self.assertEqual(len(aa['face_attributes']['material']),4);self.assertTrue(all(aa['face_attributes']['collision']))
        for mesh in(aa,bb):
            lookup={key:i for i,key in enumerate(mesh['vertex_ids'])};edges=edge_incidence(mesh['triangles'])
            for x,y in zip(proof['vertex_ids'][:-1],proof['vertex_ids'][1:]):
                self.assertEqual(len(edges[tuple(sorted((lookup[x],lookup[y])))]),1)
        for key in('vertices','triangles'):self.assertFalse(np.shares_memory(aa[key],a[key]))
        _,_,again=construct_common_interface(a,b,interface_id='join',branch_id='ground',
            left_chain=a['vertex_ids'][:-1],right_chain=b['vertex_ids'][:-1])
        self.assertEqual(proof,again)

    def test_common_interface_handles_vertical_curve_and_reverse_order(self):
        a=self.interface_side([0.,.5,1.],vertical=True,prefix='a')
        b=self.interface_side([0.,.25,1.],-1.,vertical=True,prefix='b')
        aa,bb,proof=construct_common_interface(a,b,interface_id='vertical',branch_id='bank',
            left_chain=a['vertex_ids'][:-1],right_chain=list(reversed(b['vertex_ids'][:-1])))
        self.assertTrue(proof['shared_xyz_exact']);self.assertEqual(len(aa['triangles']),3);self.assertEqual(len(bb['triangles']),3)
        self.assertTrue(all(aa['vertices'][i,1]==0 for i in range(len(aa['vertices']))))

    def test_common_interface_never_binds_different_height_branches(self):
        a=self.interface_side([0.,1.],prefix='a');b=self.interface_side([0.,1.],-1.,height=3.,prefix='b')
        with self.assertRaisesRegex(ValueError,'same finite 3D curve'):
            construct_common_interface(a,b,interface_id='join',branch_id='ground',left_chain=['a0','a1'],right_chain=['b0','b1'])

    def test_common_interface_preserves_protected_source_anchor_and_unrelated_vertices(self):
        a=self.interface_side([0.,1.],prefix='a');b=self.interface_side([0.,.5,1.],-1.,prefix='b')
        aa,bb,proof=construct_common_interface(a,b,interface_id='join',branch_id='ground',
            left_chain=['a0','a1'],right_chain=['b0','b1','b2'],protected_vertex_ids={'left':['a0']})
        self.assertEqual(proof['vertex_ids'][0],'a0');self.assertEqual(aa['vertex_ids'][2],'a2')
        np.testing.assert_equal(aa['vertices'][0],a['vertices'][0]);np.testing.assert_equal(aa['vertices'][2],a['vertices'][2])
        self.assertTrue(proof['left']['protected_anchors_preserved'])
        with self.assertRaisesRegex(ValueError,'immutable'):
            construct_common_interface(a,b,interface_id='join',branch_id='ground',
                left_chain=['a0','a1'],right_chain=['b0','b1','b2'],protected_face_ids={'left':[0]})

    def test_common_interface_requires_full_edge_coverage(self):
        a=self.interface_side([0.,1.],prefix='a');b=self.interface_side([.25,.75],-1.,prefix='b')
        with self.assertRaisesRegex(ValueError,'coverage'):
            construct_common_interface(a,b,interface_id='join',branch_id='ground',left_chain=['a0','a1'],right_chain=['b0','b1'])

    def test_common_interface_cannot_cut_across_a_3d_bend(self):
        a={'vertices':np.array([[0.,0.,0.],[.5,0,.5],[1,0,0],[.5,1,.5]]),'triangles':np.array([[0,1,3],[1,2,3]]),'vertex_ids':['a','b','c','d']}
        b=self.interface_side([0.,1.],-1.,prefix='b')
        with self.assertRaisesRegex(ValueError,'bend'):
            construct_common_interface(a,b,interface_id='join',branch_id='bank',left_chain=['a','b','c'],right_chain=['b0','b1'])

    def test_declared_neighbor_derivation_preserves_original_face_lineage(self):
        a=self.interface_side([0.,.5,1.],prefix='a');b=self.interface_side([0.,.25,.75,1.],-1.,prefix='b')
        b['face_parent_indices']=np.array([41,42,43])
        aa,bb,proof=reconcile_declared_interfaces(a,b,[{'interface_id':'join','branch_id':'ground',
            'left_chain':['a0','a1','a2'],'right_face_ids':[41,42,43]}])
        self.assertTrue(proof['all_declared_common_subdivisions_constructed'])
        self.assertEqual(len(bb['triangles']),4);self.assertEqual(bb['face_parent_indices'].tolist(),[41,42,42,43])
        self.assertEqual(proof['interfaces'][0]['neighbor_nomination']['nominated_parent_faces'],[41,42,43])
        self.assertEqual(aa['vertex_ids'][:3].tolist(),a['vertex_ids'][:3])

    def test_declared_neighbor_partialedge_must_expand_or_group_domain(self):
        a=self.interface_side([.25,.75],prefix='a');b=self.interface_side([0.,1.],-1.,prefix='b')
        with self.assertRaisesRegex(ValueError,'full finite 3D interface coverage'):
            reconcile_declared_interfaces(a,b,[{'interface_id':'join','branch_id':'ground','left_chain':['a0','a1'],'right_face_ids':[0]}])

    def test_shared_junction_ids_survive_sequential_declared_interfaces(self):
        a=self.interface_side([0.,.5,1.],prefix='a');b=self.interface_side([0.,.25,.5,.75,1.],-1.,prefix='b')
        aa,bb,proof=reconcile_declared_interfaces(a,b,[
            {'interface_id':'first','branch_id':'ground','left_chain':['a0','a1'],'right_face_ids':[0,1]},
            {'interface_id':'second','branch_id':'ground','left_chain':['a1','a2'],'right_face_ids':[2,3]}])
        common=set(aa['vertex_ids'])&set(bb['vertex_ids'])
        for row in proof['interfaces']:self.assertTrue(set(row['vertex_ids'])<=common)
        self.assertEqual(proof['interfaces'][0]['vertex_ids'][-1],proof['interfaces'][1]['vertex_ids'][0])
        self.assertEqual(len(aa['triangles']),4);self.assertEqual(len(bb['triangles']),4)

    def test_generated_rewinding_preserves_coordinates_and_attributes(self):
        v=np.array([[1.,0.,0.],[1,1,0],[0,1,0]])
        c=FiniteComponent.from_selection(v,np.array([[0,2,1]]),[0],component_id='rewind',branch_id='soil',
            source_geometry_sha256=SHA,local_qualification={},face_attributes={'collision':[True],'material':['original']})
        result,report=orient_component_to_interfaces(c,regional(),{c.vertex_ids[0]:'b',c.vertex_ids[2]:'c'})
        self.assertTrue(report['orientation_qualified']);self.assertEqual(report['flipped_faces'],1)
        np.testing.assert_equal(result.vertices,c.vertices);self.assertEqual(result.face_attributes,c.face_attributes)
        proof=qualify_boundary(result,regional(),bindings={c.vertex_ids[0]:'b',c.vertex_ids[2]:'c'})
        self.assertEqual(proof['status_counts']['Exact shared 3D regional edge'],1)

    def test_incompatible_retained_winding_demands_reject(self):
        c=component([[0,0,0],[1,0,0],[1,1,0],[0,1,0]],[[0,1,2],[0,2,3]])
        r={'vertices':np.array([[0.,0,0],[1,0,0],[1,1,0],[0,1,0],[.5,-1,0],[.5,2,0]]),
           'triangles':np.array([[0,1,4],[3,2,5]]),'vertex_ids':['a','b','c','d','e','f']}
        result,report=orient_component_to_interfaces(c,r,dict(zip(c.vertex_ids,['a','b','c','d'])))
        self.assertIsNone(result);self.assertFalse(report['orientation_qualified'])

    def test_selected_component_is_not_whole_artifact(self):
        v=np.array([[0.,0.,0.],[1,0,0],[0,1,0],[10,10,10],[11,10,10],[10,11,10]])
        c=FiniteComponent.from_selection(v,np.array([[0,1,2],[3,4,5]]),[1],component_id='selected',branch_id='one',
            source_geometry_sha256=SHA,local_qualification={'qualified':True})
        self.assertEqual(len(c.triangles),1);self.assertEqual(c.source_face_indices,(1,))
        np.testing.assert_equal(c.vertices,v[3:]);self.assertFalse(c.contract()['whole_boundary_qualified'])

    def test_folded_3d_component_needs_no_heightfield(self):
        c=component([[0,0,0],[1,0,0],[0,1,0],[0,0,1]],[[0,1,2],[0,3,1]])
        self.assertEqual(len(c.triangles),2)
        self.assertFalse(c.contract()['scalar_heightfield_required'])
        self.assertEqual(c.contract()['nonmanifold_edges'],[])
        graph=component_boundary_graph(SHA,c).seal()
        self.assertEqual(graph['domains'][0]['role'],'rocky_boundary')
        self.assertTrue(all(v['fixed_height']for v in graph['vertices']))
        self.assertFalse(any(v['protected']for v in graph['vertices']))
        companion=hybrid_interface_contract(c,graph)
        self.assertEqual(len(companion['shared_interfaces']),1)
        self.assertFalse(companion['scalar_grade_limit_applicable'])

    def test_explicit_exact_attachment_preserves_regional(self):
        r=regional();c=component();bindings={c.vertex_ids[0]:'b',c.vertex_ids[2]:'c'}
        mesh,proof=attach_component(r,c,bindings)
        self.assertEqual(len(mesh['vertices']),4);self.assertEqual(len(mesh['triangles']),2)
        np.testing.assert_equal(mesh['vertices'][:3],r['vertices']);np.testing.assert_equal(mesh['triangles'][:1],r['triangles'])
        self.assertEqual(proof['status_counts']['Exact shared 3D regional edge'],1)
        self.assertEqual(proof['unresolved_edges'],2)
        self.assertFalse(proof['complete_finite_boundary_qualified'])

    def test_nearby_xyz_never_welded(self):
        c=component([[1+1e-12,0,0],[1,1,0],[0,1,0]])
        with self.assertRaises(ValueError):attach_component(regional(),c,{c.vertex_ids[0]:'b',c.vertex_ids[2]:'c'})

    def test_duplicate_existing_identity_requires_explicit_binding(self):
        c=component(ids=['b','d','c'])
        with self.assertRaises(ValueError):attach_component(regional(),c,{})

    def test_component_namespace_prevents_unrelated_index_alias(self):
        c=component();v=np.array([[1.,0,0],[1,1,0],[0,1,0]])
        d=FiniteComponent.from_selection(v,np.array([[0,1,2]]),[0],component_id='other',branch_id='bank',
            source_geometry_sha256='2'*64,local_qualification={})
        self.assertFalse(set(c.vertex_ids)&set(d.vertex_ids))

    def test_retained_face_duplicate_is_not_silently_removed(self):
        r=regional();c=component(r['vertices'],r['triangles'])
        with self.assertRaises(ValueError):attach_component(r,c,dict(zip(c.vertex_ids,r['vertex_ids'])))

    def test_orientation_conflict_not_qualified(self):
        c=component(t=[[0,2,1]]);proof=qualify_boundary(c,regional(),bindings={c.vertex_ids[0]:'b',c.vertex_ids[2]:'c'})
        self.assertEqual(proof['status_counts']['Shared edge orientation conflict'],1)

    def test_finite_source_contact_is_not_global_acceptance(self):
        c=component();r={'vertices':np.empty((0,3)),'triangles':np.empty((0,3),int),'vertex_ids':[]}
        registry=SurfaceRegistry(activation_review={'reviewed':True})
        source=registry.register('ground',np.array([[[-1,-1,0],[4,-1,0],[-1,4,0]]]),branch_id='ground',role='ground',record=ACTIVE,evidence=PROOF)
        proof=qualify_boundary(c,r,registry=registry,source_surface_ids=[source.surface_id])
        self.assertTrue(proof['complete_finite_boundary_qualified']);self.assertFalse(proof['native_ready'])
        self.assertEqual(proof['status_counts']['Finite reviewed source contact'],3)

    def test_inactive_source_cannot_cover_boundary(self):
        registry=SurfaceRegistry(activation_review={'reviewed':True})
        source=registry.register('disabled',np.array([[[-1,-1,0],[4,-1,0],[-1,4,0]]]),branch_id='x',role='ground',record={'collisionType':'None'},evidence=PROOF)
        with self.assertRaises(ValueError):qualify_boundary(component(),regional(),registry=registry,source_surface_ids=[source.surface_id])

    def test_finite_cap_does_not_extrapolate_or_ignore_vertical_component(self):
        registry=SurfaceRegistry(activation_review={'reviewed':True})
        cap=registry.register('cap',np.array([[[0,0,0],[2,0,0],[0,2,0]]]),branch_id='cap',role='foundation',record=ACTIVE,evidence=PROOF)
        outside=component([[10,10,3],[11,10,3],[10,11,3]])
        result=finite_cap_check(outside,registry,[cap.surface_id]);self.assertEqual(result['finite_overlap_checks'],0)
        vertical=component([[.2,.2,-1],[.2,.2,1],[.2,.8,-1]])
        result=finite_cap_check(vertical,registry,[cap.surface_id])
        self.assertFalse(result['finite_caps_passed']);self.assertAlmostEqual(result['maximum_above_cap_m'],1.)

    def test_hybrid_companion_does_not_require_finite_scalar_domain(self):
        c=component(ids=['b','d','c']);g=CommonBoundaryGraph(SHA)
        for key,p in zip(['a','b','c'],regional()['vertices']):g.add_vertex(key,p)
        g.add_interface('ab',['a','b'],branches=['soil']);g.add_interface('bc',['b','c'],branches=['soil']);g.add_interface('ca',['c','a'],branches=['soil'])
        g.add_domain('ordinary','soil',[[('ab',True),('bc',True),('ca',True)]])
        report=hybrid_interface_contract(c,g.seal())
        self.assertEqual([r['interface_id']for r in report['shared_interfaces']],['bc'])
        self.assertTrue(report['remaining_boundary_disposition_required'])

    def test_shared_ids_cannot_promote_interior_component_edge(self):
        c=component([[0,0,0],[1,0,0],[1,1,0],[0,1,0]],[[0,1,2],[0,2,3]],ids=['a','b','c','d'])
        g=CommonBoundaryGraph(SHA)
        for key,p in zip(c.vertex_ids,c.vertices):g.add_vertex(key,p)
        for name,ids in [('ac',['a','c']),('cd',['c','d']),('da',['d','a'])]:g.add_interface(name,ids,branches=['soil'])
        g.add_domain('ordinary','soil',[[('ac',True),('cd',True),('da',True)]])
        with self.assertRaises(ValueError):hybrid_interface_contract(c,g.seal())


if __name__=='__main__':unittest.main()
