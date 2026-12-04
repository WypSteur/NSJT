import struct
from pathlib import Path
import sys
import unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p1_context import forest_transform, terrain_payload_summary
from p1_geometry import apply_transform


class ContextTests(unittest.TestCase):
    def test_forest_scalar_scale_yaw_and_position(self):
        m=forest_transform({'pos':[10,20,30],'rotationMatrix':[0,-1,0,1,0,0,0,0,1],'scale':2})
        np.testing.assert_allclose(apply_transform([[1,0,0]],m),[[10,22,30]])

    def test_documented_terrain_arrays_and_truncation(self):
        raw=struct.pack('<BI4H4BI',9,2,100,200,300,400,0,0,255,0,1)
        r=terrain_payload_summary(raw)
        self.assertEqual(r['stored_height_u16_max'],400)
        self.assertEqual(r['layer_histogram'],{'0':3,'255':1})
        with self.assertRaises(ValueError):terrain_payload_summary(raw[:10])
        with self.assertRaises(ValueError):terrain_payload_summary(bytes([8])+raw[1:])


if __name__=='__main__':unittest.main()
