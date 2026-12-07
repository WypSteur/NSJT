"""Finite historical design data are a guide, never new connectivity/support."""
import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40_fixture_inputs import FiniteDesignReference

class FiniteDesignTests(unittest.TestCase):
    def test_hole_is_not_interpolated_across_point_cloud_hull(self):
        v=np.array([[0,0,2],[1,0,3],[0,1,2],[3,0,8],[4,0,9],[3,1,8]],float)
        target=FiniteDesignReference(v,[[0,1,2],[3,4,5]],'soil')
        np.testing.assert_allclose(target('soil',[[.2,.2,0],[3.2,.2,0]]),[2.2,8.2])
        with self.assertRaisesRegex(ValueError,'No bounded finite'):target('soil',[[2,.2,0]])
        with self.assertRaisesRegex(ValueError,'another design branch'):target('other',[[.2,.2,0]])

    def test_ambiguous_sheet_is_not_highest_or_first(self):
        v=np.array([[0,0,0],[1,0,0],[0,1,0],[0,0,5],[1,0,5],[0,1,5]],float)
        target=FiniteDesignReference(v,[[0,1,2],[3,4,5]],'soil')
        with self.assertRaisesRegex(ValueError,'ambiguous'):target('soil',[[.2,.2,0]])

    def test_orientation_does_not_invent_collision_and_extension_is_bounded(self):
        v=np.array([[0,0,1],[1,0,2],[0,1,1]],float)
        target=FiniteDesignReference(v,[[0,2,1]],'design')
        np.testing.assert_allclose(target('design',[[.2,.2,0],[-1e-8,.2,0]]),[1.2,1])
        with self.assertRaises(ValueError):target('design',[[-1e-4,.2,0]])

if __name__=='__main__':unittest.main()
