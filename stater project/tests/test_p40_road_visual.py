"""Actual generated visual geometry and immutable physical baseline regressions."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p40_road_visual as rv


def frames():
    return [{'position':[i,0,10],'normal':[0,0,1],'tangent':[1,0,0],'width':8,
             'distance_m':i,'cross_section':[[i,4,10],[i,0,10.03],[i,-4,10]],
             'cross_section_fractions':[0,.5,1]} for i in range(201)]


class RoadVisualTests(unittest.TestCase):
    def test_input_frames_not_modified_and_no_physical_surface(self):
        source=frames();before=copy.deepcopy(source);meshes,c=rv.visual_geometry(source)
        self.assertEqual(source,before)
        top=next(m for m in meshes if m['role']=='asphalt')
        first=top['vertices'][:3]
        np.testing.assert_allclose(first,np.array(source[5]['cross_section'])+[0,0,.006],atol=1e-13)
        self.assertGreaterEqual(top['station_range_m'][0],5)
        self.assertLessEqual(top['station_range_m'][1],195)

    def test_metric_uvs_and_upward_serialized_triangles(self):
        meshes,_=rv.visual_geometry(frames())
        for m in meshes:
            v,t=m['vertices'],m['triangles']
            face=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])
            self.assertTrue(np.all(face[:,2]>0))
            b=rv.textured_dae(v-v[0],t,m['uv'],m['material'],'test')
            root=ET.fromstring(b)
            array=root.find(".//{%s}float_array[@id='test-uv-array']"%rv.NS)
            np.testing.assert_array_equal(np.fromstring(array.text,sep=' ').reshape(-1,2),m['uv'])
        asphalt=next(m for m in meshes if m['role']=='asphalt')
        self.assertAlmostEqual(asphalt['uv'][3,1]-asphalt['uv'][0,1],.25)

    def test_exact_shared_chunk_boundary(self):
        meshes,_=rv.visual_geometry(frames(),{'chunk_length_m':40})
        asphalt=[m for m in meshes if m['role']=='asphalt']
        for a,b in zip(asphalt,asphalt[1:]):
            np.testing.assert_array_equal(a['vertices'][-3:],b['vertices'][:3])
            np.testing.assert_array_equal(a['uv'][-3:],b['uv'][:3])

    def test_paint_width_and_context(self):
        meshes,c=rv.visual_geometry(frames())
        for m in meshes:
            if m['role']=='center_paint':
                self.assertGreaterEqual(m['station_range_m'][0],60)
                self.assertLessEqual(m['station_range_m'][1],130)
                self.assertAlmostEqual(m['station_range_m'][1]-m['station_range_m'][0],5)
            if m['role'].endswith('paint'):
                # Actual crowned surface widths differ slightly from horizontal width.
                widths=np.linalg.norm(m['vertices'][::2]-m['vertices'][1::2],axis=1)
                np.testing.assert_allclose(widths,.15,rtol=1e-4)

    def test_reject_invalid_or_ambiguous_inputs(self):
        for patch in [{'asphalt_offset_m':.02},{'paint_offset_m':.001},
                      {'asphalt_tile_m':[0,4]},{'center_context_fraction':[.8,.2]}]:
            with self.assertRaises(ValueError):rv.visual_geometry(frames(),patch)
        bad=frames();bad[5]['distance_m']=bad[4]['distance_m']
        with self.assertRaises(ValueError):rv.visual_geometry(bad)
        with self.assertRaises(ValueError):rv.textured_dae([[0,0,0],[1,0,0],[0,1,0]],[[0,1,2]],[[0,0]],'x','x')

    def test_actual_frozen_candidate_build_repeat_closure_and_no_asset_copy(self):
        self.assertTrue(rv.BASELINE.exists(),'Actual accepted baseline required, not a synthetic substitute')
        digest=rv.sha(rv.BASELINE)
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/'a',Path(d)/'b'
            ma,mb=rv.build(a),rv.build(b)
            self.assertEqual(ma,mb)
            self.assertTrue(rv.verify(a)['passed'])
            for member in ma['files']:
                self.assertEqual((a/member).read_bytes(),(b/member).read_bytes())
            self.assertEqual(rv.sha(rv.BASELINE),digest)
            self.assertEqual(ma['new_texture_payload_bytes'],0)
            self.assertFalse(ma['physical_road_changed'])
            self.assertTrue(all(r['collisionType']=='None' for r in json.loads((a/'scene_patch.json').read_text())))
            self.assertEqual(len(ma['texture_dependencies']),3)
            with self.assertRaises(ValueError):rv.build(a)
            altered=json.loads(rv.CANDIDATE.read_text());altered['frames'][20]['cross_section'][2][2]+=.1
            fake_candidate=Path(d)/'changed_candidate.json';fake_candidate.write_text(json.dumps(altered))
            with self.assertRaisesRegex(ValueError,'physical deck'):
                rv.build(Path(d)/'bad_surface',candidate=fake_candidate)
            self.assertFalse((Path(d)/'bad_surface').exists())
            (a/'scene_patch.json').write_text('[]')
            with self.assertRaises(ValueError):rv.verify(a)


if __name__=='__main__':unittest.main()
