"""Actual ray, coverage and declared camera behavior, never native proof."""
from pathlib import Path
import json,sys,tempfile,unittest
import numpy as np
from shapely.geometry import box
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r_visibility import TriangleScene,declared_cameras,coverage_envelope,visible_boundaries,repaired_composition,reconstructed_field,verified_context,build_dependency_receipt,sha,analyze,load

def square(z=0,x=0,size=10):
    a=np.array([[x,-size,z],[x+size,-size,z],[x+size,size,z],[x,size,z]],float)
    return a[np.array([[0,1,2],[0,2,3]])]

class VisibilityTests(unittest.TestCase):
    def test_exact_triangle_hits_are_sorted_occlusion_not_xy_coverage(self):
        # A vertical mountain occludes a horizontal ground behind it.
        wall=np.array([[[5,-20,-20],[5,20,-20],[5,20,20]],[[5,-20,-20],[5,20,20],[5,-20,20]]],float)
        scene=TriangleScene([('ground',square(0,0,20)),('mountain',wall)],leaf_size=1)
        hit=scene.ray([0,0,3],[10,0,-1])
        self.assertEqual(hit['layer'],'mountain');self.assertAlmostEqual(hit['point'][0],5)
        self.assertIsNone(scene.ray([0,0,30],[1,0,0]))

    def test_backface_hit_retains_underside_orientation(self):
        scene=TriangleScene([('upward_surface',square())])
        self.assertGreater(scene.ray([2,0,-1],[0,0,1])['normal_dot_ray'],0)
        self.assertLess(scene.ray([2,0,1],[0,0,-1])['normal_dot_ray'],0)
        self.assertIsNone(scene.ray([2,0,1],[1,0,0]))

    def test_endpoint_distance_and_nonfinite_reject(self):
        scene=TriangleScene([('ground',square())])
        self.assertIsNone(scene.ray([2,0,3],[0,0,-1],maximum=2.9))
        self.assertAlmostEqual(scene.ray([2,0,3],[0,0,-1])['distance_m'],3)
        with self.assertRaises(ValueError):scene.ray([0,0,0],[0,0,0])
        with self.assertRaises(ValueError):TriangleScene([('bad',np.full((1,3,3),np.nan))])

    def test_cameras_both_directions_true_declared_offsets_and_extrema(self):
        frames=[{'distance_m':float(i*100),'position':[i*100,0,10+abs(5-i)]}for i in range(11)]
        cameras=declared_cameras(frames,{'route_spacing_m':600})
        self.assertEqual(set(r['kind']for r in cameras),{'chase','cockpit'})
        self.assertEqual(set(r['travel_direction']for r in cameras),{-1,1})
        c=next(r for r in cameras if r['road_frame']==0 and r['kind']=='chase'and r['travel_direction']==1)
        np.testing.assert_allclose(c['eye_xyz'],[-6,0,18])
        self.assertTrue(any(r['road_frame']==10 for r in cameras))

    def test_adaptive_envelope_only_justified_cells_and_deterministic(self):
        a,cells=coverage_envelope(box(0,0,1,1),[[100,100],[100,100],[200,100]],50)
        b,other=coverage_envelope(box(0,0,1,1),[[200,100],[100,100]],50)
        self.assertEqual(cells,other);self.assertEqual(a.wkb,b.wkb)
        self.assertEqual(len(cells),2);self.assertEqual(a.area,5001)
        connected,_=coverage_envelope(box(0,0,1,1),[[100,100],[200,100]],50,concavity=.12)
        self.assertEqual(connected.geom_type,'Polygon');self.assertGreater(connected.area,a.area)
        with self.assertRaises(ValueError):coverage_envelope(box(0,0,1,1),[[100,100]],50,concavity=2)

    def test_actual_boundary_occlusion_distinguishes_visible_edge_from_hidden(self):
        ground=square();wall=np.array([[[5,-20,-20],[5,20,-20],[5,20,20]],[[5,-20,-20],[5,20,20],[5,-20,20]]],float)
        camera=[{'id':'declared','eye_xyz':[-2,0,3]}]
        a=visible_boundaries(TriangleScene([('ground',ground)]),ground,camera,spacing=2,maximum=100)
        b=visible_boundaries(TriangleScene([('ground',ground),('wall',wall)]),ground,camera,spacing=2,maximum=100)
        self.assertEqual(a['actual_mesh_boundary_edges'],4)
        self.assertGreater(a['distinct_visible_samples'],b['distinct_visible_samples'])

    def test_missing_sky_does_not_invent_ground_or_pass_without_expected_model(self):
        frames=[{'distance_m':float(i),'position':[i,0,1]}for i in range(3)]
        with tempfile.TemporaryDirectory()as d:
            output=Path(d)/'one'
            r=analyze([('actual_ground',square())],frames,box(0,-10,10,10),output,
                config={'lateral_degrees':[0],'pitch_degrees':[10,45],'distance_samples_m':[20]})
            self.assertEqual(r['gate'],'Unknown');self.assertEqual(r['ground_probe_counts'],{})
            self.assertEqual(r['actual_coverage_area_m2'],r['proposed_coverage_area_m2'])
            self.assertTrue(all(x['classification']=='normal_sky_or_unresolved_horizon'for x in json.loads((output/'rays.json').read_text())))
            with self.assertRaises(ValueError):analyze([('g',square())],frames,box(0,0,1,1),output)

    def test_expected_visible_ground_marks_risk_but_occluded_ground_does_not(self):
        frames=[{'distance_m':float(i),'position':[i,0,1]}for i in range(3)]
        wall=np.array([[[5,-100,-10],[5,100,-10],[5,100,100]],[[5,-100,-10],[5,100,100],[5,-100,100]]])
        config={'lateral_degrees':[0],'pitch_degrees':[10],'distance_samples_m':[20],'coverage_cell_m':10}
        with tempfile.TemporaryDirectory()as d:
            a=analyze([('ground',square())],frames,box(0,-10,10,10),Path(d)/'a',config=config,expected_surface=lambda xy:np.zeros(len(xy)))
            b=analyze([('ground',square()),('wall',wall)],frames,box(0,-10,10,10),Path(d)/'b',config=config,expected_surface=lambda xy:np.zeros(len(xy)))
            self.assertGreater(a['ground_probe_counts']['uncovered_expected_ground_visible'],b['ground_probe_counts']['uncovered_expected_ground_visible'])
            self.assertGreater(b['ground_probe_counts']['expected_ground_occluded'],0)

    def test_lower_plane_xy_footprint_is_not_proof_of_expected_3d_skyline(self):
        frames=[{'distance_m':float(i),'position':[i,0,1]}for i in range(3)]
        with tempfile.TemporaryDirectory()as d:
            r=analyze([('low_plane',square(0,-100,200))],frames,box(-100,-100,100,100),Path(d)/'a',
                config={'lateral_degrees':[0],'pitch_degrees':[10],'distance_samples_m':[20]},
                expected_surface=lambda xy:np.full(len(xy),20.))
            self.assertGreater(r['ground_probe_counts']['expected_skyline_unrealized_inside_footprint'],0)
            self.assertEqual(r['gate'],'Unknown')

    def test_far_lower_plane_hit_is_not_expected_landscape_acceptance(self):
        frames=[{'distance_m':float(i),'position':[i,0,1]}for i in range(3)]
        with tempfile.TemporaryDirectory()as d:
            r=analyze([('low_plane',square(-100,-10000,20000))],frames,box(-10000,-10000,10000,10000),Path(d)/'a',
                config={'lateral_degrees':[0],'pitch_degrees':[10],'distance_samples_m':[250]},
                expected_surface=lambda xy:np.full(len(xy),-10.))
            self.assertGreater(r['ground_probe_counts']['actual_surface_visible_beyond_expected_target'],0)
            self.assertEqual(r['gate'],'Unknown')

    def test_real_actual_surface_height_and_line_of_sight_qualifies_interpolation(self):
        frames=[{'distance_m':float(i),'position':[i,0,1]}for i in range(3)]
        with tempfile.TemporaryDirectory()as d:
            r=analyze([('generated_regional',square(0,-100,200))],frames,box(-100,-100,100,100),Path(d)/'a',
                config={'lateral_degrees':[0],'pitch_degrees':[10],'distance_samples_m':[20]},
                expected_surface=lambda xy:{'z':np.full(len(xy),.05),'tolerance_m':np.full(len(xy),.10)})
            self.assertGreater(r['ground_probe_counts']['expected_ground_realized_by_actual_visible_surface'],0)
            self.assertEqual(r['gate'],'Passed bounded sampled geometric model')

    def test_actual_complete_repair_is_not_appended_to_historical_seed(self):
        # Actual retained artifact exposes the integration trap: the repair
        # contains all retargeted generated faces, not just its six new faces.
        root=Path(r'D:\NotSoJapanToge_Geodata\p40r')
        v,t,_=repaired_composition(root/'terrain_seed03/regional_geometry.npz',root/'boundary_repair02/generated_geometry.npz')
        self.assertEqual(len(t),440314)
        original=np.load(root/'terrain_seed03/regional_geometry.npz')
        self.assertFalse(np.array_equal(t[:len(original['triangles'])],original['triangles']))
        with tempfile.TemporaryDirectory()as d:
            wrong=Path(d)/'different.npz';np.savez(wrong,vertices=np.zeros((3,3)),triangles=[[0,1,2]])
            with self.assertRaises(ValueError):repaired_composition(wrong,root/'boundary_repair02/generated_geometry.npz')

    def test_exact_saved_successor_intended_function_reloads(self):
        root=Path(r'D:\NotSoJapanToge_Geodata');context=load(root/'p40/context01/context.json')
        frames=load(context['candidate_path'])['frames'];terrain=root/'p40r/terrain_seed04'
        field,dem,report=reconstructed_field(context,frames,terrain)
        try:
            a=np.load(terrain/'regional_geometry.npz');vertices=a['vertices'][::500]
            values=field(vertices[:,:2])
            expected_status='Matched generating code'if report['terrain_generator_sha256']==report['mesh_compiler_sha256']else 'Current intended function versus historical mesh; do not claim historical function reproduction'
            self.assertEqual(report['height_function_version_status'],expected_status)
            np.testing.assert_allclose(values['z'],vertices[:,2],atol=1e-8,rtol=0)
            self.assertTrue((values['tolerance_m']>0).all())
        finally:dem.close()

    def test_retained_actual_source_context_hash_guard(self):
        path=Path(r'D:\NotSoJapanToge_Geodata\p40\context01\context.json');context=verified_context(path)
        with tempfile.TemporaryDirectory()as d:
            bad=Path(d)/'not_source.npz';bad.write_bytes(b'changed source context')
            context['boundary_npz']=str(bad);document=Path(d)/'context.json';document.write_text(json.dumps(context))
            with self.assertRaises(ValueError):verified_context(document)

    def test_supplementary_receipt_verifies_files_and_mesh_compiler_without_relabelling_timing(self):
        root=Path(r'D:\NotSoJapanToge_Geodata\p40r')
        receipt=root/'seed05_code_receipt_during_build.json'
        historical=load(receipt)['hashes']
        compiler=next(pin for path,pin in historical.items() if Path(path).name=='p40r_terrain.py')
        report,pins=build_dependency_receipt(receipt,compiler)
        self.assertIn('During seed05',report['timing']);self.assertIn('not a pre-build',report['status'])
        historical_geodata=next(Path(path) for path in historical if Path(path).name=='p40r_geodata.py')
        self.assertEqual(pins['p40r_geodata.py'],sha(historical_geodata))
        with self.assertRaises(ValueError):build_dependency_receipt(receipt,'other compiler')
        with tempfile.TemporaryDirectory()as d:
            document=Path(d)/'receipt.json';value=load(receipt)
            key=next(iter(value['hashes']));value['hashes'][key]='0'*64;document.write_text(json.dumps(value))
            with self.assertRaises(ValueError):build_dependency_receipt(document,compiler)

if __name__=='__main__':unittest.main()
