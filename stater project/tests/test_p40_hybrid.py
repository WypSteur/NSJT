import sys,unittest
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40_hybrid import normalize_descendant,graph_from_boundary_rows,design_domain_graph,bind_component_edges
from p40_components import FiniteComponent

def mesh(v,t):
    return {'vertices':np.array(v,float),'triangles':np.array(t,int),
        'owners':np.zeros(len(t),int),'roles':np.zeros(len(t),int),
        'parent_triangle':np.arange(len(t)),'collision_enabled':np.ones(len(t),bool)}

class HybridProduction(unittest.TestCase):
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
                {'height_endpoints_m':[0,0],'supports':[{'kind':'actual_generated_soil_interface'}]}]if i<2 else[]})
        graph,report=design_domain_graph(rows,[poly],'a'*64)
        self.assertEqual(len(graph.seal()['domains']),1)
        self.assertFalse(report['domains'][0]['physical_integration_qualified'])
        self.assertEqual(sum(not v['fixed_height']for v in graph.seal()['vertices']),1)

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
