"""Bounded terrain additions use actual predecessor seams and declared data."""
from pathlib import Path
import sys,unittest
import numpy as np
import shapely
from shapely.geometry import box,LineString,Point
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r2_coverage import DEFAULT,boundary_segments,clipped_authority,actual_footprint,densified_ring,dispose_numerical_components,reference_supported_domain,PatchField,triangulate_domain,refine_patch
from p40r_visibility import TriangleScene,load

class CoverageTests(unittest.TestCase):
    def test_exact_serialized_footprint_does_not_inherit_nominal_welding_drift(self):
        v=np.array([[0,0,0],[10,0,0],[10,10,0],[0,10,0]],float);t=np.array([[0,1,2],[0,2,3]])
        edges=boundary_segments(v,t);actual=actual_footprint(edges,box(-1e-8,-1e-8,10+1e-8,10+1e-8))
        self.assertEqual(len(edges),4);self.assertEqual(actual.area,100);self.assertEqual(actual.bounds,(0,0,10,10))

    def test_cell_cut_height_is_actual_existing_linear_edge_not_independent_dem(self):
        s=np.array([[[0,0,100],[10,0,120]]],float);a=clipped_authority(s,LineString([[2,0],[8,0]]))
        np.testing.assert_array_equal(a,[[[2,0,104],[8,0,116]]])

    def test_seam_vertices_preserved_and_no_new_arbitrary_seam_lattice(self):
        authority=np.array([[[0,0,0],[3,0,0]],[[3,0,0],[10,0,0]]],float)
        ring=densified_ring(box(0,0,10,10).exterior,authority,2,1e-7)
        seam=[p for p in ring if p[1]==0]
        self.assertEqual(sorted(p[0]for p in seam),[0,3,10])

    def test_blended_reference_has_exact_serialized_seam_and_separate_far_design(self):
        expected=lambda q:{'z':np.zeros(len(q))};a=np.array([[[0,0,20],[10,0,30]]],float)
        field=PatchField(expected,a,blend=10)
        np.testing.assert_array_equal(field([[0,0],[5,0],[10,0],[5,20]]),[20,25,30,0])
        with self.assertRaises(ValueError):PatchField(expected,np.empty((0,2,3)))
        with self.assertRaises(ValueError):PatchField(lambda q:{'z':np.full(len(q),np.nan)},a)([[0,1]])

    def test_refined_actual_faces_cover_domain_and_leave_no_positive_overlap(self):
        a=np.array([[[0,0,0],[10,0,0]]],float);c=dict(DEFAULT,maximum_edge_m=3,outer_boundary_spacing_m=2)
        xy,t=triangulate_domain(box(0,0,10,10),a,c);field=PatchField(lambda q:{'z':np.zeros(len(q))},a)
        v,t,history=refine_patch(xy,t,field,a,c);polys=shapely.polygons(v[t,:2]);union=shapely.union_all(polys)
        self.assertAlmostEqual(union.area,100);self.assertAlmostEqual(sum(p.area for p in polys),100);self.assertEqual(history[-1]['samples_over_tolerance'],0)
        self.assertTrue(np.all(np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])[:,2]>0))

    def test_reference_support_trims_missing_outer_margin_without_zero_fill(self):
        def available(q):return {'z':np.where(q[:,1]<0,np.nan,100.)}
        domain,report=reference_supported_domain(box(0,-10,10,10),available,5)
        self.assertTrue(domain.covers(Point(5,5)));self.assertFalse(domain.covers(Point(5,-5)));self.assertGreater(report['rejected_cells'],0)

    def test_numerical_disposition_requires_both_width_and_area_limits(self):
        tiny=box(0,0,10,1e-8);small_but_meaningful=box(20,0,20.001,.001)
        domain,ledger=dispose_numerical_components(shapely.union_all([tiny,small_but_meaningful]),DEFAULT)
        self.assertEqual(len(ledger),1);self.assertTrue(domain.covers(Point(20.0005,.0005)));self.assertFalse(domain.covers(Point(5,5e-9)))

    def test_actual_nine_frozen_missing_targets_now_have_real_nearby_patch_triangles(self):
        root=Path(r'D:\NotSoJapanToge_Geodata\p40r2\coverage01');a=np.load(root/'geometry.npz');scene=TriangleScene([('boundedcoverage',a['vertices'][a['triangles']])]);rows=load(root/'missing_witnesses.json')
        self.assertEqual(len(rows),9)
        for r in rows:
            target=np.asarray(r['expected_xyz']);hit=scene.ray(target+[0,0,10],[0,0,-1],maximum=20)
            self.assertIsNotNone(hit);self.assertLessEqual(abs(hit['point'][2]-target[2]),2.)
        self.assertEqual(load(root/'manifest.json')['actual_old_generated_overlap_m2'],0.)

if __name__=='__main__':unittest.main()
