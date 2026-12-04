import json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p33_clearance as c
import p32_placement as placement


def pose(x=0,y=0,z=0,yaw=0,anchor=(0,0)):
    return {'schema':placement.SCHEMA,'yaw_degrees':yaw,'translation_xyz_m':[x,y,z],'source_anchor_xy_m':list(anchor),'scale':1}

class Clearance33Tests(unittest.TestCase):
    def test_matrix_exact_v2_anchor_xyz_yaw_and_relative_shape(self):
        p=pose(80,-3,12,27,(10,-20));points=np.array([[0,0,0],[10,-20,3],[2,4,-8.]])
        result=c.apply_transform(points,c.rigid_matrix(p));expected=np.array([placement.point(v.tolist(),p) for v in points])
        np.testing.assert_allclose(result,expected,rtol=0,atol=1e-13)
        np.testing.assert_allclose(np.linalg.norm(np.diff(result,axis=0),axis=1),np.linalg.norm(np.diff(points,axis=0),axis=1))
        np.testing.assert_allclose(np.diff(result[:,2]),np.diff(points[:,2]),rtol=0,atol=0)

    def test_rotated_bounds_preserve_corner_envelope_not_translation_only(self):
        b=c.transformed_bounds([[0,0,0],[10,1,2]],c.rigid_matrix(pose(0,0,4,90)))
        np.testing.assert_allclose(b,[[-1,0,4],[0,10,6]],atol=1e-12)
        self.assertTrue(c.relevant_boxes(b,[[[-.6,8,5],[-.4,9,5.5]]]))
        self.assertFalse(c.relevant_boxes(b,[[[8,0,5],[9,1,5.5]]]))

    def test_reject_nonrigid_and_bad_bounding_inputs(self):
        p=pose();p['scale']=.9
        with self.assertRaises(ValueError):c.rigid_matrix(p)
        with self.assertRaises(ValueError):c.transformed_bounds([[1,0,0],[0,1,1]],np.eye(4))

    def test_crown_included_in_broadphase_and_unknown_never_clear(self):
        frames=[{'position':[i,0,0],'left':[i,2,0],'right':[i,-2,0],
                 'cross_section':[[i,2,0],[i,0,.8],[i,-2,0]],'tangent':[1,0,0],'distance_m':i} for i in [0,10]]
        obstacle={'id':'overhead','bounds':[[3,-1,3],[4,1,3.1]],'triangles':np.array([[[3,-1,3],[4,-1,3],[3,1,3]]])}
        coverage={'unsupported_bounds':[]}
        def fake(boxes,*args):
            self.assertGreaterEqual(np.asarray(boxes)[:,1,2].max(),3.3)
            return [obstacle],coverage
        with patch.object(c,'source_obstacles',side_effect=fake):
            report=c.evaluate(frames,{'akina':pose(),'akagi':pose(100)})
        self.assertEqual(report['status'],'Blocked')
        self.assertEqual(report['runtime_drivable'],'Unknown; no BeamNG launch or tire-contact test')
        with patch.object(c,'source_obstacles',return_value=([],{'unsupported_bounds':['lostsource']})):
            report=c.evaluate(frames,{'akina':pose(),'akagi':pose(100)})
        self.assertEqual(report['status'],'Unknown')
        self.assertEqual(report['unresolved'][0]['id'],'lostsource')

    def test_exact_seam_only_no_near_endpoint_blanket_exemption(self):
        frames=[{'position':[i,0,0],'left':[i,2,0],'right':[i,-2,0],'distance_m':i,'tangent':[1,0,0]} for i in [0,10]]
        t=np.array([[[-1,2,0],[0,-2,0],[0,2,0]],[[.02,-1,0],[.02,1,0],[.02,0,2]]])
        obstacle={'id':'source-road','kind':'source_collision','bounds':[t.min(axis=(0,1)),t.max(axis=(0,1))],'triangles':t}
        with patch.object(c,'source_obstacles',return_value=([obstacle],{'unsupported_bounds':[]})):
            result=c.evaluate(frames,{'akina':pose(),'akagi':pose(100)},junctions=[{'obstacle_id':'source-road','end':'start'}])
        self.assertEqual(result['status'],'Blocked')
        self.assertIn(1,result['refined_intersections'][0]['triangle_indices'])
        self.assertNotIn(0,result['refined_intersections'][0]['triangle_indices'])

    def test_actual_generated_surface_contact_not_ignored_as_ground(self):
        v=np.array([[0,0,0],[2,0,0],[0,2,0]],float)
        tri=np.array([[[.5,.5,-1],[.5,.5,1],[.5,1,0]]])
        o={'id':'terrain-or-wall','kind':'source_terrain','bounds':[tri.min(axis=(0,1)),tri.max(axis=(0,1))],'triangles':tri}
        with patch.object(c,'source_obstacles',return_value=([o],{'unsupported_bounds':[]})):
            r=c.evaluate_surfaces(v,[[0,1,2]],{'akina':pose(),'akagi':pose(100)})
        self.assertEqual(r['status'],'Blocked')
        self.assertEqual(r['intersections'][0]['id'],'terrain-or-wall')
        with self.assertRaises(ValueError):c.evaluate_surfaces(v,[[0,1,4]],{})

    def test_actual_retained_source_index_all_instances_and_safe_exclusions(self):
        index=c.source_index()
        cov=index['coverage']
        self.assertEqual(cov['source_scene_records'],2448);self.assertEqual(cov['source_tsstatic'],2362)
        self.assertEqual(cov['forest_placements'],69337);self.assertEqual(cov['terrain_records'],2)
        self.assertEqual(len(index['instances']),71689);self.assertFalse(cov['unsupported_bounds'])
        self.assertEqual(cov['approved_shell_exclusions'],8)
        self.assertTrue(all(r['collisionType']=='None' for r in cov['exclusion_records']))
        self.assertEqual(len({r['id'] for r in index['instances']}),len(index['instances']))

    def test_actual_source_junction_clip_cannot_extrapolate_outside_triangle(self):
        # Actual Akina road_59 source triangle89 and first narrow crown-strip
        # tetrahedron in engineering02. Legacy tolerance/plane inconsistency
        # produced a point 0.2759 m beyond the entire source triangle.
        tri=np.array([[-7361.89399123086,2170.617526722011,668.0317],[-7362.260552827058,2167.7998806128994,668.0184],[-7358.29243569724,2167.2900066637317,668.0169]])
        tet=np.array([[-7358.29243569724,2167.2900066637317,667.6169],[-7356.310485081946,2167.021959057507,667.6156112891217],[-7356.3104850528,2167.0219592730327,667.6156112900348],[-7356.310485081946,2167.021959057507,670.5156112891217]])
        points=c._clip_triangle_tetra(tri,tet,1e-7)
        self.assertGreater(len(points),0)
        self.assertLess(np.linalg.norm(points-tri[-1],axis=1).max(),1e-7)
        self.assertTrue(np.all(points>=tri.min(axis=0)-1e-10))
        self.assertTrue(np.all(points<=tri.max(axis=0)+1e-10))

    def test_actual_accepted_stage_layout_skybox_bounds_refined_not_excluded(self):
        r=c.stage_overlap({'akina':pose(),'akagi':pose(4760.9279)})
        self.assertGreater(r['raw_aabb_candidate_pairs'],0)
        self.assertEqual(r['skybox_triangle_bounds_discharged_pairs'],r['raw_aabb_candidate_pairs'])
        self.assertEqual(r['aabb_candidate_pairs'],0)
        self.assertEqual(r['stage_instance_counts'],{'akina':45027,'akagi':26662})

    def test_named_contact_policy_cannot_waive_interior_or_unlisted_source(self):
        identity=next(iter(c.P33_BOUNDED_JUNCTION_SOURCES));frames=[{}, {}, {}]
        detail={'id':identity,'segment':0,'end':'start','outward_station_m':[0,.001],
                'height_above_section_m':[.01,.011],'max_distance_from_section_polyline_m':.011}
        raw={'status':'Blocked','refined_intersections':[{'id':identity,'segment':0}],
             'junction_contact_details':[detail],'unresolved':[]}
        self.assertFalse(c.qualify_frame_contacts(raw,frames)['unqualified_intersections'])
        detail['segment']=1;raw['refined_intersections'][0]['segment']=1
        self.assertEqual(c.qualify_frame_contacts(raw,frames)['status'],'Blocked')
        detail['segment']=0;raw['refined_intersections'][0]['segment']=0
        detail['outward_station_m']=[0,.006]
        self.assertEqual(c.qualify_frame_contacts(raw,frames)['status'],'Blocked')
        detail['outward_station_m']=[0,.001];detail['id']='unlisted-source';raw['refined_intersections'][0]['id']='unlisted-source'
        self.assertEqual(c.qualify_frame_contacts(raw,frames)['status'],'Blocked')

    def test_cache_outputs_are_immutable(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'data.json';c.immutable_json(path,{'x':1});before=path.stat().st_mtime_ns
            c.immutable_json(path,{'x':1});self.assertEqual(path.stat().st_mtime_ns,before)
            with self.assertRaises(ValueError):c.immutable_json(path,{'x':2})

if __name__=='__main__':unittest.main()

