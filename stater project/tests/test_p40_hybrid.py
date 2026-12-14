import sys,unittest
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40_hybrid import (normalize_descendant,graph_from_boundary_rows,design_domain_graph,bind_component_edges,
                        mutable_reconstruction_plan,rebuild_mutable_neighborhood,boundary_feasibility,common_source_contact,reconcile_generated_domain_rings)
from p40_components import FiniteComponent

def mesh(v,t):
    return {'vertices':np.array(v,float),'triangles':np.array(t,int),
        'owners':np.zeros(len(t),int),'roles':np.zeros(len(t),int),
        'parent_triangle':np.arange(len(t)),'collision_enabled':np.ones(len(t),bool)}

class HybridProduction(unittest.TestCase):
    def test_missing_mutable_3d_neighbor_is_blocked_before_solving_then_jointly_reconstructed(self):
        from p40_interfaces import CommonBoundaryGraph
        data=mesh([[0,0,0],[1,0,0],[0,1,0],[1,1,0]],[[0,1,2],[1,3,2]])
        data['roles'][1]=5
        def graph(include_neighbor):
            g=CommonBoundaryGraph('7'*64)
            for key,point in zip('abc',data['vertices'][:3]):g.add_vertex(key,point,source={'immutable':False})
            for key,ends in(('ab','ab'),('bc','bc'),('ca','ca')):
                g.add_interface(key,list(ends),branches=['soil'],source={
                    'retained_generated_neighbor_faces':[1]if include_neighbor and key=='bc'else[]})
            g.add_domain('soil','soil',[[('ab',True),('bc',True),('ca',True)]])
            return g
        plan={'graph':graph(False),'removed_face_ids':np.array([0]),'region':Polygon(data['vertices'][:3,:2])}
        output,proof=rebuild_mutable_neighborhood(data,plan,lambda branch,p:np.zeros(len(p)))
        self.assertIsNone(output);self.assertFalse(proof['solver_started'])
        self.assertEqual(proof['required_mutable_frontier']['missing_physical_interfaces'],1)
        self.assertFalse(proof['required_mutable_frontier']['generated_neighbor_controls_are_immutable'])
        plan['graph']=graph(True)
        output,proof=rebuild_mutable_neighborhood(data,plan,lambda branch,p:np.zeros(len(p)))
        self.assertTrue(proof['construction_qualified']);self.assertTrue(proof['required_mutable_frontier']['construction_scope_complete'])
        self.assertEqual(set(output['roles']),{0,5})
        self.assertEqual(len(output['triangles']),2)

    def test_only_free_voids_outside_new_soil_domain_can_be_retired(self):
        def ring(points,hard=False,neighbors=()):
            p=np.c_[points,np.zeros(len(points))]
            return [{'points':np.array([a,b]),'immutable':hard,'neighbor_faces':list(neighbors),
                'contact_source_supports':[]}for a,b in zip(p,np.roll(p,-1,axis=0))]
        outer=ring([[0,0],[1,0],[1,1],[0,1]])
        outside=ring([[2,2],[2.001,2],[2,2.001]])
        kept,proof=reconcile_generated_domain_rings([((0,0),outer),((0,1),outside)])
        self.assertEqual(len(kept),1);self.assertEqual(len(proof['retired_free_generated_voids']),1)
        for protected in (ring([[2,2],[2.001,2],[2,2.001]],hard=True),
                          ring([[2,2],[2.001,2],[2,2.001]],neighbors=[42]),
                          ring([[.5,.5],[2,.5],[.5,2]])):
            kept,proof=reconcile_generated_domain_rings([((0,0),outer),((0,1),protected)])
            self.assertFalse(proof['retired_free_generated_voids']);self.assertTrue(proof['unresolved_joint_interfaces'])

    def test_one_declared_contact_sample_does_not_move_or_merge_source_sheets(self):
        def row(p,identity):return {'points':np.array(p,float),'contact_source_supports':[{'identity':identity}]}
        a=row([[0,0,1],[1,0,1]],{'surface_id':'road','facet_id':2,'branch_id':'frozen'})
        b=row([[1,0,1+4e-8],[2,0,1]],{'surface_id':'road','facet_id':3,'branch_id':'frozen'})
        before=[a['points'].copy(),b['points'].copy()]
        p,proof=common_source_contact(a,b)
        np.testing.assert_array_equal(p,[1,0,1])
        self.assertLess(proof['maximum_contact_residual_m'],proof['contact_bound_m'])
        self.assertFalse(proof['original_vertex_identities_merged'])
        for r,v in zip((a,b),before):np.testing.assert_array_equal(r['points'],v)
        b['points'][0,2]=1.01
        self.assertIsNone(common_source_contact(a,b))
        b['points'][0,2]=1+4e-8;b['contact_source_supports'][0]['identity']['branch_id']='other_sheet'
        self.assertIsNone(common_source_contact(a,b))
        b['contact_source_supports'][0]['identity']['branch_id']='frozen';b['points'][0,0]+=1e-8
        self.assertIsNone(common_source_contact(a,b),'No proximity welding across distinct XY')

    def test_complete_mutable_neighbor_is_replaced_not_merely_unfixed(self):
        from p40_surfaces import SurfaceRegistry
        v=np.array([[x,y,5. if(x,y)==(1,1)else 0.]for y in range(3)for x in range(3)])
        t=np.array([[a,b,c]for y in range(2)for x in range(2)
                    for a,b,c in [(3*y+x,3*y+x+1,3*y+x+4),(3*y+x,3*y+x+4,3*y+x+3)]])
        data=mesh(v,t);data['branch_ids']=np.repeat('ordinary',len(t))
        before_v=v.copy();before_t=t.copy()
        registry=SurfaceRegistry(activation_review={'reviewed':True})
        plan,planning=mutable_reconstruction_plan(data,Polygon([[.1,.1],[1.9,.1],[1.9,1.9],[.1,1.9]]),registry,
            ordinary_face_ids=np.arange(len(t)),ordinary_branch_id='ordinary')
        self.assertTrue(planning['construction_domain_determined_before_triangulation'])
        rebuilt,proof=rebuild_mutable_neighborhood(data,plan,lambda branch,p:np.zeros(len(p)))
        self.assertTrue(proof['construction_qualified'])
        self.assertEqual(proof['removed_generated_faces'],list(range(8)))
        self.assertTrue(np.all(rebuilt['input_face']==-1),'Old steep neighbors must not survive as unchanged facets')
        q=rebuilt['vertices'][rebuilt['triangles']];n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
        self.assertTrue(np.all(np.linalg.norm(n[:,:2],axis=1)<=abs(n[:,2])*(1+1e-7)))
        np.testing.assert_array_equal(data['vertices'],before_v);np.testing.assert_array_equal(data['triangles'],before_t)

    def test_preflight_names_mutable_neighbors_instead_of_immutable_source_failure(self):
        from p40_interfaces import CommonBoundaryGraph
        graph=CommonBoundaryGraph('a'*64)
        for key,p in zip('abc',[[0,0,0],[1,0,5],[0,1,0]]):
            graph.add_vertex(key,p,fixed_height=True,source={'remaining_neighbor_faces':[42]})
        graph.add_interface('rim',list('abca'),branches=['ordinary'])
        graph.add_domain('soil','ordinary',[[('rim',True)]])
        preflight=boundary_feasibility(graph)
        self.assertFalse(preflight['passed']);self.assertEqual(preflight['absorb_generated_faces'],[42])
        self.assertFalse(preflight['optimizer_started'])

    def test_numeric_tail_aliases_are_distinct_not_source_deformations(self):
        ancestor=mesh([[0,0,0],[1,0,0],[0,1,0]],[[0,1,2]])
        current=mesh([[0,0,0],[1,0,0],[0,1,0],[-1,0,0]],[[0,1,2],[0,2,3]])
        descendant=mesh([[0,0,0],[1,0,0],[0,1,0],[1,1,0]],[[0,1,2],[1,3,2]])
        out,r=normalize_descendant(ancestor,current,descendant)
        np.testing.assert_array_equal(out['vertices'][3],[-1,0,0])
        np.testing.assert_array_equal(out['vertices'][4],[1,1,0])
        np.testing.assert_array_equal(out['triangles'],[[0,1,2],[0,2,3],[1,4,2]])
        self.assertEqual(r['numeric_tail_aliases_prevented'],1)

    def test_already_replaced_ancestor_is_not_silently_removed(self):
        ancestor=mesh([[0,0,0],[1,0,0],[0,1,0]],[[0,1,2]])
        current=mesh([[0,0,0],[1,0,0],[0,1,0],[.2,.2,0]],[[0,1,3],[1,2,3],[2,0,3]])
        descendant=mesh([[0,0,0],[1,0,0],[0,1,0],[.3,.3,0]],[[0,1,3],[1,2,3],[2,0,3]])
        with self.assertRaisesRegex(ValueError,'already-reconstructed'):normalize_descendant(ancestor,current,descendant)

    def test_regional_graph_does_not_choose_highest_branch_or_invent_missing_ground(self):
        poly=Polygon([[0,0],[1,0],[0,1]])
        rows=[{'component':0,'ring':0,'xy_m':[[0,0],[1,0]],'branches':[
            {'height_endpoints_m':[0,0]},{'height_endpoints_m':[5,5]}]}]
        graph,report=graph_from_boundary_rows(rows,[poly],'a'*64)
        self.assertEqual(graph.seal()['domains'],[])
        self.assertEqual(report['unresolved_interfaces'][0]['finite_height_branches'],2)
        rows[0]['branches']=[]
        _,report=graph_from_boundary_rows(rows,[poly],'a'*64)
        self.assertEqual(report['unresolved_interfaces'][0]['consequence'],'Missing support')

    def test_free_design_frontier_does_not_claim_source_support(self):
        poly=Polygon([[0,0],[1,0],[1,1],[0,1]])
        points=np.array(poly.exterior.coords);rows=[]
        for i in range(4):
            rows.append({'component':0,'ring':0,'xy_m':points[i:i+2].tolist(),'branches':[
                {'height_endpoints_m':[0,0],'supports':[{'kind':'actual_generated_soil_interface','identity':i}]}]if i<2 else[]})
        graph,report=design_domain_graph(rows,[poly],'a'*64)
        self.assertEqual(len(graph.seal()['domains']),1)
        self.assertFalse(report['domains'][0]['physical_integration_qualified'])
        self.assertFalse(any(v['fixed_height']or v['protected']for v in graph.seal()['vertices']))
        self.assertEqual(report['domains'][0]['generated_neighbor_faces_requiring_reconstruction'],[0,1])

    def test_common_edge_binding_is_exact_and_not_a_point_weld(self):
        from p40_interfaces import CommonBoundaryGraph
        graph=CommonBoundaryGraph('a'*64)
        for k,p in zip('abc',[[0,0,0],[1,0,0],[0,1,0]]):graph.add_vertex(k,p,protected=True)
        graph.add_interface('boundary',list('abca'),branches=['soil'])
        # A long ring is intentionally not an implied full-edge binding.
        graph.add_domain('soil','soil',[[('boundary',True)]])
        component=FiniteComponent.from_selection(np.array([[1.,0,0],[0,1,0],[1,1,0]]),np.array([[0,2,1]]),[0],
            component_id='bank',branch_id='bank',source_geometry_sha256='b'*64,local_qualification={},source_vertex_ids=['B','C','D'])
        _,r=bind_component_edges(graph,[component]);self.assertEqual(r['vertex_bindings'],{})
        small=CommonBoundaryGraph('a'*64)
        for k,p in zip('abc',[[0,0,0],[1,0,0],[0,1,0]]):small.add_vertex(k,p,protected=True)
        for k,ids in [('ab',['a','b']),('bc',['b','c']),('ca',['c','a'])]:small.add_interface(k,ids,branches=['soil'])
        small.add_domain('soil','soil',[[('ab',True),('bc',True),('ca',True)]])
        shared,r=bind_component_edges(small,[component])
        self.assertEqual(r['vertex_bindings'],{'b':'B','c':'C'})
        self.assertEqual(r['coordinates_moved'],0)
        self.assertTrue(all(v['protected']for v in shared.seal()['vertices']))

if __name__=='__main__':unittest.main()
