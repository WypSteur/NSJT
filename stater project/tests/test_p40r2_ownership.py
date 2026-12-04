import sys,unittest,json
from pathlib import Path
import numpy as np
import shapely
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r2_ownership import compile_mesh,EdgeAuthority,DEFAULT,DATA,_half_polygon

def square(x0,y0,x1,y1,z=0.):
    return np.array([[x0,y0,z],[x1,y0,z],[x1,y1,z],[x0,y1,z]],float),np.array([[0,1,2],[0,2,3]])

class UnifiedOwnershipTests(unittest.TestCase):
    def test_linear_halfspace_partition_is_geometric_not_aabb(self):
        xy=np.array([[0,0],[2,0],[2,2],[0,2]],float);negative=_half_polygon(xy,xy[:,0]-1)
        self.assertAlmostEqual(negative.area,2.);self.assertEqual(negative.bounds,(0.,0.,1.,2.))

    def test_actual_two_sheet_build_preserves_parent_surfaces(self):
        report=json.loads((DATA/'p40r2/layered_ownership03/parent_plane_verification.json').read_text())
        self.assertEqual(report[0]['triangles'],533185);self.assertLess(report[0]['maximum_height_vs_original_parent_plane_m'],.001)
        self.assertEqual(report[1]['triangles'],10441);self.assertLess(report[1]['maximum_height_vs_original_parent_plane_m'],1e-7)
        manifest=json.loads((DATA/'p40r2/layered_ownership03/ownership_manifest.json').read_text())
        self.assertGreater(manifest['retained_separated_regional_above_pairs'],0);self.assertGreater(manifest['retained_separated_regional_below_pairs'],0)
        self.assertFalse(manifest['native_ready']);self.assertEqual(manifest['unqualified_layer_junctions'],197)

    def test_actual_finite_band_and_source_patch_failures_are_retained(self):
        attempts=json.loads((DATA/'p40r2/finite_transition01/attempts.json').read_text())
        self.assertEqual([x['width_m']for x in attempts],[80.,160.,320.]);self.assertTrue(all(x['status']=='RejectedFiniteBand'for x in attempts))
        self.assertTrue(all(x['conflicting_shared_source_collar_vertices']==22 for x in attempts))
        patch=json.loads((DATA/'p40r2/source_patch1822_01/attempts.json').read_text());self.assertEqual(len(patch),5)
        self.assertTrue(any(max(abs(q)for q in x['actual_sample_source_height_residuals_m'])<.1 for x in patch));self.assertTrue(all(x['status']=='RejectedSourcePatch'for x in patch))

    def test_actual_crossing02_bounded_search_does_not_invent_wall(self):
        r=json.loads((DATA/'p40r2/crossing02_search01/bounded_search_disposition.json').read_text())
        self.assertEqual(r['generated'],0);self.assertEqual(sum(r['rejection_counts'].values()),77)
        self.assertEqual(r['rejection_counts']['No first actual outward3Dsource contact at every frozen road row'],76)
        self.assertFalse(r['original_source_changed']);self.assertFalse(r['physical_road_changed'])

    def test_exact_collar_carve_and_shared_edge_topology(self):
        rv,rt=square(0,0,10,10);cv,ct=square(4,0,6,10,2);original=rv.copy();r=compile_mesh(rv,rt,cv,ct)
        v,t,roles=r['vertices'],r['triangles'],r['roles'];a=shapely.union_all(shapely.polygons(v[t[roles!=1],:2]));b=shapely.union_all(shapely.polygons(v[t[roles==1],:2]))
        self.assertAlmostEqual(a.area,80.);self.assertAlmostEqual(b.area,20.);self.assertAlmostEqual(a.intersection(b).area,0.)
        self.assertAlmostEqual(r['report']['regional_removed_projected_area_m2'],20.)
        for xy in [[4,4],[6,6]]:
            found=np.flatnonzero(np.linalg.norm(v[:,:2]-xy,axis=1)<1e-8);self.assertEqual(len(found),1)
            j=int(found[0]);self.assertEqual(v[j,2],2);self.assertTrue(any(j in f for f in t[roles!=1]));self.assertTrue(any(j in f for f in t[roles==1]))
        np.testing.assert_array_equal(rv,original)

    def test_unaffected_parent_owner_and_vertices_preserved(self):
        rv,rt=square(0,0,10,10);rv2,rt2=square(100,100,110,110);rt=np.r_[rt,rt2+len(rv)];rv=np.r_[rv,rv2];cv,ct=square(4,0,6,10,2)
        r=compile_mesh(rv,rt,cv,ct,np.array([8,8,90,90]));far=np.flatnonzero(r['owners']==90)
        self.assertEqual(len(far),2);self.assertEqual(r['parent_triangle'][far].tolist(),[2,3])
        np.testing.assert_array_equal(r['vertices'][r['triangles'][far]],rv[rt[2:]])

    def test_deterministic_geometry(self):
        rv,rt=square(0,0,10,10);cv,ct=square(4,0,6,10,2)
        a=compile_mesh(rv,rt,cv,ct);b=compile_mesh(rv,rt,cv,ct)
        for key in ('vertices','triangles','owners','roles','parent_triangle'):np.testing.assert_array_equal(a[key],b[key])

    def test_collar_is_not_resampled_from_incompatible_regional_height(self):
        rv,rt=square(0,0,10,10,49.);cv,ct=square(4,0,6,10,2.)
        r=compile_mesh(rv,rt,cv,ct);v,t=r['vertices'],r['triangles'];np.testing.assert_array_equal(v[t[r['roles']==1],2],2.)
        self.assertEqual(r['report']['maximum_regional_edge_height_change_m'],47.)

    def test_multiheight_edge_ambiguity_is_rejected(self):
        v,t=square(0,0,1,1,0);v2,t2=square(0,0,1,1,20);authority=EdgeAuthority(np.r_[v,v2],np.r_[t,t2+4],DEFAULT)
        with self.assertRaisesRegex(ValueError,'Distinct qualified collar heights'):authority.point([.5,0])

    def test_generated_ownership_does_not_claim_native_readiness(self):
        rv,rt=square(0,0,10,10);cv,ct=square(4,0,6,10,2);r=compile_mesh(rv,rt,cv,ct)
        self.assertFalse(r['report']['native_ready']);self.assertFalse(r['report']['protected_source_changed']);self.assertFalse(r['report']['protected_road_changed'])

    def test_changed_seam_geometry_has_explicit_unqualified_transition_controls(self):
        rv,rt=square(0,0,10,10,49.);cv,ct=square(4,0,6,10,2.);r=compile_mesh(rv,rt,cv,ct)
        self.assertEqual(len(r['transition_controls']),int(sum(r['roles']==2)))
        self.assertGreater(len(r['transition_controls']),0)
        self.assertTrue(all('UNQUALIFIED'in q['policy']for q in r['transition_controls']))
        for q in r['transition_controls']:
            self.assertTrue(0<=q['regional_parent']<len(rt));np.testing.assert_array_equal(q['base_generated_triangle_world_xyz'],rv[rt[q['regional_parent']]])

if __name__=='__main__':unittest.main()
