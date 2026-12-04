import sys, unittest
from pathlib import Path
import numpy as np
import shapely
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
from p40r4_roots import qualify_planted_node, collision_node_topology
from p40r3_contacts import SourceCache, collision_facet_ids
from p40r_clearance import DATA, load, TerrainIndex


def quad(x0, x1, y0=-2., y1=2., z=0.):
    a=np.array([[x0,y0,z],[x1,y0,z],[x1,y1,z],[x0,y1,z]],float)
    return a[[[0,1,2],[0,2,3]]]


def box():
    v=np.array([[-.5,-.5,-1],[.5,-.5,-1],[.5,.5,-1],[-.5,.5,-1],
                [-.5,-.5,3],[.5,-.5,3],[.5,.5,3],[-.5,.5,3]],float)
    t=np.array([[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],
                [1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]])
    return v[t]


class RootSoilPolicy(unittest.TestCase):
    def setUp(self):
        self.node=box(); self.source=quad(0,2); self.generated=quad(-2,0)
        self.access=shapely.box(10,10,20,20)
    def check(self, **kw):
        return qualify_planted_node(kw.get('node',self.node),kw.get('source',self.source),kw.get('generated',self.generated),
                                    branch_id=kw.get('branch_id','source/finite-ground'),protected_access=kw.get('access',self.access))
    def test_new_generated_side_contacts_need_not_repeat_old_contact_segments(self):
        r=self.check(); self.assertEqual(r['status'],'Passed',r['reasons'])
        self.assertFalse(r['original_source_contour']['qualified'])
        self.assertTrue(r['combined_planted_contour']['qualified'])
        self.assertEqual(r['combined_planted_contour']['connected_contours'],1)
        self.assertFalse(r['origin_used_as_soil'])
        self.assertLess(r['bottom_minus_soil_range_m'][1],0)
    def test_positive_soil_extension_is_not_a_placement_origin_waiver(self):
        # Rigidly translating every actual facet cannot change qualification.
        r=self.check(node=self.node+[100,200,700],source=self.source+[100,200,700],generated=self.generated+[100,200,700])
        self.assertEqual(r['status'],'Passed',r['reasons'])
    def test_open_collision_node_is_blocked(self):
        r=self.check(node=self.node[:-1]); self.assertEqual(r['status'],'Blocked')
        self.assertFalse(r['node_topology']['closed_two_manifold'])
    def test_disconnected_collision_volumes_are_not_one_root_node(self):
        r=collision_node_topology(np.concatenate([self.node,self.node+[4,0,0]]))
        self.assertFalse(r['qualified']); self.assertEqual(r['connected_components'],2)
    def test_intersecting_disconnected_volumes_do_not_pass_closed_surface_test(self):
        r=collision_node_topology(np.concatenate([self.node,self.node+[.3,.3,.2]]))
        self.assertTrue(r['closed_two_manifold']); self.assertGreater(len(r['nonadjacent_self_contacts']),0)
        self.assertFalse(r['qualified'])
    def test_reversed_face_breaks_actual_orientation(self):
        q=self.node.copy();q[0]=q[0,::-1]
        self.assertFalse(collision_node_topology(q)['qualified'])
    def test_multivalued_soil_rejects_without_first_or_highest_hit(self):
        r=self.check(generated=np.concatenate([self.generated,self.generated+[0,0,.2]]))
        self.assertEqual(r['status'],'Blocked'); self.assertTrue(r['soil_conflicts'])
    def test_actual_road_or_other_required_access_conflict_blocks(self):
        r=self.check(access=shapely.box(-.1,-2,.1,2))
        self.assertEqual(r['status'],'Blocked'); self.assertGreater(r['protected_access_overlap_m2'],0.)
    def test_missing_finite_soil_rejects_extrapolation(self):
        r=self.check(generated=quad(-2,-.25));self.assertEqual(r['status'],'Blocked')
        self.assertGreater(r['uncovered_soil_area_m2'],.1)
    def test_buried_tree_top_and_missing_root_support_block(self):
        high=self.check(source=self.source+[0,0,5],generated=self.generated+[0,0,5])
        low=self.check(source=self.source-[0,0,5],generated=self.generated-[0,0,5])
        self.assertIn('Actual node top is buried; not a planted extension',high['reasons'])
        self.assertIn('Actual node bottom is not buried/supported',low['reasons'])
    def test_positive_area_duplicate_soil_cannot_hide_behind_registered_branch(self):
        r=self.check(generated=quad(-2,.25));self.assertEqual(r['status'],'Blocked')
        self.assertGreater(r['duplicate_soil_area_outside_numerical_shared_rim_m2'],.1)
    def test_duplicate_generated_support_is_rejected(self):
        r=self.check(generated=np.concatenate([self.generated,self.generated]));self.assertEqual(r['status'],'Blocked')
        self.assertTrue(r['generated_soil_duplicate_pairs'])
    def test_single_closed_contour_cannot_bury_above_actual_native_collar(self):
        q=self.generated.copy();q[:,:,2]=-2*q[:,:,0]
        r=self.check(generated=q)
        self.assertIn('New generated soil contact rises above actual source-planted collar',r['reasons'])
    def test_numeric_shared_rim_is_finite_not_an_area_only_waiver(self):
        # Actual serialization-scale overlap must be geometrically within BOTH
        # existing boundaries, with matching elevations throughout the strip.
        r=self.check(generated=quad(-2,1e-8));self.assertEqual(r['status'],'Passed',r['reasons'])
        bad=self.check(generated=quad(-2,1e-8,z=.01));self.assertEqual(bad['status'],'Blocked')
    def test_inputs_require_branch_and_access_and_finite_values(self):
        for kwargs in ({'branch_id':''},{'access':None}):
            with self.assertRaises(ValueError):self.check(**kwargs)
        for value in (float('nan'),0.,-1.):
            with self.assertRaises(ValueError):
                qualify_planted_node(self.node,self.source,self.generated,branch_id='x',protected_access=self.access,tolerance_m=value)
    def test_actual_forest141_has_finite_source_anchored_planted_loop(self):
        # Actual source regression; exact same-facet curve test still fails,
        # but the added side soil supports the unchanged planted collision node.
        historical=load(DATA/'p40r3/source_collision_owner01/contacts.json')
        consumer=next(r['consumer']for r in historical['consumers']if r['source_kind']=='original_forest'and r['consumer'].endswith(':141'))
        cache=SourceCache()
        try:
            source=cache.get(consumer);node=source['triangles'][collision_facet_ids(source)]
            ground=np.load(DATA/'p40/context01/boundaries.npz')['source_triangles']
            si=TerrainIndex(ground.reshape(-1,3),np.arange(len(ground)*3).reshape(-1,3))
            footprint=shapely.union_all(shapely.polygons(node[:,:,:2]))
            source_ids=si.tree.query(footprint,predicate='intersects')
            a=np.load(DATA/'p40r3/source_collision_owner01/geometry.npz');gi=TerrainIndex(a['vertices'],a['triangles'])
            ids=gi.tree.query(footprint,predicate='intersects');ids=ids[a['collision_enabled'][ids]]
            result=qualify_planted_node(node,ground[source_ids],gi.tri[ids],branch_id='p24_akina_98cf72ca0ade7ba5a880',protected_access=shapely.box(0,0,1,1))
        finally:cache.close()
        self.assertEqual(result['status'],'Passed',result['reasons'])
        self.assertEqual(len(result['combined_planted_contour']['contacts']),16)
        self.assertLess(result['bottom_minus_soil_range_m'][1],-4.)
        self.assertGreater(result['top_minus_soil_range_m'][0],11.)
        self.assertFalse(next(r for r in historical['pairs']if r['consumer']==consumer)['same_facet_source_segment_coverage']['covered'])


if __name__=='__main__':unittest.main()
