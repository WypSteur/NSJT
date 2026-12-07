"""Physical constraints and landscape fitting are different acceptance contracts."""
import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40_interfaces import CommonBoundaryGraph
from p40r_terrain import construct_from_boundaries

def fixed_square():
    graph=CommonBoundaryGraph('a'*64)
    for key,p in zip('abcd',[[0,0,0],[1,0,0],[1,1,0],[0,1,0]]):graph.add_vertex(key,p,protected=True)
    graph.add_interface('edge',list('abcda'),branches=['soil'])
    graph.add_domain('soil','soil',[[('edge',True)]],maximum_grade=1.)
    return graph

class HybridObjectives(unittest.TestCase):
    def test_old_design_error_does_not_override_real_fixed_flat_support(self):
        target=lambda branch,world:np.full(len(world),10.)
        geometry,report=construct_from_boundaries(fixed_square(),target,config={'soft_fit_is_acceptance':False})
        self.assertTrue(report['construction_qualified'])
        self.assertEqual(len(geometry['triangles']),2)
        self.assertEqual(report['fit_history'][0]['maximum_centroid_design_error_m'],10.)
        np.testing.assert_array_equal(geometry['vertices'][:,2],0.)
        self.assertFalse(report['native_ready'])
        self.assertIn('meaningful visual coverage',report['remaining_gates'])

    def test_hard_cap_cannot_be_waived_by_soft_mode(self):
        geometry,report=construct_from_boundaries(fixed_square(),lambda b,p:np.zeros(len(p)),
            config={'soft_fit_is_acceptance':False},bounds=lambda b,p:(np.ones(len(p)),np.full(len(p),2.)))
        self.assertIsNone(geometry);self.assertFalse(report['construction_qualified'])

    def test_legacy_strict_fit_remains_explicit_and_unqualified_when_exhausted(self):
        _,report=construct_from_boundaries(fixed_square(),lambda b,p:np.full(len(p),10.),
            config={'maximum_refinement_passes':0})
        self.assertFalse(report['construction_qualified'])

if __name__=='__main__':unittest.main()
