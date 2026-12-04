import copy,json,sys,unittest,zipfile
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p32_placement as place
import p32_stage as old
import p32_gameplay_relief as relief
from p1_geometry import load_scene_records,scene_transform,apply_transform


class RigidXYZ(unittest.TestCase):
    def setUp(self):
        self.p=place.from_v1({'scale':1,'yaw_degrees':37,'translation_xy_m':[42,-80],'source_anchor_xy_m':[10,20]},450.)

    def test_translation_preserves_relative_heights_lengths_and_grade(self):
        points=np.random.default_rng(32).normal(size=(80,3))*100
        before=points.copy();q=np.array([place.point(x.tolist(),self.p) for x in points])
        np.testing.assert_array_equal(points,before)
        np.testing.assert_allclose(q[:,2]-points[:,2],450,atol=1e-12)
        d=np.diff(points,axis=0);e=np.diff(q,axis=0)
        np.testing.assert_allclose(np.linalg.norm(d,axis=1),np.linalg.norm(e,axis=1),atol=1e-10)
        np.testing.assert_allclose(d[:,2]/np.linalg.norm(d[:,:2],axis=1),e[:,2]/np.linalg.norm(e[:,:2],axis=1),atol=1e-10)
        n=[.1,.2,.97];self.assertEqual(place.direction(n,self.p),place.direction(n,{**self.p,'translation_xyz_m':[0,0,-700]}))

    def test_strict_versions_and_deformation_rejection(self):
        for patch in ({'scale':.99},{'pitch_degrees':1},{'roll':0},{'translation_xyz_m':[0,0,float('inf')]},{'translation_xyz_m':[0,0,True]}):
            with self.subTest(patch=patch),self.assertRaises(ValueError):place.validate({**self.p,**patch})
        with self.assertRaises(ValueError):old.validate_placement(self.p)
        self.assertEqual(old.point([0,0,123],{'scale':1,'yaw_degrees':0,'translation_xy_m':[0,0]})[2],123)

    def test_scene_forest_AI_and_native_terrain_gate(self):
        f={'pos':[1,2,3],'rotationMatrix':np.eye(3).ravel().tolist(),'type':'tree','scale':1.2,'ctxid':12}
        out=place.transform_forest(f,self.p);self.assertEqual(out['pos'][2],453);self.assertEqual(f['pos'][2],3)
        for k in ('ctxid','type','scale'):self.assertEqual(out[k],f[k])
        row={'class':'DecalRoad','position':[0,0,10],'nodes':[[1,2,5,6],[2,4,9,8]]}
        out,status=place.transform_record(row,self.p)
        self.assertEqual(out['position'][2],460);self.assertEqual([n[2:] for n in out['nodes']],[[455,6],[459,8]])
        terrain={'class':'TerrainBlock','position':[0,0,-155],'terrainFile':'source.ter'}
        self.assertEqual(place.transform_record(terrain,self.p)[1]['status'],'Blocked')
        out,_=place.transform_record(terrain,{**self.p,'yaw_degrees':0})
        self.assertEqual(out['position'][2],295);self.assertEqual(out['terrainFile'],'source.ter')

    def test_actual_source_mesh_instance_relative_geometry(self):
        archive=Path(r'D:\Initial D The Arcade Map Ports\gameproject_akagi.zip')
        if not archive.exists():self.skipTest('Private source absent')
        with zipfile.ZipFile(archive) as z:rows=load_scene_records(z)
        selected=[r for r in rows if r['class']=='TSStatic' and 'position'in r and 'rotationMatrix'in r][:30]
        self.assertEqual(len(selected),30)
        vertices=np.array([[0,0,0],[3,-4,5],[20,12,-8]],float)
        for r in selected:
            out,_=place.transform_record(r,self.p)
            src=apply_transform(vertices,scene_transform(r));dst=apply_transform(vertices,scene_transform(out))
            np.testing.assert_allclose(dst,np.array([place.point(v.tolist(),self.p) for v in src]),atol=1e-9)
            np.testing.assert_allclose(np.diff(src[:,2]),np.diff(dst[:,2]),atol=1e-10)
            self.assertEqual(out.get('collisionType'),r.get('collisionType'))
            self.assertEqual(out.get('scale'),r.get('scale'))


class GameplayRelief(unittest.TestCase):
    def setUp(self):self.c=relief.load(relief.ROOT/'configs/p32_gameplay_relief.json')

    def test_grades_use_driving_distance_and_arrival_direction(self):
        p=relief.profile(7500,668,100,140,.4,-.000526704,.03811881)
        self.assertAlmostEqual(float(p['curve'](7500,1)),.03811881)
        self.assertAlmostEqual(float(p['curve'](0,1)),-.000526704)
        shorter=relief.profile(3750,668,100,140,.4,-.000526704,.03811881)
        self.assertGreater(np.max(np.abs(shorter['grade'])),np.max(np.abs(p['grade'])))
        self.assertTrue(relief.vertical_screen(p,self.c,.4)['passed'])
        self.assertEqual(relief.vertical_screen(p,self.c,.4),relief.vertical_screen(p,self.c,.4))

    def test_excessive_relief_and_unbounded_search_rejected(self):
        p=relief.profile(1000,668,700,1000,.4,0,.038)
        self.assertFalse(relief.vertical_screen(p,self.c,.4)['passed'])
        bad=copy.deepcopy(self.c);bad['stage_translation_z_bounds_m']=[-float('inf'),float('inf')]
        with self.assertRaises(ValueError):relief.validate_config(bad)
        bad=copy.deepcopy(self.c);bad['start_stage_translation_z_m']=3000
        with self.assertRaises(ValueError):relief.validate_config(bad)

    def test_analytic_extrema_cannot_be_hidden_between_dense_samples(self):
        p=relief.profile(5000,668,220,220,.3,-.000526704,.03811881)
        coarse_s=np.r_[np.arange(0,5000,2),5000]
        coarse_g=np.abs(p['curve'](coarse_s,1));coarse_ctx=relief.context_at(coarse_s/5000,.3)
        actual=relief.vertical_screen(p,self.c,.3)
        found=False
        for name,detail in actual['contexts'].items():
            previous=float(coarse_g[coarse_ctx==name].max());precise=detail['max_abs_grade']
            if precise-previous>1e-8:
                c=copy.deepcopy(self.c)
                for limits in c['contexts'].values():limits['max_abs_grade']=100;limits['min_vertical_radius_m']=.001
                c['contexts'][name]['max_abs_grade']=(precise+previous)/2
                self.assertIn('context_vertical_'+name,relief.vertical_screen(p,c,.3)['violations'])
                found=True;break
        self.assertTrue(found,'Actual profile must exercise the finite-sampling regression')

    def test_actual_reassessment_retains_horizontal_failures(self):
        path=Path(r'D:\NotSoJapanToge_Geodata\p32\gameplay03\search.json')
        if not path.exists():self.skipTest('Actual generated reassessment absent')
        r=relief.load(path);self.assertEqual(r['counts']['evaluated'],108)
        self.assertGreater(r['counts']['vertical_profiles_passed'],0)
        self.assertEqual(r['counts']['complete_geometries_passed'],0)
        self.assertEqual(r['previous_altitude_only_rejections'],0)
        for c in r['candidates']:
            self.assertIn('horizontal_alignment',c['violations']);self.assertFalse(c['runtime_ready'])
            self.assertLess(max(map(abs,c['endpoint_grade_residuals'])),1e-10)
            self.assertLess(c['endpoint_planar_position_residual_m'],1e-8)
            for p in c['stage_placements'].values():place.validate(p)

    def test_context_boundary_checks_right_hand_curvature_without_u_rounding(self):
        p=relief.profile(5000,668,60,220,.4218362282878411,-.000526704,.03811881)
        k=p['knots'][2];a,b,c,d=p['curve'].c[:,2]
        right_curvature=abs(2*b)/(1+c*c)**1.5
        result=relief.vertical_screen(p,self.c,.4218362282878411)
        self.assertGreaterEqual(result['contexts']['hilly_approach']['max_vertical_curvature_per_m'],right_curvature)
        config=copy.deepcopy(self.c)
        for limits in config['contexts'].values():limits['max_abs_grade']=100;limits['min_vertical_radius_m']=.001
        config['contexts']['hilly_approach']['min_vertical_radius_m']=1/(right_curvature-1e-9)
        self.assertIn('context_vertical_hilly_approach',relief.vertical_screen(p,config,.4218362282878411)['violations'])


if __name__=='__main__':unittest.main()
