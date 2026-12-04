import sys,unittest
from pathlib import Path
import numpy as np
import shapely
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r2_scenery import group_regions,correct_geometry,cap_heights,coplanar_collision_ownership,SourceCache,DATA,STRONG

class SceneryFits(unittest.TestCase):
    def test_components_keep_consumer_source_node_and_contact_kind(self):
        v=np.array([[0,0,1],[1,0,1],[0,1,1],[1,1,1],[4,0,1],[5,0,1],[4,1,1]])
        t=np.array([[0,1,2],[1,3,2],[4,5,6]])
        def row(face,consumer='a',node='LOD1',kind='shared boundary contact'):
            return {'source':consumer,'kind':'original_scene','part':{'node_path':[node]},'generated_face':face,'source_facet':face,'classification':kind}
        r=group_regions([row(0),row(1,kind='transverse interior/interior crossing'),row(2),row(0,node='LOD2'),row(0,consumer='b')],v,t)
        self.assertEqual(len(r),4);joined=next(x for x in r if len(x['generated_faces'])==2)
        self.assertEqual(joined['critical_generated_faces'],[1]);self.assertEqual(joined['contact_counts'],{'shared boundary contact':1,'transverse interior/interior crossing':1})
    def test_local_fit_preserves_xy_faces_and_unaffected_vertices(self):
        v=np.array([[0,0,1],[1,0,1],[0,1,1],[100,100,2]],float);t=np.array([[0,1,2]])
        e={'id':'one','consumer':'fixture','core':shapely.box(-1,-1,2,2),'blend_m':10.,'cap':{'kind':'below_actual_contact_facets','z_m':.5}}
        new,nt,ledger=correct_geometry(v,t,[e])
        self.assertTrue(np.array_equal(new[:,:2],v[:,:2]));self.assertTrue(np.array_equal(nt,t));self.assertTrue(np.array_equal(new[3],v[3]));self.assertTrue(np.all(new[:3,2]==.5));self.assertEqual(ledger['vertices_changed'],3)
    def test_protected_interface_rejects_whole_region_not_partial_gap(self):
        v=np.array([[0,0,1],[1,0,1],[0,1,1]],float);t=np.array([[0,1,2]])
        e={'id':'one','consumer':'fixture','core':shapely.box(-1,-1,2,2),'blend_m':10.,'cap':{'kind':'below_actual_contact_facets','z_m':.5}}
        new,_,r=correct_geometry(v,t,[e],[True,False,False]);self.assertTrue(np.array_equal(new,v));self.assertIn('Rejected protected',r['regions'][0]['status'])
    def test_original_tilted_root_plane_is_local_up_not_world_horizontal(self):
        e={'cap':{'kind':'original_local_root_plane','origin':[0,0,4],'up':[0,.6,.8],'permitted_local_height_m':.05}}
        xy=np.array([[0,0],[0,1]],float);z=cap_heights(e,xy);world=np.c_[xy,z]
        self.assertTrue(np.allclose((world-[0,0,4])@[0,.6,.8],.05));self.assertGreater(z[0],z[1])
    def test_slope_gate_rejects_new_steep_generated_wall(self):
        v=np.array([[0,0,0],[1,0,0],[0,1,0]],float);t=np.array([[0,1,2]])
        e={'id':'one','consumer':'fixture','core':shapely.Point(0,0).buffer(.01),'blend_m':.1,'cap':{'kind':'below_actual_contact_facets','z_m':-10.}}
        new,_,r=correct_geometry(v,t,[e]);self.assertTrue(np.array_equal(new,v));self.assertEqual(r['regions'][0]['status'],'Rejected generated slope limit')
    def test_exact_coplanar_owner_removes_only_duplicate_collision_without_hole(self):
        v=np.array([[0,0,0],[2,0,0],[2,2,0],[0,2,0]],float);t=np.array([[0,1,2],[0,2,3]])
        source=np.array([[[.2,.2,0],[1.8,.2,0],[.2,1.8,0]]])
        class Sources:
            def get(self,key):return {'kind':'original_scene','record':{'isRenderEnabled':False,'collisionType':'Visible Mesh Final'},'triangles':source,'shape':'verified-original.dae','metadata':{'geometry_parts':[{'node_path':['only_original_node']}]}}
        r=coplanar_collision_ownership(v,t,Sources(),['source'])
        self.assertAlmostEqual(r['report']['delegated_projected_area_m2'],1.28)
        self.assertAlmostEqual(r['report']['render_area_before_m2'],r['report']['render_area_after_m2'])
        self.assertTrue(any(not x for x in r['collision_enabled']));self.assertTrue(any(r['collision_enabled']))
        from p40_terrain import boundary_edges
        edges=boundary_edges(r['vertices'],r['triangles']);mid=r['vertices'][edges,:2].mean(1)
        self.assertTrue(np.all(shapely.distance(shapely.points(mid),shapely.box(0,0,2,2).boundary)<1e-8))
        self.assertTrue(np.array_equal(r['vertices'][:len(v)],v))
    def test_unverified_or_visible_collider_never_claims_collision_ownership(self):
        v=np.array([[0,0,0],[1,0,0],[0,1,0]],float);t=np.array([[0,1,2]])
        class Sources:
            def get(self,key):return {'kind':'original_scene','record':{'isRenderEnabled':True,'collisionType':'None'},'triangles':v[t],'shape':'original.dae','metadata':{'geometry_parts':[{'node_path':['source']}]}}
        with self.assertRaises(ValueError):coplanar_collision_ownership(v,t,Sources(),['source'])
    def test_actual_roadother_56_thin_boolean_and_neighbor_cut_regression(self):
        # Actual failed owner04 case: rounded intersection subtraction plus
        # unpropagated thin-ring cuts left an11.46m T-seam.  Reuse its exact
        # original faces and source collider rather than inventing a proxy.
        a=np.load(DATA/'p40r/terrain_seed05/regional_geometry.npz');v=a['vertices'];t=a['triangles'][[76981,76983]]
        used=np.unique(t);remap=np.full(len(v),-1,int);remap[used]=np.arange(len(used));localv=v[used];localt=remap[t]
        source=SourceCache()
        try:r=coplanar_collision_ownership(localv,localt,source,[STRONG[1]])
        finally:source.close()
        self.assertAlmostEqual(r['report']['delegated_projected_area_m2'],.5444627247725045,places=10)
        from p40_terrain import boundary_edges
        original=shapely.union_all(shapely.polygons(localv[localt,:2]));e=boundary_edges(r['vertices'],r['triangles']);mid=r['vertices'][e,:2].mean(1)
        self.assertTrue(np.all(shapely.distance(shapely.points(mid),original.boundary)<1e-6))
        self.assertLess(abs(r['report']['render_area_before_m2']-r['report']['render_area_after_m2']),1e-8)

if __name__=='__main__':unittest.main()
