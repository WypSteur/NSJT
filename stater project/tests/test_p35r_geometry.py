"""Discriminating independent geometry checks, including actual source evidence."""
import json
import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p35r_geometry as g

class GeometryTests(unittest.TestCase):
    def placement(self,yaw):
        return {'yaw_degrees':yaw,'translation_xyz_m':[40,-3,7],'scale':1,'source_anchor_xy_m':[0,0]}

    def test_source_pitch_roll_nonuniform_scale_then_stage_yaw(self):
        # Explicit three native column vectors, asymmetric authored orientation.
        s={'rotationMatrix':[0,1,0, 0,0,1, 1,0,0], 'position':[4,5,6],'scale':[2,3,4]}
        actual=g.world_points([[1,2,3]],s,self.placement(90))[0]
        # Scale=>[2,6,12], source=>[12,2,6], pos=>[16,7,12], yaw=>[-7,16,12].
        np.testing.assert_allclose(actual,[33,13,19],atol=1e-12)
        wrong=np.array([[1,2,3]])*s['scale']@np.array(s['rotationMatrix']).reshape(3,3).T+s['position']
        self.assertFalse(np.allclose(wrong,g.source_points([[1,2,3]],s)))

    def test_omitted_source_orientation_and_scale(self):
        np.testing.assert_allclose(g.source_points([[3,4,5]],{}),[[3,4,5]])

    def test_source_anchor_rejected(self):
        p=self.placement(0);p['source_anchor_xy_m']=[2,0]
        with self.assertRaises(ValueError):g.stage_matrix(p)

    def test_forest_union_encloses_both_interpretations(self):
        a=.37;c,s=np.cos(a),np.sin(a)
        source={'rotationMatrix':[c,-s,0,s,c,0,0,0,1],'scale':2,'pos':[3,2,1]}
        b=[[-1,-2,0],[2,4,8]];p=self.placement(-24);r,t=g.stage_matrix(p)
        envelope=g.forest_bounds(b,source,p)
        for m in g.forest_matrices(source):
            points=(g.corners(b)*2@m.T+source['pos'])@r.T+t
            self.assertTrue(np.all(points>=envelope[0]-1e-12));self.assertTrue(np.all(points<=envelope[1]+1e-12))

    def test_projection_retains_height_discrimination(self):
        tri=np.array([[[0,0,2],[2,0,2],[0,2,2]]])
        np.testing.assert_allclose(g.projection_heights([.5,.5,20],tri),[2])
        self.assertEqual(len(g.projection_heights([3,3,2],tri)),0)

    def test_actual_captured_failure_is_not_corrected_geometry(self):
        result=g.load(g.DATA/'p35i/failure_qa_forest01/analysis.json')
        self.assertEqual(result['counts'],{'akina':44024,'akagi':25313})
        self.assertEqual(len(result['nearby_road_objects']),3)
        self.assertGreater(max(x['native_minus_intended_vertex_max_m'] for x in result['nearby_road_objects']),21)
        for row in result['nearby_road_objects']:
            # Captured native columns are serialized triplets, not the original
            # compiler's intended yaw basis. This is a real negative witness.
            submitted=np.asarray(row['submitted_matrix']).reshape(3,3)
            np.testing.assert_allclose(row['native_basis'],submitted.T,atol=1e-7)
            self.assertFalse(np.allclose(submitted,submitted.T))

    def test_actual_parking_surface_contacts_are_removed_without_tree_deletion(self):
        result=g.load(g.DATA/'p35r/parking_details01/forest_shape_contact_summary.json')
        self.assertTrue(result['source_corrected_contact_identity_sets_equal'])
        self.assertEqual(result['summary']['source']['shape_contact_items'],0)
        self.assertEqual(result['summary']['corrected']['shape_contact_items'],0)
        self.assertEqual(result['summary']['failed']['shape_contact_items'],6)
        origin=g.load(g.DATA/'p35r/parking_details01/parking_regression.json')
        self.assertEqual(origin['origin_projection_counts'],{'source':0,'failed':17,'corrected':0})
        self.assertEqual(origin['forest_examined'],865)

    def test_requalified_actual_connector_has_only_named_boundary_contacts(self):
        for kind in ('road','landscape'):
            r=g.load(g.DATA/'p35r/geometry_qualification01'/(kind+'_surface_qualified.json'))
            self.assertEqual(r['unqualified_intersections'],[])
            self.assertEqual(len(r['anticipated_junction_contacts']),3)
            self.assertEqual(r['geometry_sha256'],g.digest(g.CANDIDATE/'geometry.npz' if kind=='road' else g.DATA/'p33/landscape03/terrain_geometry.npz'))

if __name__=='__main__':unittest.main()
