"""Finite shared-complex construction and real backend regression evidence."""
import sys,unittest
from pathlib import Path
import numpy as np
import shapely
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r7_joint import (RoundoffPool,finite_intersection,shared_arrangement,
                        edge_incidence,remesh_small_cells,serializer_check)


class SharedJointConstruction(unittest.TestCase):
    def test_interior_finite_source_segment_is_in_actual_mesh(self):
        v=np.array([[0.,0,0],[2.,0,0],[0.,2,0]])
        source=np.array([[[.5,.2,-1],[.5,.2,1],[.5,.4,0]]])
        points,faces,parents,locked,proof=shared_arrangement({'vertices':v,'triangles':np.array([[0,1,2]])},[0],source)
        self.assertTrue(locked)
        self.assertTrue(locked.issubset(edge_incidence(faces)))
        for p in [[.5,.2,0],[.5,.4,0]]:
            self.assertLess(np.linalg.norm(points[np.unique(faces)]-p,axis=1).min(),1e-12)
        union=shapely.union_all(shapely.polygons(points[faces,:2]))
        self.assertLess(union.symmetric_difference(shapely.Polygon(v[:,:2])).area,1e-12)
        self.assertTrue(all(r['triangulation']['all_constraints_indexed']for r in proof['parents']))

    def test_common_parent_edge_is_noded_once_and_deterministic(self):
        v=np.array([[0.,0,0],[2,0,0],[2,2,0],[0,2,0]])
        t=np.array([[0,1,2],[0,2,3]])
        source=np.array([[[1.,-2,-2],[1,4,-2],[1,1,4]]])
        a=shared_arrangement({'vertices':v,'triangles':t},[0,1],source)
        b=shared_arrangement({'vertices':v,'triangles':t},[0,1],source)
        for first,second in zip(a[:3],b[:3]):np.testing.assert_array_equal(first,second)
        np.testing.assert_array_equal(a[0][:len(v)],v)
        ids=np.flatnonzero(np.linalg.norm(a[0]-[1,1,0],axis=1)<1e-12)
        self.assertEqual(len(ids),1)
        for parent in (0,1):self.assertIn(ids[0],a[1][a[2]==parent])
        self.assertFalse(any(len(x)>2 for x in edge_incidence(a[1]).values()))

    def test_roundoff_identity_never_chains_beyond_cluster_budget(self):
        pool=RoundoffPool(np.array([[10000.,0,0]]))
        eps=pool.radius
        a=pool.point([0,0,0]);b=pool.point([.75*eps,0,0]);c=pool.point([1.5*eps,0,0])
        self.assertEqual(a,b);self.assertNotEqual(a,c)
        fixed=RoundoffPool(np.array([[10000.,0,0]]));eps=fixed.radius
        a=fixed.point([10000.+.75*eps,0,0]);b=fixed.point([10000.-.75*eps,0,0])
        self.assertNotEqual(a,b)
        np.testing.assert_array_equal(np.array(fixed.points)[0],[10000.,0,0])

    def test_finite_intersection_has_real_endpoint_provenance(self):
        triangle=np.array([[0.,0,0],[2,0,0],[0,2,0]])
        source=np.array([[.5,-1,-1],[.5,2,-1],[.5,.5,1]])
        segment,provenance=finite_intersection(triangle,source)
        np.testing.assert_allclose(segment[:,0],.5,atol=1e-14)
        np.testing.assert_allclose(segment[:,2],0,atol=1e-14)
        self.assertEqual(len(provenance),2)
        distant=source+[10,0,0]
        self.assertIsNone(finite_intersection(triangle,distant))

    def test_legal_flip_preserves_disk_and_protected_contact_diagonal(self):
        v=np.array([[0.,0,0],[1,0,0],[2,1e-11,0],[1,1,0]])
        t=np.array([[0,1,2],[0,2,3]])
        out,proof=remesh_small_cells(v,t)
        self.assertTrue(proof['qualified']);self.assertEqual(len(out),len(t))
        boundary=lambda f:{e for e,rows in edge_incidence(f).items()if len(rows)==1}
        self.assertEqual(boundary(t),boundary(out))
        blocked,rejection=remesh_small_cells(v,t,[(0,2)])
        self.assertFalse(rejection['qualified']);np.testing.assert_array_equal(blocked,t)

    def test_actual_serializer_guard_and_local_float32_both_apply(self):
        with self.assertRaisesRegex(ValueError,'Degenerate output mesh'):
            serializer_check(np.array([[0.,0,0],[1e-5,0,0],[0,5e-6,0]]),[[0,1,2]])
        v=np.array([[0.,0,0],[1e-7,0,0],[0,.002,0],[1000,1000,0],[1001,1000,0],[1000,1001,0]])
        report,raw,stress,used=serializer_check(v,[[0,1,2],[3,4,5]])
        self.assertFalse(report['qualified'])
        self.assertTrue(report['float32_local_collapsed_facets'])
        self.assertIn(b'float_array',raw)


if __name__=='__main__':unittest.main()
