from pathlib import Path
import sys,tempfile,unittest,hashlib,json,zipfile
from collections import Counter
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p32_corridor as c
from p22_registry import CanonicalRegistry


class CorridorTests(unittest.TestCase):
    def setUp(self):
        self.points=np.array([[x,0,x*.02] for x in range(0,401,20)],float)
        self.dem=lambda p:np.asarray(p)[:,0]*.02
    def artifact(self,**kw):
        return c.prototype(self.points,self.dem,provenance={'source':'test only'},frame_id='synthetic-test',**kw)
    def test_closed_road_and_no_hidden_support_terrain(self):
        a=self.artifact();g=a['geometry'];edges=Counter()
        for face in g['road_triangles']:
            for x,y in zip(face,np.roll(face,1)):edges[tuple(sorted((int(x),int(y))))]+=1
        self.assertTrue(all(n==2 for n in edges.values()))
        self.assertTrue(a['report']['terrain']['road_lane_excluded'])
        self.assertFalse(a['report']['runtime_ready'])
        self.assertTrue(a['report']['metrics']['feasible_sampled_alignment'])
        self.assertFalse(any(n.endswith('main.level.json') for n in a['files']))
    def test_source_arrays_not_mutated_and_positive_lod(self):
        original=self.points.copy();a=self.artifact();np.testing.assert_array_equal(self.points,original)
        for n,b in a['files'].items():
            if n.endswith('.dae'):self.assertIn(b'_a300',b);self.assertNotIn(b'_a0"',b)
    def test_unknown_height_never_becomes_zero(self):
        with self.assertRaisesRegex(ValueError,'coverage gap'):
            c.prototype(self.points,lambda p:np.full(len(p),np.nan),provenance={'source':'test'},frame_id='test')
        p=self.points.copy();p[1,2]=np.nan
        with self.assertRaisesRegex(ValueError,'finite'):c.alignment_metrics(p,c.PROFILE)
    def test_real_infeasible_alignment_retains_violation(self):
        p=self.points.copy();p[:,2]=p[:,0]*.3
        self.assertIn('longitudinal_grade',c.alignment_metrics(p,c.PROFILE)['violations'])
        with self.assertRaisesRegex(ValueError,'Duplicate'):c.alignment_metrics(np.array([[0,0,0],[0,0,1],[0,1,2]]),c.PROFILE)
    def test_zoning_changes_generated_terrain_and_conditions_vegetation(self):
        land=lambda p:['forest' if q[0]<200 else 'agriculture' for q in p]
        a=self.artifact(landuse_sampler=land,forest_type='test_tree')
        stats=a['report']['terrain']['zoning_triangle_counts']
        self.assertGreater(stats['forest'],0);self.assertGreater(stats['agriculture'],0)
        plantings=json.loads(a['files']['p32_partial/forest_patch.json'])['placements']
        self.assertGreater(len(plantings),0)
        self.assertTrue(all(v['native_record']['pos'][0]<200 and v['distance_from_road_m']>=12 for v in plantings))
        b=self.artifact(landuse_sampler=land,forest_type='test_tree')
        self.assertEqual(a['files'],b['files'])
    def test_registry_append_and_actual_package_repeat(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);reg=folder/'registry.json';reg.write_bytes(c.json_bytes(CanonicalRegistry().to_dict()))
            result=c.emit_partial(folder/'out',self.artifact(),reg)
            self.assertTrue(result['repeat_build_identical']);self.assertFalse(result['runtime_ready'])
            with zipfile.ZipFile(folder/'out/p32_geo_overlay.NOT_RUNTIME.zip') as z:
                self.assertTrue(all('not_so_japan_toge' in n or n.startswith('p32_partial/') for n in z.namelist()))
                self.assertFalse(any('gameproject_' in n for n in z.namelist()))


if __name__=='__main__':unittest.main()
