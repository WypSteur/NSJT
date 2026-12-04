import json,sys,unittest
from pathlib import Path
import numpy as np
import shapely
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r_boundaries import segment_projection, first_hit_projection, exposed_constraints, coincident_height_conflicts, group_conflicts, upper_exterior_constraints, repair_source_cliff_fans, road_source_crossings, SourceVerticalIndex, trim_generated_projection, DATA

class BoundaryConstraintsTests(unittest.TestCase):
    def test_actual_target_refinement_records_small_generated_only_correction(self):
        root=DATA/'p40r/boundary_target_refine08';report=json.loads((root/'refinement_report.json').read_text())
        self.assertEqual(report['original_target_rows'],13);self.assertEqual(report['source_facet_conforming_target_rows'],16)
        self.assertLess(report['maximum_generated_target_height_correction_m'],.008)
        self.assertLess(report['maximum_triangle_slope_degrees'],45);self.assertFalse(report['source_changed']);self.assertFalse(report['road_changed'])
        a=np.load(root/'p40r_road_collar_00/geometry.npz');cols=len(a['vertices'])//len(a['road_anchors']);rows=a['vertices'].reshape(-1,cols,3)
        np.testing.assert_array_equal(rows[:,0],a['road_anchors']);np.testing.assert_allclose(rows[:,-1],a['source_targets'],atol=1e-10)
        np.testing.assert_allclose(a['source_targets'][:,2],[r['z_m']for r in report['source_target_hits']],atol=1e-10)

    def test_actual_latest_bundle_keeps_unresolved_crossing_and_typed_trim_edges(self):
        root=DATA/'p40r/boundary_road_collars09';report=json.loads((root/'manifest.json').read_text())
        self.assertEqual(report['generated_prototypes'],11);self.assertEqual(report['rejected_crossings'],['p40r_road_collar_02'])
        self.assertEqual(report['pairwise_projected_overlap_pairs'],[]);self.assertFalse(report['native_ready'])
        ledger=json.loads((root/'overlay/boundary_ledger.json').read_text());cut=[r for r in ledger if r['role']=='qualified_original_consumer_trim']
        self.assertEqual(len(cut),7);self.assertTrue(all(r['trim_source_consumer']['record']['collisionType']=='None'for r in cut))
        self.assertTrue(all(r['trim_source_consumer']['record']['isRenderEnabled']is False for r in cut))
        self.assertTrue(all(r['height_closure'].startswith('Unknown')for r in cut))

    def test_generated_trim_preserves_actual_plane_and_hole(self):
        v=np.array([[0,0,0],[4,0,4],[0,4,8]],float);t=np.array([[0,1,2]]);original=v.copy()
        nv,nt,report=trim_generated_projection(v,t,shapely.box(.5,.5,1.5,1.5))
        footprint=shapely.union_all(shapely.polygons(nv[nt,:2]))
        self.assertAlmostEqual(footprint.area,7.);self.assertAlmostEqual(report['removed_projected_area_m2'],1.)
        self.assertAlmostEqual(footprint.intersection(shapely.box(.5,.5,1.5,1.5)).area,0.)
        np.testing.assert_allclose(nv[:,2],nv[:,0]+2*nv[:,1],atol=1e-12);np.testing.assert_array_equal(v,original)
        self.assertFalse(report['closed_seam_proven'])

    def test_generated_trim_rejects_vertical_facet(self):
        v=np.array([[0,0,0],[0,1,0],[0,0,1]],float)
        with self.assertRaisesRegex(ValueError,'vertical/degenerate'):trim_generated_projection(v,np.array([[0,1,2]]),shapely.box(-1,-1,1,1))

    def test_generated_trim_rejects_invalid_exclusion(self):
        with self.assertRaisesRegex(ValueError,'Valid qualified'):
            trim_generated_projection(np.array([[0,0,0],[4,0,4],[0,4,8]],float),np.array([[0,1,2]]),shapely.Polygon([(0,0),(2,2),(0,2),(2,0)]))

    def test_first_downward_preserves_above_road_overhangs(self):
        tri=np.array([[[0,0,0],[1,0,0],[0,1,0]],[[0,0,20],[1,0,20],[0,1,20]]],float)
        hit,above=SourceVerticalIndex(tri).first_downward([.2,.2],10)
        self.assertEqual(hit['z_m'],0);self.assertEqual([r['z_m']for r in above],[20])

    def test_first_outward_contact_never_skips_nearer_cliff(self):
        tri=np.array([[[1,-2,-2],[1,2,-2],[1,0,2]],[[2,-2,-2],[2,2,-2],[2,0,2]]],float)
        hit=SourceVerticalIndex(tri).first_segment_hit(np.array([0,0,0]),np.array([3,0,0]))
        self.assertEqual(hit['source_triangle_index'],0);np.testing.assert_allclose(hit['world_xyz'],[1,0,0])

    def test_actual_qualified_roadline_trim_removes_penetration_only_in_generated_mesh(self):
        root=DATA/'p40r/boundary_collar_trim05';report=json.loads((root/'manifest.json').read_text())
        self.assertEqual(report['actual_penetrations_before'],4);self.assertEqual(report['actual_penetrations_after'],0)
        self.assertAlmostEqual(report['removed_projected_area_m2'],.039363984454513876,places=10)
        self.assertFalse(report['original_source_changed']);self.assertFalse(report['physical_road_changed']);self.assertFalse(report['native_ready'])

    def test_exact_frozen_21_sample_ledger_does_not_hide_lower_branches(self):
        report=json.loads((DATA/'p40r/boundary_sample_ledger05/before_after.json').read_text())
        self.assertEqual(report['sample_count'],21);self.assertEqual(report['region_count'],5)
        self.assertEqual(report['status_counts'],{'BoundedOriginalSampleWithinScreen':18,'ResidualExceedsScreen':3})
        residual=[r for r in report['samples']if r['successor']['status']=='ResidualExceedsScreen']
        upper=[r for r in residual if abs(r['successor']['qualified_upper_minus_original_facet_z_m'])>1]
        self.assertEqual(len(upper),2);self.assertTrue(all(abs(r['successor']['actual_triangle_candidates'][0]['residual_to_qualified_upper_contour_z_m'])<.01 for r in upper))
        self.assertTrue(all(r['successor']['effective_native_surface']=='Unknown' for r in report['samples']))

    def test_exact_segment_foot_not_midpoint(self):
        s=np.array([[[0,0,10],[1000,0,20]],[[.5,20,99],[.5,21,99]]])
        r=segment_projection([[.5,.1]],s)
        self.assertEqual(int(r['index'][0]),0)
        np.testing.assert_allclose(r['foot'][0],[.5,0,10.005]);self.assertAlmostEqual(r['distance'][0],.1)

    def test_multivalue_nearest_is_preserved(self):
        s=np.array([[[0,0,10],[1,0,10]],[[0,0,40],[1,0,40]]])
        r=segment_projection([[.5,.1]],s)
        self.assertEqual(sorted(a['z']for a in r['alternatives'][0]),[10,40])
        self.assertEqual(len(coincident_height_conflicts(s)),2)

    def test_selected_contour_tie_uses_geometric_first_hit(self):
        s=np.array([[[0,0,0],[1,0,0]],[[0,0,20],[1,0,20]]],float)
        for seg in (s,s[::-1]):
            r=first_hit_projection([[.5,.1]],seg)
            self.assertAlmostEqual(r['foot'][0,2],20);self.assertFalse(r['ambiguous_distinct_xy_feet'][0])

    def test_distinct_foot_tie_is_explicitly_ambiguous(self):
        s=np.array([[[0,0,0],[1,0,0]],[[0,2,20],[1,2,20]]],float)
        r=first_hit_projection([[.5,1]],s);self.assertTrue(r['ambiguous_distinct_xy_feet'][0])

    def test_projected_road_source_crossing_retains_both_heights(self):
        source=np.array([[[0,0,10],[2,0,10]]],float);road=np.array([[[1,-1,50],[1,1,50]]],float)
        rows=road_source_crossings(source,[{'consumer':'actual-source'}],road)
        self.assertEqual(len(rows),1);np.testing.assert_allclose(rows[0]['world_xy'],[1,0]);self.assertEqual(rows[0]['height_difference_m'],40)
        self.assertIn('not a proven physical clash',rows[0]['interpretation'])

    def test_road_source_same_height_contact_is_not_multisurface_failure(self):
        source=np.array([[[0,0,10],[2,0,10]]],float);road=np.array([[[1,-1,10],[1,1,10]]],float)
        self.assertEqual(road_source_crossings(source,[{}],road),[])

    def test_exposed_projection_discards_internal_edge(self):
        border=shapely.box(0,0,10,10).boundary
        s=np.array([[[0,0,3],[10,0,8]],[[1,1,30],[9,9,90]],[[20,0,2],[30,0,2]]])
        v,ix=exposed_constraints(s,border)
        self.assertEqual(ix.tolist(),[0]);np.testing.assert_allclose(v[0],s[0])

    def test_groups_near_samples_not_individual_junctions(self):
        cs=[{'point_world_xyz_m':[x,0,0],'source_consumer':{'stage':stage}}for x,stage in[(0,'akina'),(10,'akina'),(20,'akagi'),(300,'akina')]]
        self.assertEqual(group_conflicts(cs,25),[[0,1],[2],[3]])

    def test_upper_surface_solver_preserves_lower_provenance(self):
        tri=np.array([[[0,0,0],[1,0,0],[0,1,0]],[[0,0,10],[1,0,10],[0,1,10]]],float)
        seg=np.array([[[0,0,0],[1,0,0]],[[0,0,10],[1,0,10]]],float)
        chosen,records,branches=upper_exterior_constraints(seg,[{'id':'low'},{'id':'high'}],tri)
        self.assertEqual(len(chosen),1);np.testing.assert_allclose(chosen[0],seg[1])
        self.assertEqual(records[0]['id'],'high');self.assertTrue(any('Lower original branch' in r['disposition']for r in branches))

    def test_upper_solver_splits_actual_height_crossing(self):
        tri=np.array([[[0,0,0],[1,0,1],[0,1,0]],[[0,0,1],[1,0,0],[0,1,1]]],float)
        seg=np.array([tri[0,:2],tri[1,:2]])
        chosen,records,branches=upper_exterior_constraints(seg,[{},{}],tri)
        self.assertEqual(len(chosen),2)
        self.assertTrue(all(any(np.allclose(p,[.5,0,.5])for p in s)for s in chosen))
        self.assertEqual(len(coincident_height_conflicts(chosen)),0)

    def test_downward_only_first_hit_is_unresolved(self):
        t=np.array([[[0,0,1],[0,1,1],[1,0,1]]],float)
        chosen,_,branches=upper_exterior_constraints(t[:,[0,2]],[{}],t)
        self.assertEqual(len(chosen),0);self.assertTrue(all('no upward-facing' in r['disposition']for r in branches))

    def test_vertical_original_cliff_uses_actual_upper_rim(self):
        tri=np.array([[[0,0,10],[1,0,10],[0,0,0]],[[0,0,0],[1,0,0],[0,1,0]]],float)
        seg=np.array([[[0,0,10],[1,0,10]],[[0,0,0],[1,0,0]]],float)
        chosen,records,branches=upper_exterior_constraints(seg,[{'source_facet_index':0},{'source_facet_index':1}],tri)
        self.assertEqual(len(chosen),1);np.testing.assert_allclose(chosen[0],seg[0]);self.assertEqual(set(records[0]['original_vertical_cliff_facets']),{0})

    def test_actual_source_cliff_fan_can_be_multivalued_without_source_edit(self):
        vertices=np.array([[0,0,10],[1,0,0],[1,1,5],[0,1,10]],float);triangles=np.array([[0,1,2],[0,2,3]])
        source=np.array([[[0,0,0],[1,0,0]],[[0,0,10],[0,1,10]]],float)
        cliff=np.array([[[0,0,0],[0,0,10],[-1,-1,5]]],float);original=cliff.copy()
        v,t,r=repair_source_cliff_fans(vertices,triangles,source,cliff,None,policy='continue_verified_source_cliff')
        self.assertEqual(r[0]['status'],'Generated3DCollar');self.assertEqual(len(t),3);self.assertEqual(len(v),6)
        np.testing.assert_array_equal(cliff,original);self.assertGreater(np.linalg.norm(np.cross(v[t[-1,1]]-v[t[-1,0]],v[t[-1,2]]-v[t[-1,0]])),0)

    def test_arbitrary_wall_without_source_vertical_evidence_is_rejected(self):
        v=np.array([[0,0,10],[1,0,0],[1,1,5],[0,1,10]],float);t=np.array([[0,1,2],[0,2,3]])
        source=np.array([[[0,0,0],[1,0,0]],[[0,0,10],[0,1,10]]],float)
        sv=np.array([[[0,0,0],[1,0,0],[0,1,0]]],float)
        nv,nt,r=repair_source_cliff_fans(v,t,source,sv,None,policy='continue_verified_source_cliff')
        np.testing.assert_array_equal(v,nv);np.testing.assert_array_equal(t,nt);self.assertEqual(r[0]['reason'],'No actual original vertical facet spans both source branches')

    def test_single_corner_face_is_split_before_verified_cliff_repair(self):
        v=np.array([[0,0,10],[1,0,0],[0,1,10]],float);t=np.array([[0,1,2]])
        source=np.array([[[0,0,0],[1,0,0]],[[0,0,10],[0,1,10]]],float)
        cliff=np.array([[[0,0,0],[0,0,10],[-1,-1,5]]],float)
        nv,nt,r=repair_source_cliff_fans(v,t,source,cliff,None,policy='continue_verified_source_cliff')
        self.assertEqual(r[0]['status'],'Generated3DCollar');self.assertEqual(len(nt),3)
        self.assertTrue(all(np.linalg.norm(np.cross(nv[f[1]]-nv[f[0]],nv[f[2]]-nv[f[0]]))>0 for f in nt))

    def test_slight_float_separation_does_not_expose_lower_edge(self):
        tri=np.array([[[0,0,0],[1,0,0],[0,1,0]],[[0,1e-12,10],[1,1e-12,10],[0,1,10]]],float)
        seg=np.array([[[0,0,0],[1,0,0]],[[0,1e-12,10],[1,1e-12,10]]],float)
        chosen,_,_=upper_exterior_constraints(seg,[{'source_facet_index':0},{'source_facet_index':1}],tri)
        self.assertEqual(len(chosen),1);self.assertTrue(np.allclose(chosen[:,:,2],10))

    def test_actual_provenance_records_complete(self):
        p=DATA/'p40r/boundaries07/conflict_regions.json'
        if not p.exists():self.fail('Actual original-source boundary artifact is required')
        d=json.loads(p.read_text());self.assertEqual(len(d['samples']),21)
        self.assertEqual(sum(r['sample_count']for r in d['groups']),21)
        self.assertEqual(sum(r['old_foundation_coincident_samples']for r in d['groups']),10)
        self.assertTrue(all(r['instance_count']==1 for r in d['source_details'].values()))
        for r in d['samples']:
            self.assertIn('geometry_id',r['declared_geometry']);self.assertGreater(r['road_edge_xy_distance_m'],0)
            self.assertAlmostEqual(float(np.linalg.norm(r['source_facet_normal'])),1)
        a=np.load(p.parent/'source_constraints.npz');self.assertEqual(a['segments'].shape[1:],(2,3))
        self.assertTrue(np.isfinite(a['segments']).all())

if __name__=='__main__':unittest.main()
