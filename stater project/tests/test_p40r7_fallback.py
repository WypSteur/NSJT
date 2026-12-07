import sys,unittest,json
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r7_fallback import finite_frontier_support,cut_frontier
from p40_context import DATA,sha
from nsjt_paths import retained_path

def rectangle(x0,x1,z=0.):
    q=np.array([[x0,-1,z],[x1,-1,z],[x1,1,z],[x0,1,z]],float)
    return q[[[0,1,2],[0,2,3]]]

class ConservativeIsolation(unittest.TestCase):
    def test_partial_fallback_cannot_fill_missing_middle_by_matching_endpoints(self):
        v=np.array([[0,0,0],[1,0,0]],float)
        r=finite_frontier_support(v,[[0,1]],[('old',np.r_[rectangle(-1,.2),rectangle(.8,2)])])[0]
        self.assertFalse(r['supported']);self.assertEqual(len(r['coverage']),2)
    def test_same_xy_different_sheet_does_not_close_physical_seam(self):
        v=np.array([[0,0,0],[1,0,0]],float)
        r=finite_frontier_support(v,[[0,1]],[('flat_lower',rectangle(-1,2,z=-10))])[0]
        self.assertFalse(r['supported']);self.assertEqual(r['coverage'],[])
    def test_union_of_real_finite_soil_layers_closes_complete_edge(self):
        v=np.array([[0,0,0],[1,0,0]],float)
        r=finite_frontier_support(v,[[0,1]],[('first',rectangle(-1,.5)),('second',rectangle(.5,2))])[0]
        self.assertTrue(r['supported']);self.assertEqual(r['coverage'],[[0.,1.]])
        self.assertEqual({x['layer']for x in r['support']},{'first','second'})
    def test_cut_frontier_is_shared_selected_retained_edge_not_arbitrary_bbox(self):
        t=np.array([[0,1,2],[1,3,2]])
        np.testing.assert_array_equal(cut_frontier(t,[True,False]),[[1,2]])
        self.assertEqual(len(cut_frontier(t,[True,True])),0)
        with self.assertRaises(ValueError):cut_frontier(t,[True])
    def test_invalid_or_collapsed_frontier_never_passes(self):
        for v in(np.zeros((2,3)),np.full((2,3),np.nan)):
            with self.assertRaises(ValueError):finite_frontier_support(v,[[0,1]],[('old',rectangle(-1,2))])
    def test_actual_proposed_fallback_is_not_promoted_by_historical_playability(self):
        p=DATA/'p40r7/fallback01/report.json'
        if not p.exists():self.skipTest('Private actual fallback evidence required')
        r=json.loads(p.read_text());self.assertFalse(r['qualified']);self.assertFalse(r['native_ready'])
        self.assertGreater(r['unsupported_isolation_length_m'],9000.)
        self.assertFalse(r['fallback_root_contour_closed']);self.assertFalse(r['source_or_frozen_geometry_changed'])
        snapshot=p.parent/'execution_code/p40r7_fallback.py'
        self.assertEqual(sha(snapshot),next(v for k,v in r['inputs'].items()if k.endswith('p40r7_fallback.py')))
    def test_authored_scope_fallback_is_bound_to_actual_complete_nomination(self):
        p=DATA/'p40r7/fallback_scoped01/report.json'
        if not p.exists():self.skipTest('Private authored-scope fallback evidence required')
        r=json.loads(p.read_text());self.assertFalse(r['qualified'])
        nomination=DATA/'p40r7/domains03/authored_omitted_nomination.geojson'
        matching=[pin for path,pin in r['inputs'].items() if retained_path(path)==nomination]
        self.assertEqual(matching,[sha(nomination)])
        self.assertEqual(r['isolation_boundary_edges'],r['unsupported_isolation_edges'])
        self.assertGreater(r['unsupported_isolation_length_m'],5600.)
        self.assertFalse(r['fallback_root_contour_closed'])
        self.assertFalse(r['native_ready']);self.assertFalse(r['complete_zip_created'])
        snapshot=DATA/'p40r7/execution_fallback_scoped01/p40r7_fallback.py'
        self.assertEqual(sha(snapshot),next(v for k,v in r['inputs'].items()if k.endswith('p40r7_fallback.py')))

if __name__=='__main__':unittest.main()
