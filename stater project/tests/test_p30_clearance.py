import sys
import unittest
import json
import tempfile
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p30_clearance import (check_sections, triangle_tetra_interior, swept_cells, check_generated_triangles,
    triangle_triangle_contacts, check_frames, clip_triangle_footprint, foundation_overrides, check_closed_volumes,
    qualify_retained_junctions, BOUNDED_JUNCTION_SOURCES, triangle_contact_points, aggregate_support_evidence)


class ClearanceTests(unittest.TestCase):
    def setUp(self):
        self.sections=np.array([[[0,2,0],[0,-2,0]],[[10,2,0],[10,-2,0]]],float)

    def obstacle(self,t):
        t=np.asarray(t,float).reshape(-1,3,3)
        return {'id':'wall','kind':'source_collision','triangles':t,
                'bounds':[t.min(axis=(0,1)),t.max(axis=(0,1))]}

    def test_full_width_edge_obstacle_without_centerline_hit(self):
        o=self.obstacle([[[4,1.8,0],[5,1.8,0],[4,1.8,2]]])
        self.assertEqual(check_sections(self.sections,[o])['status'],'Blocked')

    def test_aabb_overlap_not_triangle_intersection(self):
        o=self.obstacle([[[8,3,4],[12,1,4],[12,3,0]]])
        r=check_sections(self.sections,[o])
        self.assertEqual(r['broadphase_candidates'],1)
        self.assertFalse(r['refined_intersections'])

    def test_overhead_vehicle_clearance(self):
        o=self.obstacle([[[3,-1,2],[6,-1,2],[3,1,2]]])
        self.assertEqual(check_sections(self.sections,[o])['status'],'Blocked')
        self.assertFalse(check_sections(self.sections,[o],vehicle_height=1.)['refined_intersections'])

    def test_internal_tetra_plane_not_false_negative(self):
        t=np.array([[[0.2,0.2,0.3],[0.8,0.8,0.3],[0.5,0.5,0.8]]])
        s=np.array([[[0,1,0],[0,0,0]],[[1,1,0],[1,0,0]]],float)
        self.assertEqual(check_sections(s,[self.obstacle(t)],vehicle_height=1)['status'],'Blocked')

    def test_only_exact_named_source_edge_exception(self):
        t=[[[-1,2,0],[0,-2,0],[0,2,0]]]
        o=self.obstacle(t);j=[{'obstacle_id':'wall','end':'start','edge':self.sections[0]}]
        self.assertTrue(check_sections(self.sections,[o])['refined_intersections'])
        self.assertFalse(check_sections(self.sections,[o],junctions=j)['refined_intersections'])
        o=self.obstacle([[[0,-2,0],[0,2,0],[0,0,1]]])
        self.assertTrue(check_sections(self.sections,[o],junctions=j)['refined_intersections'])

    def test_no_endpoint_radius_exemption(self):
        o=self.obstacle([[[0.02,-1,0],[0.02,1,0],[0.02,0,2]]])
        j=[{'obstacle_id':'wall','end':'start','edge':self.sections[0]}]
        self.assertTrue(check_sections(self.sections,[o],junctions=j)['refined_intersections'])

    def test_missing_exact_geometry_is_unknown(self):
        o={'id':'unknown','bounds':[[1,-1,-1],[3,1,2]]}
        self.assertEqual(check_sections(self.sections,[o])['status'],'Unknown')

    def test_reject_bad_envelopes_and_junctions(self):
        with self.assertRaises(ValueError):swept_cells(np.zeros((2,2,3)))
        o=self.obstacle([[[0,-2,0],[0,2,0],[-1,0,0]]])
        with self.assertRaises(ValueError):
            check_sections(self.sections,[o],junctions=[{'obstacle_id':'wall','end':'start','edge':self.sections[0]+1}])

    def test_deterministic_reports(self):
        o=self.obstacle([[[4,1.8,0],[5,1.8,0],[4,1.8,2]]])
        self.assertEqual(check_sections(self.sections,[o]),check_sections(self.sections,[o]))

    def test_coplanar_disjoint_triangles_do_not_intersect(self):
        a=np.array([[0,0,0],[2,0,0],[0,2,0]],float)
        b=np.array([[[1.5,1.5,0],[3,1.5,0],[1.5,3,0]]])
        self.assertEqual(len(triangle_triangle_contacts(a,b)),0)

    def test_generated_support_surface_actual_contact(self):
        v=np.array([[0,0,0],[2,0,0],[0,2,0]],float)
        o=self.obstacle([[[.5,.5,-1],[.5,.5,1],[.5,1,0]]])
        self.assertEqual(check_generated_triangles(v,[[0,1,2]],[o])['status'],'Blocked')

    def test_crowned_endpoint_kept_in_clearance(self):
        frames=[{'left':[0,2,0],'right':[0,-2,0],'cross_section':[[0,2,0],[0,0,.2],[0,-2,0]]},
                {'left':[10,2,0],'right':[10,-2,0]}]
        o=self.obstacle([[[0,2,0],[0,0,.2],[-1,0,.2]],[[0,0,.2],[0,-2,0],[-1,0,.2]]])
        j=[{'obstacle_id':'wall','end':'start'}]
        self.assertFalse(check_frames(frames,[o],junctions=j)['refined_intersections'])

    def test_foundation_clips_whole_footprint_not_center_sample(self):
        triangle=np.array([[0,0,0],[10,0,10],[0,10,0]],float)
        foot=np.array([[4,1],[6,1],[6,3],[4,3]],float)
        clipped=clip_triangle_footprint(triangle,foot)
        self.assertAlmostEqual(clipped[:,2].max(),6.)
        self.assertTrue(np.all(clipped[:,:2]>=foot.min(axis=0)-1e-9))
        self.assertTrue(np.all(clipped[:,:2]<=foot.max(axis=0)+1e-9))
        # Reversing footprint winding must not alter clipped height.
        self.assertAlmostEqual(clip_triangle_footprint(triangle,foot[::-1])[:,2].max(),6.)

    def test_closed_pier_contains_source_without_boundary_intersection(self):
        v=np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]],float)
        o=self.obstacle([[[.2,.2,.4],[.4,.2,.4],[.2,.4,.4]]])
        report=check_closed_volumes([{'frame_index':3,'vertices':v,'bounds':[[0,0,0],[1,1,1]]}],[o])
        self.assertEqual(report['status'],'Blocked')

    def test_triangle_contact_points_line_and_coplanar_polygon(self):
        a=np.array([[0,0,0],[2,0,0],[0,2,0]],float)
        b=np.array([[.5,0,-1],[.5,0,1],[.5,2,0]],float)
        points=triangle_contact_points(a,b)
        self.assertAlmostEqual(points[:,0].min(),.5)
        self.assertTrue(np.allclose(points[:,2],0))
        self.assertAlmostEqual(points[:,1].max(),1.5)
        c=np.array([[.1,.1,0],[.3,.1,0],[.1,.3,0]])
        self.assertEqual(len(triangle_contact_points(a,c)),3)
        self.assertEqual(len(triangle_contact_points(a,c+[4,0,0])),0)

    def test_foundation_uses_footprint_peak_with_declared_gap(self):
        frames=[{'tangent':[1,0,0],'left':[0,2,20],'right':[0,-2,20]}]
        piers=[{'frame_index':0,'center_m':[0,0,18],'base_z_m':0}]
        obstacle=self.obstacle([[[-3,-3,5],[3,-3,11],[-3,3,5]]])
        rows=foundation_overrides(frames,{'pier_width_m':2},piers,[obstacle])
        self.assertEqual(len(rows),1)
        self.assertAlmostEqual(rows[0]['base_z_m'],9.02)
        self.assertEqual(rows[0]['provenance']['clearance_m'],.02)

    def test_aggregate_rejects_different_geometry_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp)
            binding={'candidate_fingerprint':'c','profile_fingerprint':'p','geometry_fingerprint':'g'}
            payloads={'binding.json':binding,
                'support_boundary.json':dict(binding,status='No boundary intersections',intersections=[],unresolved=[]),
                'pier_solid.json':dict(binding,status='Verified closed-volume clearance',intersections=[],unresolved=[]),
                'girder_solid.json':dict(binding,status='Verified closed-volume clearance',intersections=[],unresolved=[]),
                'deck_surface_qualified_v2.json':dict(binding,status='Verified generated deck surface with bounded retained-source junction contacts',
                    unqualified_intersections=[],anticipated_junction_contacts=[])}
            payloads['deck_surface_qualified_v2.json']['geometry_fingerprint']='different'
            for name,payload in payloads.items():(directory/name).write_text(json.dumps(payload))
            result=aggregate_support_evidence(directory)
            self.assertEqual(result['status'],'Blocked')
            self.assertFalse(result['checks']['fingerprints_match'])

    def test_bounded_named_policy_does_not_reclassify_unbounded_hits(self):
        identity=next(iter(BOUNDED_JUNCTION_SOURCES));frames=[{},{}]
        raw={'status':'Blocked','refined_intersections':[{'id':identity,'segment':0}],'unresolved':[]}
        detail={'id':identity,'segment':0,'end':'start','outward_station_m':[0,.004],
                'height_above_section_m':[0,.011],'max_distance_from_section_polyline_m':.011}
        self.assertIn('bounded',qualify_retained_junctions(raw,[detail],frames)['status'])
        detail['outward_station_m'][1]=.006
        self.assertEqual(qualify_retained_junctions(raw,[detail],frames)['status'],'Blocked')
        raw['refined_intersections'][0]['id']='different_source'
        self.assertEqual(qualify_retained_junctions(raw,[detail],frames)['status'],'Blocked')


if __name__=='__main__':unittest.main()
