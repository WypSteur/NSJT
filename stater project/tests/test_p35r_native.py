"""Discriminating native scene contract /2 tests, synthetic and actual-source."""
import copy
import json
import math
from pathlib import Path
import sys
import unittest
import zipfile
import numpy as np
from shapely.geometry import Point, Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
import p35r_native as n
import p35r_verify as independent
import p35r_compile as compiler
import p35_world as frozen


def placement(yaw=90):
    return {'schema':'nsjt-geographic-stage-placement/2','yaw_degrees':yaw,
            'translation_xyz_m':[10,20,30],'source_anchor_xy_m':[2,3],'scale':1}


class NativeMath(unittest.TestCase):
    def test_positive_and_negative_yaw_and_nonzero_anchor(self):
        np.testing.assert_allclose(n.transform_position([3,3,4],placement(90)), [10,21,34])
        np.testing.assert_allclose(n.transform_position([3,3,4],placement(-90)), [10,19,34])
        np.testing.assert_allclose(n.transform_direction([1,2,3],placement(90)), [-2,1,3])
        np.testing.assert_allclose(n.transform_normal([0,2,0],placement(-90)), [2,0,0],atol=1e-15)

    def test_combined_pitch_roll_nonuniform_scale_actual_geometry(self):
        # Rounded source basis includes authored pitch/roll, not re-orthogonalized.
        source = [-.660040796,.730460048,-.175425887,-.741027772,-.671430528,-.00766493473,
                  -.123385236,.12493629,.984462798]
        v = np.array([[1,2,3],[-5,4,-2],[.2,-.7,11]])
        for yaw in (-91,37,0):
            p = placement(yaw); scale = [2,.4,3]; origin = [21,-12,17]
            expected = independent.geometry(v,source,origin,scale,p)
            actual = n.apply_tsstatic_local_geometry(v,source,origin,scale,p)
            np.testing.assert_allclose(actual,expected,atol=2e-14,rtol=0)
            encoded = n.compose_scene_orientation(source,p)
            # Native decoding applied directly to emitted chunk vectors.
            scene = (v*np.array(scale)) @ np.array(encoded).reshape(3,3) + n.transform_position(origin,p)
            np.testing.assert_allclose(scene,expected,atol=2e-14,rtol=0)
            self.assertFalse(np.allclose(np.array(encoded).reshape(3,3),
                                         (n.yaw_basis(p)@np.array(source).reshape(3,3)).T,atol=1e-4))

    def test_normal_uses_inverse_transpose_object_scale_before_rigid_yaw(self):
        source = [1,0,0,0,.8,.6,0,-.6,.8]
        v = [[0,0,0],[1,1,0],[0,1,1]]; normal = np.cross(np.subtract(v[1],v[0]),np.subtract(v[2],v[0]))
        vertices = n.apply_tsstatic_local_geometry(v,source,[0,0,0],[2,3,4],placement(-32))
        actual = n.transform_local_normal(normal,source,[2,3,4],placement(-32))
        self.assertAlmostEqual(float(np.dot(actual,vertices[1]-vertices[0])),0,places=13)
        self.assertAlmostEqual(float(np.dot(actual,vertices[2]-vertices[0])),0,places=13)
        with self.assertRaises(ValueError): n.transform_local_normal(normal,source,[1,0,1],placement())

    def test_quaternion_xyzw_composition_keeps_authored_magnitude(self):
        source = [.1,.2,.3,.9]
        out = n.transform_source_quaternion_xyzw(source,placement(90))
        h = math.sqrt(.5)
        np.testing.assert_allclose(out,[-.1*h,.3*h,1.2*h,.6*h],atol=1e-15)
        self.assertAlmostEqual(sum(x*x for x in source),sum(x*x for x in out),places=15)
        self.assertEqual(n.transform_source_quaternion_xyzw(source,placement(0)),source)

    def test_typed_spline_semantics_and_no_double_transform(self):
        decal = [3,3,4,7]
        np.testing.assert_allclose(n.transform_world_spline_node(decal,placement(),dialect='DecalRoad/4'),[10,21,34,7])
        mesh = [3,3,4,7,.2,1,0,0]
        np.testing.assert_allclose(n.transform_world_spline_node(mesh,placement(),dialect='MeshRoad/8'),[10,21,34,7,.2,0,1,0],atol=1e-15)
        with self.assertRaises(ValueError): n.transform_world_spline_node(mesh,placement(),dialect='DecalRoad/4')
        with self.assertRaises(ValueError): n.transform_world_spline_node(decal,placement(),dialect='Forest')
        one = n.transform_position([3,3,4],placement())
        self.assertGreater(np.linalg.norm(np.array(n.transform_position(one,placement()))-one),1)

    def test_zero_yaw_and_source_omissions_do_not_introduce_defaults(self):
        m=[.999999881,0,0,0,.999999821,0,0,0,.999999881]
        self.assertEqual(n.compose_scene_orientation(m,placement(0)),m)
        source={'class':'PointLight','position':[1,2,3]}
        out,used=n.spatial_record(dict(source,name='x'),source,placement(),{})
        self.assertNotIn('rotationMatrix',out);self.assertEqual(used,[])
        with self.assertRaises(ValueError): n.spatial_record({'class':'TSStatic'},{'class':'TSStatic'},placement(),{})
        with self.assertRaises(ValueError): n.spatial_record({'class':'Forest'},{'class':'Forest'},placement(),{})
        with self.assertRaises(ValueError): n.transform_position([1,2,3],dict(placement(),scale=2))


class ActualRecovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.prepared = compiler.prepare()

    def test_scene_and_planar_rebuild_is_deterministic_without_copying_assets(self):
        files,report,*_ = self.prepared
        self.assertEqual(self.prepared,compiler.prepare())
        self.assertEqual(report['source_records'],2448)
        self.assertEqual(report['class_counts']['TSStatic'],2354)
        self.assertEqual(report['class_counts']['SiteParking'],97)
        self.assertEqual(report['forest_placements_retained'],69337)
        self.assertFalse(report['runtime_ready']);self.assertFalse(report['full_integrated_package_built'])
        self.assertTrue(all(n.endswith(('items.level.json','city.sites.json')) for n in files))

    def test_actual_old_output_is_rejected_by_independent_source_contract(self):
        _,_,transforms,_,_,expected,_=self.prepared
        byname={r['id']:r for r in expected};checked=0
        for r in transforms:
            if r['class']!='TSStatic':continue
            exp=byname[r['name']]['expected_native_columns']
            previous=np.array(r['failed_transform']['rotationMatrix']).reshape(3,3)
            corrected=np.array(r['corrected_transform']['rotationMatrix']).reshape(3,3)
            np.testing.assert_allclose(corrected,exp,atol=1e-14,rtol=0)
            if np.max(np.abs(previous-exp))>2e-5:checked+=1
        self.assertEqual(checked,2350)

    def test_mutated_old_order_and_double_yaw_fail_verifier_on_real_source(self):
        with zipfile.ZipFile(frozen.SOURCE/'gameproject_akina_day_dry.zip') as z:
            source=next(r for r in frozen.load_scene_records(z) if r['class']=='TSStatic' and 'rotationMatrix' in r
                        and np.max(np.abs(np.array(r['rotationMatrix']).reshape(3,3)-np.array(r['rotationMatrix']).reshape(3,3).T))>.1
                        and 'position' in r)
        canonical=copy.deepcopy(source);canonical['name']='mutation-case'
        p=frozen.load(frozen.CANDIDATE/'placements.json')['akina']
        row,_=n.spatial_record(canonical,source,p,{})
        independent.verify_scene_record(row,source,canonical,p,{})
        for matrix in ((n.yaw_basis(p)@np.array(source['rotationMatrix']).reshape(3,3)).ravel().tolist(),
                       n.compose_scene_orientation(row['rotationMatrix'],p)):
            bad=copy.deepcopy(row);bad['rotationMatrix']=matrix
            with self.assertRaisesRegex(ValueError,'Native basis violates'):
                independent.verify_scene_record(bad,source,canonical,p,{})

    def test_planar_corners_normals_and_controls_are_discriminating(self):
        _,_,_,_,planes,_,probes=self.prepared
        for stage,r in planes.items():
            self.assertLess(r['max_corrected_corner_error_m'],1e-9)
            self.assertGreater(r['max_failed_corner_displacement_m'],30 if stage=='akina' else 100)
            self.assertEqual(r['normal_world'],[0,0,1]);self.assertTrue(r['open_surface'])
            self.assertEqual(r['nominal_span_m'],3584)
            polygon=Polygon(np.array(r['corners_world_m'])[:,:2])
            for probe in (p for p in probes if p['id'].startswith(stage+'_')):
                self.assertEqual(polygon.covers(Point(probe['start_m'][:2])),probe['expected_hit'])
        self.assertEqual(len(probes),12)
        self.assertTrue(probes[-2]['expected_hit']);self.assertFalse(probes[-1]['expected_hit'])

    def test_all_original_dispositions_kept_and_native_contract_not_from_output(self):
        _,report,_,ledger,_,expected,_=self.prepared
        old=frozen.load(compiler.FAILED/'source_disposition.json')
        self.assertEqual([(r['source'],r['stage'],r['disposition'],r['generated_name']) for r in ledger],
                         [(r['source'],r['stage'],r['disposition'],r['generated_name']) for r in old])
        for before,after in zip(old,ledger):
            if before.get('effective_position') is not None:
                self.assertEqual(after['failed_release_effective_rotation'],before.get('effective_rotation'))
                self.assertEqual(after['transform_contract'],n.SCHEMA)
        self.assertEqual(len(expected),2395)
        self.assertEqual(report['forest_files_modified'],0)
        self.assertFalse(report['canonical_registry_changed'])
        verifier=Path(independent.__file__).read_text()
        self.assertNotIn('import p35r_native',verifier)
        self.assertNotIn('from p35r_native',verifier)


if __name__=='__main__':unittest.main()
