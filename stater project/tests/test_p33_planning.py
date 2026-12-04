from pathlib import Path
import copy,json,sys,unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p33_alignment import make_curve,curvature_extrema,sample_curve,geographic_features,optimize
from p33_vertical import fit
from p33_geometry import deck_files,source_lattice
from p33_verify import topology,dependency_keys,float32_stress

ROOT=Path(__file__).resolve().parents[1]
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))


class Planning33(unittest.TestCase):
    def test_quintic_exact_headings_and_c2_no_curvature_hidden_between_samples(self):
        c=make_curve([[0,0],[500,100],[1000,400],[1500,100],[2000,0]],[[1,0],[1,0]],[1800,1800])
        np.testing.assert_allclose(c(0,1),[1800,0],atol=1e-10);np.testing.assert_allclose(c(1,1),[1800,0],atol=1e-10)
        np.testing.assert_allclose(c(0,2),[0,0],atol=1e-8);np.testing.assert_allclose(c(1,2),[0,0],atol=1e-8)
        exact=curvature_extrema(c,3.5);dense=sample_curve(c,100001)[-1]
        self.assertGreaterEqual(exact['max_curvature_per_m']+1e-9,float(dense.max()))

    def test_geographic_generalization_is_not_uniform_osm_scaling(self):
        p=ROOT/'reports/p32_routes01/final02/real_routes.json'
        if not p.exists():self.skipTest('Actual private route bundle absent')
        route=load(p)['routes'][0];before=copy.deepcopy(route);f=geographic_features(route)
        self.assertEqual(route,before);self.assertLessEqual(len(f['scaffold']),8)
        ratio=np.asarray(f['initial_design_segment_weights_m'])/f['source_reduced_segment_lengths_m']
        self.assertGreater(np.ptp(ratio),.05)
        self.assertTrue(f['source_bridge_way_ids'])

    def test_c2_grade_contexts_and_infeasible_relief_rejected(self):
        contexts=load(ROOT/'configs/p32_gameplay_relief.json')['contexts']
        c,r=fit(7500,668,60,80,.4,-.000526704,.038118811,contexts)
        self.assertTrue(r['passed']);self.assertLess(max(x['second_derivative_jump_per_m'] for x in r['internal_continuity']),1e-10)
        self.assertAlmostEqual(float(c(0,1)),-.000526704);self.assertAlmostEqual(float(c(7500,1)),.038118811)
        _,bad=fit(1000,668,600,900,.4,0,.038,contexts)
        self.assertFalse(bad['passed'])

    def test_reproducible_moving_waypoint_optimization_actual_reference(self):
        path=ROOT/'reports/p32_routes01/final02/real_routes.json'
        if not path.exists():self.skipTest('Actual route evidence absent')
        r=load(path)['routes'][0];a=optimize(r,[0,0],[[1,0],[.65,.76]],5000,3301)
        b=optimize(r,[0,0],[[1,0],[.65,.76]],5000,3301)
        np.testing.assert_array_equal(a['controls'],b['controls'])
        self.assertGreater(a['report']['maximum_control_movement_from_scaffold_m'],1)
        self.assertTrue(a['report']['passed'])

    def test_actual_closed_decks_and_exact_source_breakpoints(self):
        directory=Path(r'D:\NotSoJapanToge_Geodata\p33\engineering02')
        if not directory.exists():self.skipTest('Private P33 geometry absent')
        m=load(directory/'manifest.json');count=0
        for row in m['candidates']:
            if not row['geometry_materialized']:continue
            c=load(directory/row['id']/'candidate.json')
            for joint in c['surface']['joints']:
                self.assertLess(joint['max_source_vertex_gap_m'],1e-8)
                self.assertGreater(joint['incident_generated_faces_checked'],0)
            with np.load(directory/row['id']/'geometry.npz') as data:self.assertTrue(topology(data['vertices'],data['triangles'])['all_edges_valence2'])
            count+=1
        self.assertEqual(count,3)

    def test_actual_deck_bytes_reproduce_from_frozen_frames(self):
        directory=Path(r'D:\NotSoJapanToge_Geodata\p33\engineering02\haruna_akagi_1_5000_3301')
        if not directory.exists():self.skipTest('Private full generated deck absent')
        c=load(directory/'candidate.json');cfg=load(ROOT/'configs/p33_rural.json')
        files,*_=deck_files(c['frames'],c['id'],cfg['profile'])
        self.assertEqual(next(iter(files.values())),(directory/'road.dae').read_bytes())

    def test_incremental_dependencies_do_not_rebuild_accepted_library(self):
        i={'accepted_package':'a','DEM':'b','landuse':'c','route':'d','ports':'e','xy_algorithm':'f','z_algorithm':'g'}
        cfg={'relief':{'drop':60},'surface':{'width':6},'terrain':{'radius':45}}
        a=dependency_keys(i,cfg,{'z':700},'xy1');cfg['surface']['width']=7;b=dependency_keys(i,cfg,{'z':700},'xy1')
        for key in ('accepted_library','geodata','stage_scene','xy','vertical'):self.assertEqual(a[key],b[key])
        self.assertNotEqual(a['deck'],b['deck']);self.assertNotEqual(a['terrain'],b['terrain'])

    def test_actual_impossible_horizontal_radius_is_not_accepted(self):
        path=ROOT/'reports/p32_routes01/final02/real_routes.json'
        if not path.exists():self.skipTest('Actual route evidence absent')
        result=optimize(load(path)['routes'][0],[0,0],[[1,0],[.65,.76]],5000,3301,
                        minimum_radius=50000,max_iterations=5)
        self.assertFalse(result['report']['passed'])
        self.assertIn('horizontal_radius',result['report']['violations'])

    def test_source_only_lattice_retains_vertices_and_survives_float32(self):
        directory=Path(r'D:\NotSoJapanToge_Geodata\p33\engineering03')
        if not directory.exists():self.skipTest('Private refined geometry absent')
        for row in load(directory/'manifest.json')['candidates']:
            c=load(directory/row['id']/'candidate.json');f=c['frames']
            expected=set(f[0]['cross_section_fractions'])|set(f[-1]['cross_section_fractions'])
            self.assertNotIn(.5,expected)
            for frame in f:self.assertEqual(set(frame['cross_section_fractions']),expected)
            for key,index in [('start',0),('end',-1)]:
                edge=np.asarray(c['source_ports'][key]['edge_polyline_m']);sec=np.asarray(f[index]['cross_section'])
                self.assertLess(np.linalg.norm(edge[:,None]-sec[None,:],axis=2).min(axis=1).max(),1e-8)
            with np.load(directory/row['id']/'geometry.npz') as d:
                stress=float32_stress(d['vertices'],d['triangles'],f[0]['position'])
            self.assertEqual(stress['collapsed_triangles'],0)

    def test_conditional_precision_stress_rejects_collapsed_strip(self):
        v=np.array([[5000,0,0],[5000+1e-7,0,0],[5000,1,0]])
        self.assertFalse(float32_stress(v,[[0,1,2]],[0,0,0])['passed'])


if __name__=='__main__':unittest.main()
