"""Finite topology noding is independent of metric contact acceptance."""
from pathlib import Path
import sys
import unittest

import numpy as np
import shapely

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r7_domains import boundary_contract,_stable_finite_height,coalesce_generated_boundary


class CompleteBoundaryTests(unittest.TestCase):
    def test_complete_mode_retains_every_nonzero_ring_interval(self):
        delta=5e-8
        polygon=shapely.Polygon([[0.,0.],[delta,0],[1,0],[1,1],[0,1]])
        rows=boundary_contract(polygon,[],polygon,topology_complete=True)
        self.assertEqual(len(rows),5)
        for row,following in zip(rows,rows[1:]+rows[:1]):
            np.testing.assert_array_equal(row['xy_m'][1],following['xy_m'][0])
        self.assertEqual(rows[0]['length_m'],delta)
        self.assertTrue(all(row['topology_complete']for row in rows))

    def test_source_intersection_creates_shared_nodes_without_metric_band_cuts(self):
        polygon=shapely.box(0.,0.,1.,1.);delta=5e-8
        triangle=np.array([[[.5,0,2.],[.5+delta,0,2.],[.5,-1,2.]]])
        rows=boundary_contract(polygon,[('ground',triangle,[12],True)],polygon,topology_complete=True)
        tiny=[r for r in rows if 0<r['length_m']<1e-7]
        self.assertEqual(len(tiny),1)
        support=tiny[0]['branches'][0]['supports'][0]
        self.assertEqual(support['identity'],12)
        self.assertEqual(support['endpoint_provenance'][0]['kind'],'exact_source_vertex')
        self.assertIn('finite_source_facet_xyz_m',support)
        # A nearby triangle outside the finite boundary is not support merely
        # because it lies inside the old 1e-7 contact envelope.
        shifted=triangle.copy();shifted[:,:,1]-=5e-8
        separate=boundary_contract(polygon,[('nearby',shifted,[13],True)],polygon,topology_complete=True)
        self.assertFalse(any(r['branches']for r in separate))

    def test_real_height_difference_smaller_than_contact_tolerance_is_retained(self):
        polygon=shapely.box(0.,0.,1.,1.)
        q=np.array([[[-1,-1,2.],[4,-1,2.],[-1,4,2.]]])
        upper=q.copy();upper[:,:,2]+=5e-8
        rows=boundary_contract(polygon,[('lower',q,[3],True),('upper',upper,[4],True)],polygon,topology_complete=True)
        self.assertTrue(all(len(r['branches'])==2 for r in rows))
        self.assertTrue(all('Multiple finite physical sheets'in r['ownership']for r in rows))

    def test_shared_nonplanar_facet_edge_has_one_exact_canonical_height(self):
        a=np.array([8000.123456,2000.234567,600.345678])
        b=a+np.array([.1234567,.2345678,.9876543])
        c=a+np.array([2.,-1.,4.]);d=a+np.array([-3.,2.,-7.])
        p=(a+.3718281828459*(b-a))[:2];cache={}
        z,proof=_stable_finite_height(p,np.array([a,b,c]),cache)
        zz,other=_stable_finite_height(p,np.array([b,a,d]),cache)
        self.assertEqual(z,zz)
        self.assertEqual(proof['kind'],'finite_source_edge_interpolation')
        self.assertEqual(proof['source_edge_xyz_m'],other['source_edge_xyz_m'])
        self.assertEqual(len(cache),1)
        corner,exact=_stable_finite_height(a[:2],np.array([a,b,c]),cache)
        self.assertEqual(corner,a[2]);self.assertEqual(exact['kind'],'exact_source_vertex')
        np.testing.assert_array_equal(exact['source_xyz_m'],a)

    def test_tiny_finite_triangle_is_not_discarded_by_historical_area_threshold(self):
        polygon=shapely.box(0.,0.,1.,1.);delta=5e-14
        q=np.array([[[.5,0.,2.],[.5+delta,0.,2.],[.5,-1.,2.]]])
        rows=boundary_contract(polygon,[('finite',q,[5],True)],polygon,topology_complete=True)
        supported=[r for r in rows if r['branches']]
        self.assertEqual(len(supported),1);self.assertGreater(supported[0]['length_m'],0.)
        self.assertLess(supported[0]['length_m'],1e-12)


class SharedBoundarySimplification(unittest.TestCase):
    @staticmethod
    def chain():
        points=np.array([[0.,0.,1.],[1e-8,0.,1.+1e-9],[1.,0.,1.1]])
        return [{'points':points[i:i+2].copy(),'immutable':True,'neighbor_faces':[],
            'ring_segment_xy_m':[[0.,0.],[1.,0.]],'contact_source_supports':[
                {'kind':'reviewed_finite_source:registry','identity':{'surface_id':'road','branch_id':'source','facet_id':i},
                 'endpoint_provenance':[{'kind':'finite_source_edge_interpolation'}]*2}]}for i in range(2)]

    def test_disposable_source_samples_are_replaced_by_one_complete_finite_edge(self):
        import copy
        chain=self.chain();before=copy.deepcopy(chain)
        result,proof=coalesce_generated_boundary(chain,source_contact_bound_m=1e-7)
        self.assertEqual(len(result),1);self.assertEqual(proof['removed_generated_sampling_vertices'],1)
        np.testing.assert_array_equal(result[0]['points'],[chain[0]['points'][0],chain[-1]['points'][1]])
        self.assertLessEqual(proof['maximum_replacement_height_residual_m'],1e-7)
        for a,b in zip(chain,before):np.testing.assert_array_equal(a['points'],b['points'])

    def test_real_anchors_semantic_transitions_and_retained_neighbors_survive(self):
        for mode in ('anchor','neighbor','branch','corner','curvature'):
            with self.subTest(mode=mode):
                chain=self.chain()
                if mode=='anchor':chain[0]['contact_source_supports'][0]['endpoint_provenance'][1]={
                    'kind':'exact_source_vertex','source_xyz_m':chain[0]['points'][1].tolist()}
                if mode=='neighbor':chain[1]['neighbor_faces']=[42]
                if mode=='branch':chain[1]['contact_source_supports'][0]['identity']['branch_id']='other_sheet'
                if mode=='corner':chain[1]['ring_segment_xy_m']=[[1e-8,0],[1,0]]
                if mode=='curvature':chain[0]['points'][1,2]+=.01;chain[1]['points'][0,2]+=.01
                result,proof=coalesce_generated_boundary(chain,source_contact_bound_m=1e-7)
                self.assertEqual(len(result),2);self.assertEqual(proof['removed_generated_sampling_vertices'],0)

    def test_free_historical_ring_corner_is_not_immutable_authority(self):
        points=np.array([[-7366.8510894,2480.,100.],[-7366.886596876851,2477.261903548432,100.],
                         [-7366.9411012,2473.0588988,100.]])
        chain=[{'points':points[i:i+2].copy(),'immutable':False,'neighbor_faces':[],
            'ring_segment_xy_m':points[i:i+2,:2].tolist(),'contact_source_supports':[]}for i in range(2)]
        kept,_=coalesce_generated_boundary(chain,source_contact_bound_m=1e-7)
        self.assertEqual(len(kept),2)
        rebuilt,proof=coalesce_generated_boundary(chain,source_contact_bound_m=1e-7,maximum_generated_boundary_deviation_m=.01)
        self.assertEqual(len(rebuilt),1);self.assertEqual(proof['removed_generated_sampling_vertices'],1)
        self.assertLess(proof['coalesced_runs'][0]['maximum_generated_spatial_deviation_m'],.01)
        np.testing.assert_array_equal(rebuilt[0]['points'],points[[0,2]])
        # A genuine corner beyond the declared generated design bound remains.
        chain[0]['points'][1,0]+=.1;chain[1]['points'][0,0]+=.1
        rebuilt,_=coalesce_generated_boundary(chain,source_contact_bound_m=1e-7,maximum_generated_boundary_deviation_m=.01)
        self.assertEqual(len(rebuilt),2)


if __name__=='__main__':unittest.main()
