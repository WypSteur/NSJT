from pathlib import Path
import sys,unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r_environment import top_samples

class ActualTopGeometryPolicy(unittest.TestCase):
    def test_node_transform_precedes_highest_geometry_selection(self):
        matrix=np.eye(4);matrix[2,3]=10
        parsed={'instances':[{'geometry_id':'g','matrix':matrix.tolist()}],
            'geometries':{'g':{'primitives':[{'triangles':[[[0,0,0],[1,0,1],[0,1,1]]]}]}}}
        points=top_samples(parsed)
        self.assertTrue(np.all(points[:,2]==11));self.assertTrue(any(np.array_equal(p,[.5,.5,11])for p in points))
    def test_unsupported_empty_shape_cannot_receive_suitability_pass(self):
        with self.assertRaises(ValueError):top_samples({'instances':[],'geometries':{}})

if __name__=='__main__':unittest.main()
