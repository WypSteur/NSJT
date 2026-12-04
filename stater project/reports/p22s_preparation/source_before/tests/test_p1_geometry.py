"""Behavior checks for the read-only P1 geometry inspector, using small fixtures."""
from pathlib import Path
import io
import sys
import unittest
import zipfile
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from p1_geometry import parse_dae, scene_transform, apply_transform, load_scene_records


def fixture(primitive=None, transforms="", child="", indices="0 0 1 0 2 0"):
    if primitive is None:
        primitive = f'''<triangles count="1" material="road-slot">
          <input semantic="VERTEX" source="#v" offset="0"/>
          <input semantic="NORMAL" source="#norm" offset="1"/><p>{indices}</p></triangles>'''
    return f'''<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1">
      <asset><unit name="meter" meter="1"/><up_axis>Z_UP</up_axis></asset>
      <library_materials><material id="road-mat" name="Road"><instance_effect url="#effect"/></material></library_materials>
      <library_geometries><geometry id="g"><mesh>
        <source id="pos"><float_array id="p-array" count="13">99 0 0 0 88 1 0 0 88 0 1 0 88</float_array>
          <technique_common><accessor source="#p-array" offset="1" count="3" stride="4">
          <param name="X"/><param name="Y"/><param name="Z"/><param/></accessor></technique_common></source>
        <source id="norm"><float_array id="n-array" count="3">0 0 1</float_array>
          <technique_common><accessor source="#n-array" count="1" stride="3">
          <param name="X"/><param name="Y"/><param name="Z"/></accessor></technique_common></source>
        <vertices id="v"><input semantic="POSITION" source="#pos"/></vertices>{primitive}
      </mesh></geometry></library_geometries>
      <library_visual_scenes><visual_scene id="scene"><node id="parent">{transforms}
        <node id="child" name="road-node">{child}<instance_geometry url="#g"><bind_material><technique_common>
        <instance_material symbol="road-slot" target="#road-mat"/></technique_common></bind_material></instance_geometry></node>
      </node></visual_scene></library_visual_scenes><scene><instance_visual_scene url="#scene"/></scene>
    </COLLADA>'''.encode()


class GeometryTests(unittest.TestCase):
    def test_accessor_stride_offset_interleaved_indices_and_bindings(self):
        parsed = parse_dae(fixture())
        self.assertEqual(parsed["errors"], [])
        prim = parsed["geometries"]["g"]["primitives"][0]
        np.testing.assert_array_equal(prim["triangles"], [[[0,0,0],[1,0,0],[0,1,0]]])
        self.assertEqual(prim["index_stride"], 2)
        self.assertEqual(parsed["instances"][0]["material_bindings"], {"road-slot":"road-mat"})
        self.assertEqual(parsed["materials"]["road-mat"]["name"], "Road")

    def test_matrix_text_parent_hierarchy_and_transform_order(self):
        parsed = parse_dae(fixture(transforms='<matrix>1 0 0 10 0 1 0 20 0 0 1 30 0 0 0 1</matrix><rotate>0 0 1 90</rotate>',
            child='<translate>2 0 0</translate><scale>2 3 4</scale>'))
        matrix = parsed["instances"][0]["matrix"]
        np.testing.assert_allclose(apply_transform([[1,0,0]], matrix), [[10,24,30]], atol=1e-12)
        np.testing.assert_allclose(np.linalg.norm(matrix[:3,:3], axis=0), [2,3,4])

    def test_scene_rotation_scale_translation_and_transpose_alternative(self):
        obj = {"rotationMatrix":[0,-1,0,1,0,0,0,0,1],"position":[10,20,30],"scale":[2,3,4]}
        np.testing.assert_allclose(apply_transform([[1,0,0]], scene_transform(obj)), [[10,22,30]])
        np.testing.assert_allclose(apply_transform([[1,0,0]], scene_transform(obj,"column_major")), [[10,18,30]])
        with self.assertRaises(ValueError):
            scene_transform(obj,"guessed")

    def test_reflection_and_affine_roundtrip(self):
        parsed = parse_dae(fixture(child='<scale>-1 2 3</scale>'))
        matrix = parsed["instances"][0]["matrix"]
        self.assertLess(np.linalg.det(matrix[:3,:3]), 0)
        points = np.array([[1,2,3],[-5,1,2]])
        np.testing.assert_allclose(apply_transform(apply_transform(points,matrix),np.linalg.inv(matrix)),points)

    def test_invalid_position_and_other_attribute_reference_reported(self):
        for indices,semantic in [("0 0 1 0 9 0","POSITION"),("0 0 1 3 2 0","NORMAL")]:
            parsed = parse_dae(fixture(indices=indices))
            self.assertTrue(any(semantic in e["error"] for e in parsed["errors"]))

    def test_polylist_and_lines(self):
        prim = '''<polylist count="1"><input semantic="VERTEX" source="#v" offset="0"/><vcount>3</vcount><p>0 1 2</p></polylist>
          <lines count="1"><input semantic="VERTEX" source="#v" offset="0"/><p>0 1</p></lines>'''
        parsed = parse_dae(fixture(primitive=prim))
        self.assertEqual(parsed["errors"], [])
        first, second = parsed["geometries"]["g"]["primitives"]
        self.assertEqual(first["triangles"].shape,(1,3,3))
        self.assertEqual(second["lines"].shape,(1,2,3))
        self.assertEqual(second["triangles"].shape,(0,3,3))

    def test_warped_polygon_preserves_references_without_guessing_tessellation(self):
        # A small warped quad models the observed satview polylist ambiguity.
        quad = fixture(primitive='<polylist count="1"><input semantic="VERTEX" source="#v" offset="0"/><vcount>4</vcount><p>0 1 2 3</p></polylist>')
        quad = quad.replace(b'count="13">99 0 0 0 88 1 0 0 88 0 1 0 88',
                            b'count="17">99 0 0 0 88 1 0 0 88 1 1 1 88 0 1 0 88')
        quad = quad.replace(b'offset="1" count="3" stride="4"',b'offset="1" count="4" stride="4"')
        parsed = parse_dae(quad)
        self.assertEqual(parsed["errors"], [])
        self.assertEqual(parsed["unsupported"][0]["kind"], "ambiguous polygon tessellation")
        primitive = parsed["geometries"]["g"]["primitives"][0]
        self.assertEqual(primitive["polygon_indices"], [[0,1,2,3]])
        self.assertEqual(primitive["triangles"].shape, (0,3,3))
        np.testing.assert_array_equal(primitive["referenced_positions"].max(axis=0),[1,1,1])

    def test_unsupported_and_missing_geometry_do_not_silently_pass(self):
        parsed = parse_dae(fixture(primitive='<trifans count="1"/>').replace(b'url="#g"',b'url="#missing"'))
        self.assertIn("trifans", [u["kind"] for u in parsed["unsupported"]])
        self.assertTrue(any("Missing geometry" in e["error"] for e in parsed["errors"]))
        parsed = parse_dae(fixture(child='<skew>45 1 0 0 0 1 0</skew>'))
        self.assertTrue(parsed["errors"])
        self.assertEqual(parsed["instances"], [])

    def test_scene_jsonl_source_references_no_extraction(self):
        stream = io.BytesIO()
        with zipfile.ZipFile(stream,"w") as archive:
            archive.writestr("levels/map/main/items.level.json",'\ufeff{"class":"SimGroup","name":"g"}\n\n{"class":"TSStatic","shapeName":"/road.dae"}\n')
        with zipfile.ZipFile(stream) as archive:
            records = load_scene_records(archive)
        self.assertEqual([r["_line"] for r in records], [1,3])
        self.assertEqual(records[1]["shapeName"], "/road.dae")


if __name__ == "__main__":
    unittest.main()
