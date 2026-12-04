"""Actual-source terrain role regressions, with finite-footprint counterexamples."""
import hashlib,json,sys,unittest,zipfile
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p35_role_audit as audit

OUTPUT=Path(r'D:\NotSoJapanToge_Geodata\p35\role03')

class ActualRoleAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.report=audit.read(OUTPUT/'role_audit.json')
    def test_actual_source_pins_and_complete_coverage(self):
        expected={'akina':(1047,1008,44024,20),'akagi':(1401,1354,25313,15)}
        for stage,s in self.report['stages'].items():
            self.assertEqual(hashlib.sha256(Path(s['source_archive']).read_bytes()).hexdigest(),s['source_sha256'])
            self.assertEqual((len(s['scene_records']),s['scene_counts']['TSStatic'],s['forest']['placement_count'],s['forest']['type_count']),expected[stage])
            ids=[r['source_reference'] for r in s['scene_records']];self.assertEqual(len(ids),len(set(ids)))
    def test_native_dimension_resolves_256_vs255(self):
        for s in self.report['stages'].values():
            f=s['footprint'];self.assertEqual(f['native_nominal_span_m'],3584);self.assertEqual(f['prior_p33_cache_span_m'],3570)
            for n in f['native_observations']:
                self.assertTrue(np.allclose(n['bounds']['extents'][:2],[3584,3584],rtol=0,atol=.002))
            corners=np.array(f['corners_source_xyz']);matrix=np.array(f['matrix'])
            self.assertAlmostEqual(corners[1,0]-corners[0,0],3584*matrix[0,0],places=9)
            self.assertNotEqual(corners[1,0]-corners[0,0],3584)
    def test_no_collidable_forest_spawn_or_ai_nominee(self):
        for s in self.report['stages'].values():
            self.assertEqual(s['forest']['bounds_overlap_count'],0)
            self.assertEqual(s['parking']['position_overlap_count'],0)
            self.assertEqual(s['parking']['spot_record_count'],40 if s['scene_counts']['TSStatic']==1008 else 57)
            for r in s['scene_records']:
                if r['class']=='TSStatic' and r.get('xy_overlap'):self.assertEqual(r['collisionType'],'None')
                if r['class']=='SpawnSphere':self.assertFalse(r['point_in_footprint'])
                if r['class']=='DecalRoad':self.assertFalse(r['xy_overlap'])
    def test_actual_refinement_preserves_unsupported_satellite(self):
        s=self.report['stages']['akina'];nom=[r for r in s['scene_records'] if r.get('xy_overlap')]
        self.assertEqual(len(nom),6)
        sat=next(r for r in nom if '/bigmap/' in r['source_reference'])
        self.assertEqual(sat['geometry']['status'],'Unknown');self.assertIn('ambiguous polygon',sat['geometry']['reason'])
        for r in nom:
            if r!=sat:self.assertEqual(r['geometry']['finite_plane_contact_triangles'],0)
        ag=[r for r in self.report['stages']['akagi']['scene_records'] if r.get('xy_overlap')]
        self.assertEqual(len(ag),5)
        self.assertEqual(sum(r['geometry']['finite_plane_contact_triangles'] for r in ag),19)
    def test_actual_scripts_and_scan_negative_control(self):
        for s in self.report['stages'].values():
            with zipfile.ZipFile(s['source_archive']) as z:
                for r in s['source_scripts']:
                    raw=z.read(r['member']);self.assertEqual(audit.sha(raw),r['sha256'])
                    self.assertEqual(audit.scan_script(raw.decode('utf-8-sig')),[])
        self.assertEqual(len(audit.scan_script('local z=core_terrain.getTerrainHeight(p)\nlocal n=tb:getNormal(v)')),2)
    def test_finite_plane_rejects_bounds_only_and_elevated(self):
        # Triangle AABB touches rectangle but triangle itself misses its corner.
        missed=np.array([[-3,1,0],[1,-3,0],[-3,-3,0]])
        self.assertEqual(audit.triangle_role([missed],1)['projected_overlap_triangles'],0)
        elevated=np.array([[0,0,2],[1,0,2],[0,1,2]])
        self.assertEqual(audit.triangle_role([elevated],1)['finite_plane_contact_triangles'],0)
        self.assertEqual(audit.triangle_role([elevated-[0,0,2]],1)['finite_plane_contact_triangles'],1)
    def test_fresh_only_and_manifest_integrity(self):
        with self.assertRaisesRegex(ValueError,'Fresh'):audit.build(OUTPUT)
        for name,digest in audit.read(OUTPUT/'manifest.json')['files'].items():self.assertEqual(audit.sha((OUTPUT/name).read_bytes()),digest)

if __name__=='__main__':unittest.main()
