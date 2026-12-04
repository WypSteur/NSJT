"""Generated side-terrain geometry/provenance tests, not native contact tests."""
import copy
import json
import sys
import unittest
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import p33_landscape as landscape


def example():
    frames=[]
    for i in range(5):
        width=4+i
        frames.append({'distance_m':float(i*20), 'position':[float(i*20),0.,20.],
                       'cross_section':[[float(i*20),width/2,20.], [float(i*20),-width/2,20.]]})
    return {'planning_geometry_passed':True,'surface':{'passed':True},'id':'existing_math_fixture','frames':frames}


class LandscapeTests(unittest.TestCase):
    def test_variable_width_side_mesh_and_dem_query_identity(self):
        c=example();frozen=copy.deepcopy(c);p=dict(landscape.PROFILE,frame_stride=1)
        # Reference is intentionally far from game XY; the two DEM deltas must
        # not be disguised as the same geographical height measurement.
        ref=np.array([[1000.,500.],[1080.,500.]])
        h=lambda q: 100+np.asarray(q)[:,0]*.01+np.asarray(q)[:,1]*.05
        artifact=landscape.generate(c,ref,h,lambda q:np.full(len(q),500),profile=p)
        self.assertEqual(c,frozen)
        self.assertEqual(artifact['report']['road_width_range_m'],[4.,8.])
        self.assertEqual(len(artifact['query_ledger']),5+2*len(artifact['vertices']))
        queries={r['query_id']:r for r in artifact['query_ledger']}
        self.assertEqual(len(queries),len(artifact['query_ledger']))
        for row in artifact['vertex_ledger']:
            a=queries[row['reference_query_id']];b=queries[row['literal_world_XY_query_id']]
            self.assertNotEqual(a['query_local_xy_m'],b['query_local_xy_m'])
            self.assertAlmostEqual(row['world_xyz_m'][2]-a['GSI_ground_height_m'],row['generated_Z_minus_warped_reference_DEM_m'])
            self.assertAlmostEqual(row['world_xyz_m'][2]-b['GSI_ground_height_m'],row['generated_Z_minus_literal_XY_DEM_m'])
        lane=Polygon([[0,2],[20,2.5],[40,3],[60,3.5],[80,4],[80,-4],[60,-3.5],[40,-3],[20,-2.5],[0,-2]])
        for face in artifact['triangles']:
            self.assertLess(Polygon(artifact['vertices'][face,:2]).intersection(lane).area,1e-8)

    def test_deterministic_generated_arrays_and_provenance(self):
        h=lambda q:np.asarray(q)[:,1]*.01+10
        kwargs={'profile':dict(landscape.PROFILE,frame_stride=1)}
        a=landscape.generate(example(),[[0,100],[80,100]],h,None,**kwargs)
        b=landscape.generate(example(),[[0,100],[80,100]],h,None,**kwargs)
        np.testing.assert_array_equal(a['vertices'],b['vertices'])
        np.testing.assert_array_equal(a['triangles'],b['triangles'])
        self.assertEqual(landscape.json_bytes(a['vertex_ledger']),landscape.json_bytes(b['vertex_ledger']))
        self.assertEqual(landscape.json_bytes(a['query_ledger']),landscape.json_bytes(b['query_ledger']))
        self.assertEqual(a['report']['new_forest_placements'],0)
        self.assertFalse(a['report']['runtime_ready'])

    def test_required_dem_gap_rejected_literal_gap_retained_unknown(self):
        with self.assertRaisesRegex(ValueError,'coverage gap'):
            landscape.generate(example(),[[0,100],[80,100]],lambda q:np.full(len(q),np.nan),None)
        def h(q):
            return np.where(q[:,1]>50,100.,np.nan)
        a=landscape.generate(example(),[[0,100],[80,100]],h,None)
        self.assertTrue(all(x['generated_Z_minus_literal_XY_DEM_m'] is None for x in a['vertex_ledger']))
        self.assertNotIn(b'NaN',landscape.json_bytes(a['query_ledger']))

    def test_failed_road_or_inside_lane_offset_rejected(self):
        bad=example();bad['surface']['passed']=False
        with self.assertRaisesRegex(ValueError,'road geometry'):
            landscape.generate(bad,[[0,0],[80,0]],lambda q:np.zeros(len(q)),None)
        for offsets in [[0,10],[-1,10],[.25,.25]]:
            with self.assertRaisesRegex(ValueError,'side-only'):
                landscape.generate(example(),[[0,0],[80,0]],lambda q:np.zeros(len(q)),None,
                                   profile=dict(landscape.PROFILE,lateral_offsets_from_road_edge_m=offsets))

    def test_explicit_top_edge_attachment_and_bounded_measured_footprint(self):
        p=dict(landscape.PROFILE,frame_stride=1,lateral_offsets_from_road_edge_m=[0,1.5,5,15,30],
               attach_to_generated_road_top_edge=True,shoulder_fall_distance_m=1.5,
               lateral_extent_adaptations=[{'side':-1,'plateau_interval_m':[0,20],
                   'taper_distance_m':20,'outer_extent_from_road_edge_m':12,
                   'source_contact_evidence':{'test':'Measured footprint behavior fixture'}}])
        a=landscape.generate(example(),[[0,100],[80,100]],lambda q:np.full(len(q),20.),None,profile=p)
        for side,offset in [(0,0),(1,25)]:
            for i,f in enumerate(example()['frames']):
                self.assertEqual(a['vertices'][offset+i*5].tolist(),f['cross_section'][0 if side==0 else -1])
        right=np.array([r['actual_outer_side_band_extent_m'] for r in a['vertex_ledger'][25:]])[::5]
        np.testing.assert_array_equal(right,[12,12,30,30,30])
        self.assertFalse(a['report']['runtime_ready'])

    def test_actual_zero_gap_03_shares_all_physical_road_edge_vertices(self):
        root=Path(r'D:\NotSoJapanToge_Geodata\p33\landscape03')
        report=landscape.read(root/'terrain_plan.json');a=np.load(root/'terrain_geometry.npz')
        candidate=landscape.read(report['provenance']['candidate_file']);n=len(candidate['frames']);cols=5
        self.assertEqual(report['schema'],'nsjt-p33-landscape-plan/2')
        self.assertEqual(report['terrain_chainage_rows'],n)
        self.assertEqual(report['min_lateral_setback_m'],0)
        for side,index in [(0,0),(1,-1)]:
            expected=np.array([f['cross_section'][index] for f in candidate['frames']])
            actual=a['vertices'][side*n*cols:(side+1)*n*cols:cols]
            np.testing.assert_array_equal(actual,expected)
        self.assertEqual(landscape.sha(report['provenance']['generator_file']),report['provenance']['generator_sha256'])

    def test_actual_7500_candidate_output_has_full_provenance_and_lane_exclusion(self):
        root=Path(r'D:\NotSoJapanToge_Geodata\p33\landscape01')
        report=landscape.read(root/'terrain_plan.json');ledger=landscape.read(root/'terrain_vertex_provenance.json')
        queries=landscape.read(root/'DEM_queries.json');a=np.load(root/'terrain_geometry.npz')
        candidate=landscape.read(report['provenance']['candidate_file'])
        self.assertEqual(landscape.sha(report['provenance']['candidate_file']),report['provenance']['candidate_sha256'])
        full=[np.asarray(f['cross_section']) for f in candidate['frames']]
        lane=Polygon(np.concatenate(([s[0,:2] for s in full],[s[-1,:2] for s in full[::-1]])))
        self.assertEqual(len(ledger),len(a['vertices']))
        self.assertEqual(len(queries),report['all_DEM_queries_recorded'])
        self.assertEqual(len(a['triangles']),6016)
        for face in a['triangles']:
            self.assertLess(Polygon(a['vertices'][face,:2]).intersection(lane).area,1e-7)
        self.assertGreater(report['road_width_range_m'][1]-report['road_width_range_m'][0],1.)
        self.assertFalse((root/'main.level.json').exists())
        self.assertEqual(list(root.glob('*.zip')),[])


if __name__=='__main__':unittest.main()
