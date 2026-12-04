"""Finite ownership and actual sample1822 candidate regressions."""
import sys,unittest,json
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40_context import DATA
from p40r6_interfaces import finite_segment_coverage,BASELINE

class FiniteBoundaryOwnership(unittest.TestCase):
    def test_partial_collinear_support_does_not_extrapolate(self):
        segment=np.array([[0.,0.,0.],[2.,0.,0.]])
        support=np.array([[[0.,0.,0.],[1.,0.,0.]]])
        self.assertEqual(finite_segment_coverage(segment,support),[[0.,.5]])
    def test_union_requires_every_nonzero_boundary_interval(self):
        segment=np.array([[0.,0.],[2.,0.]])
        support=np.array([[[0.,0.],[.9,0.]],[[1.1,0.],[2.,0.]]])
        self.assertEqual(finite_segment_coverage(segment,support),[[0.,.45],[.55,1.]])
    def test_vertical_support_uses_actual_xyz(self):
        support=np.array([[[0.,0.,0.],[0.,0.,2.]]])
        self.assertEqual(finite_segment_coverage(np.array([[0.,0.,.5],[0.,0.,1.5]]),support),[[0.,1.]])
        self.assertEqual(finite_segment_coverage(np.array([[0.,0.,2.5],[0.,0.,3.5]]),support),[])
    def test_nonfinite_or_collapsed_boundary_never_qualifies(self):
        with self.assertRaises(ValueError):finite_segment_coverage(np.full((2,3),np.nan),np.zeros((1,2,3)))
        self.assertEqual(finite_segment_coverage(np.zeros((2,3)),np.zeros((1,2,3))),[])

class ActualSample1822(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path=DATA/'p40r6/interfaces12/geometry.npz';cls.audit=DATA/'p40r6/interfaces_audit01/report.json'
        if not cls.path.exists()or not cls.audit.exists():raise unittest.SkipTest('Private actual geometry/evidence required')
        cls.data=dict(np.load(cls.path));cls.prior=dict(np.load(BASELINE));cls.report=json.loads(cls.audit.read_text())
    def test_generated_reconstruction_is_real_nondegenerate_geometry(self):
        a=self.data;ids=np.flatnonzero(a['input_triangle']<0);q=a['vertices'][a['triangles'][ids]]
        self.assertEqual(len(ids),1332);self.assertTrue(np.isfinite(q).all())
        self.assertTrue(np.all(np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)>1e-12))
        self.assertTrue(np.all(a['collision_enabled'][ids]))
        self.assertTrue(np.array_equal(a['vertices'][:len(self.prior['vertices'])],self.prior['vertices']))
    def test_actual_boundaries_prevent_false_candidate_acceptance(self):
        r=self.report
        self.assertFalse(r['qualified']);self.assertFalse(r['required_changed_boundary_closed']);self.assertFalse(r['native_ready'])
        self.assertEqual(r['boundary_dispositions']['Introduced unsupported boundary; closure required'],12)
        self.assertEqual(r['boundary_dispositions']['Reheighted inherited exterior; closure required'],153)
        self.assertEqual(r['critical_contacts'],22)
        self.assertTrue(all(p['collision_enabled']and not p['render_enabled']for p in r['source_policies'].values()))

if __name__=='__main__':unittest.main()
