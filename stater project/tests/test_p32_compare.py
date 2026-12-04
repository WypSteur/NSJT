from pathlib import Path
import copy,json,sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p32_compare import compare


class ActualComparison(unittest.TestCase):
    def test_actual_rejections_override_soft_preference(self):
        p=Path(__file__).resolve().parents[1]/'reports/p32_routes01/final02/real_routes.json'
        if not p.exists():self.skipTest('Private bounded route bundle absent')
        bundle=json.loads(p.read_text(encoding='utf-8'))
        result=compare(bundle)
        self.assertIsNone(result['selected_engineered_full_route'])
        self.assertTrue(all(not r['engineered_route_selectable'] for r in result['routes']))
        self.assertTrue(all(r['resampling_chord_loss_m']>0 for r in result['routes']))
        # Altering preference inputs must not bypass hard geometry failures.
        changed=copy.deepcopy(bundle)
        for r in changed['routes']:r['rural_zoning_fraction']=1
        self.assertIsNone(compare(changed)['selected_engineered_full_route'])
        self.assertEqual(compare(bundle),result)


if __name__=='__main__':unittest.main()
