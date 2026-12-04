import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r3_contacts import segment_coverage,collision_facet_ids,inspect_contacts,source_owned_removal,SourceCache,DATA


class ContactOwnership(unittest.TestCase):
    def test_exact_segment_subsets_are_owned_without_waiving_consumer(self):
        r=segment_coverage([[1,0,0],[2,0,0]],[[[0,0,0],[3,0,0]]]);self.assertTrue(r['covered']);self.assertEqual(r['uncovered_length_m'],0.)
        r=segment_coverage([[1,0,0],[4,0,0]],[[[0,0,0],[3,0,0]]]);self.assertFalse(r['covered']);self.assertAlmostEqual(r['uncovered_length_m'],1.)
    def test_matching_endpoints_do_not_conceal_interior_gap(self):
        r=segment_coverage([[0,0,0],[10,0,0]],[[[0,0,0],[1,0,0]],[[9,0,0],[10,0,0]]]);self.assertFalse(r['covered']);self.assertAlmostEqual(r['uncovered_length_m'],8.)
    def test_nonfinite_tolerances_or_controls_reject_instead_of_waiving(self):
        for value in [float('nan'),float('inf'),0.,-1.]:
            with self.assertRaises(ValueError):segment_coverage([[0,0,0]],[[[0,0,0]]],value)
        with self.assertRaises(ValueError):segment_coverage([[0,0,0]],[[[float('nan'),0,0]]])
        with self.assertRaises(ValueError):segment_coverage([[0,0,0],[1,0,0]],[[[0,float('inf'),0]]])
        v=np.array([[0,0,0],[1,0,0],[0,1,0]],float)
        with self.assertRaises(ValueError):source_owned_removal(v,[[0,1,2]],[0],v[None],'source',True,float('nan'))
    def test_parallel_nearby_curve_requires_absolute_tolerance(self):
        self.assertFalse(segment_coverage([[0,0,0],[1,0,0]],[[[0,.01,0],[1,.01,0]]])['covered'])
        self.assertTrue(segment_coverage([[0,0,0],[1,0,0]],[[[0,1e-7,0],[1,1e-7,0]]])['covered'])
    def test_coplanar_area_not_waived_by_segment_controls(self):
        r=segment_coverage([[0,0,0],[1,0,0],[0,1,0]],[[[0,0,0],[1,1,0]]]);self.assertFalse(r['covered']);self.assertIn('area ownership',r['reason'])
    def test_forest_render_details_not_interpreted_as_collision_nodes(self):
        source={'kind':'original_forest','triangles':np.zeros((5,3,3)),'metadata':{'geometry_parts':[{'node_path':['LOD1'],'first_triangle':0,'count':3},{'node_path':['colmesh-1'],'first_triangle':3,'count':2}]}}
        self.assertTrue(np.array_equal(collision_facet_ids(source),[3,4]))
    def test_source_area_can_own_segment_interior_not_only_polygon_chords(self):
        self.assertTrue(segment_coverage([[.2,.2,0],[.4,.2,0]],[[[0,0,0],[1,0,0],[0,1,0]]])['covered'])
    def test_source_owned_generated_hump_can_be_removed_with_exact_rim(self):
        v=np.array([[0,0,0],[2,0,0],[2,2,0],[0,2,0],[1,1,1]],float);t=np.array([[0,1,4],[1,2,4],[2,3,4],[3,0,4]])
        source=np.array([[[0,0,0],[2,0,0],[2,2,0]],[[0,0,0],[2,2,0],[0,2,0]]],float)
        r=source_owned_removal(v,t,range(4),source,'qualified-ground',True)
        self.assertTrue(r['report']['applied']);self.assertEqual(len(r['triangles']),0);self.assertTrue(np.array_equal(v,r['vertices']))
    def test_source_projection_below_patch_does_not_waive_mismatched_rim(self):
        v=np.array([[0,0,1],[1,0,1],[0,1,1]],float);t=np.array([[0,1,2]])
        r=source_owned_removal(v,t,[0],np.array([v- [0,0,1]]),'source',True)
        self.assertFalse(r['report']['applied']);self.assertTrue(np.array_equal(r['triangles'],t));self.assertEqual(r['report']['generated_faces_removed'],0)
    def test_original_source_coverage_missing_rejects_complete_patch(self):
        v=np.array([[0,0,0],[2,0,0],[0,2,0]],float);t=np.array([[0,1,2]])
        r=source_owned_removal(v,t,[0],np.array([v*.5]),'source',True)
        self.assertFalse(r['report']['applied']);self.assertGreater(r['report']['unsupported_projected_area_m2'],0.)
    def test_unqualified_source_collider_cannot_own_removed_patch(self):
        v=np.array([[0,0,0],[1,0,0],[0,1,0]],float)
        with self.assertRaises(ValueError):source_owned_removal(v,[[0,1,2]],[0],v[None],'source',False)
    def test_same_facet_control_rejects_new_extent_on_actual_geometry(self):
        src=np.array([[[0,-2,-1],[0,2,-1],[0,0,2]]],float)
        ground=np.array([[[-1,-1,0],[1,-1,0],[0,1,0]]],float)
        class Sources:
            def get(self,key):return {'kind':'original_scene','triangles':src,'record':{'collisionType':'Visible Mesh Final'},'shape':'source.dae','metadata':{'geometry_parts':[{'first_triangle':0,'count':1,'node_path':['colmesh-1']}]}}
        accepted=inspect_contacts(ground.reshape(-1,3),[[0,1,2]],['consumer'],Sources(),ground)
        self.assertEqual(accepted['pairs'][0]['attribution'],'Source-native same-facet contact segment')
        larger=ground.copy();larger[:,:,:2]*=2
        rejected=inspect_contacts(larger.reshape(-1,3),[[0,1,2]],['consumer'],Sources(),ground)
        self.assertEqual(rejected['pairs'][0]['attribution'],'Unresolved new contact extent')
    def test_retained_actual_forest141_new_root_segment_is_not_waived(self):
        # Actual source regression: the presence of original root contact at a
        # similar height does not own the added 45--72 mm contact segments.
        source=SourceCache();a=np.load(DATA/'p40r2/layered_ownership03/unified_geometry.npz')
        consumer='levels/not_so_japan_toge/forest/NSJT_FOREST_TYPE_86f7ad5e57e34890881ddec3f386273b4a6dfdef948c1b9f148ece3d8bb74a9a.forest4.json:141'
        try:r=inspect_contacts(a['vertices'],a['triangles'],[consumer],source,np.load(DATA/'p40/context01/boundaries.npz')['source_triangles'])
        finally:source.close()
        self.assertEqual(len(r['pairs']),2)
        self.assertTrue(all(x['attribution']=='Unresolved new contact extent'for x in r['pairs']))
        spans=sorted(x['same_facet_source_segment_coverage']['uncovered_length_m']for x in r['pairs'])
        self.assertAlmostEqual(spans[0],.045608451990121895,places=7);self.assertAlmostEqual(spans[1],.07246363759664946,places=7)


if __name__=='__main__':unittest.main()
