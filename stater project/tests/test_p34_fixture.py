from pathlib import Path
import io,json,sys,unittest,zipfile,hashlib,tempfile
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p34_fixture import BASE,build,ACCEPTED,probes
from p33_pipeline import load

FIXTURE=Path(r'D:\NotSoJapanToge_Geodata\p34\fixture03')


class ActualTerrainFixtureTests(unittest.TestCase):
    def setUp(self):
        if not FIXTURE.exists():self.skipTest('Private P3.4 diagnostic fixture unavailable')

    def test_exact_four_terrains_payloads_material_closure_no_support_floor(self):
        m=load(FIXTURE/'manifest.json');c=load(FIXTURE/'contract.json')
        with zipfile.ZipFile(FIXTURE/'nsjt_p34_terrain.zip') as z,zipfile.ZipFile(ACCEPTED/'not_so_japan_toge.zip') as accepted:
            self.assertEqual(set(z.namelist()),set(m['files']))
            for row in m['source_payloads']:self.assertEqual(z.read(row['member']),accepted.read(row['member']))
            records=[json.loads(line) for n in z.namelist() if n.endswith('items.level.json') for line in z.read(n).decode().splitlines()]
            self.assertEqual(sum(r['class']=='TerrainBlock' for r in records),4)
            self.assertEqual(sum(r['class']=='LevelInfo' for r in records),1)
            spawn=next(r for r in records if r['class']=='SpawnSphere')
            for t in c['terrains']:
                for q in t['probes']:self.assertGreater(np.linalg.norm(np.asarray(spawn['position'])[:2]-np.asarray(q['world_xyz_m'])[:2]),90)
            self.assertFalse(any(r['class'] in ('GroundPlane','Forest','MeshRoad') for r in records))
            self.assertEqual(len(c['witnesses']),5)
            for w in c['witnesses']:
                r=next(r for r in records if r['name']==w['name'])
                for field in w['omitted']:self.assertNotIn(field,r)
                if r['class']=='SFXEmitter':self.assertFalse(r['playOnAdd']);self.assertEqual(r['volume'],0)
            self.assertEqual(z.read(BASE+'mainLevel.lua'),b'local M = {}\nreturn M\n')
            self.assertFalse(any('ck_map' in n.lower() or n.endswith('.zip') for n in z.namelist()))
            material_names=[]
            for n in z.namelist():
                if '/art/terrain/' in n and n.endswith('.materials.json'):
                    material_names.extend(r['internalName'] for r in json.loads(z.read(n)).values())
            self.assertEqual(len(set(material_names)),2)
            for t in c['terrains']:self.assertIn(t['material_internal_name'],material_names)

    def test_actual_discriminating_points_and_rigid_stage_transform(self):
        c=load(FIXTURE/'contract.json')
        bounds=[]
        for t in c['terrains']:
            p=t['stage_transform'];a=np.deg2rad(p['yaw_degrees']);r=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
            expected=r@np.asarray(t['source_record']['position'])+p['translation_xyz_m']+np.asarray(t['lab_offset_m'])
            np.testing.assert_allclose(t['position_m'],expected,atol=1e-10)
            np.testing.assert_allclose(t['rotation_matrix'],r@np.array(t['source_record']['rotationMatrix']).reshape(3,3),atol=1e-14)
            a,b=t['probes'][1:3]
            self.assertTrue(a['inside_yaw_255_and_256']);self.assertFalse(a['inside_reference_255_and_256'])
            self.assertFalse(b['inside_yaw_255_and_256']);self.assertTrue(b['inside_reference_255_and_256'])
            points=np.array(t['position_m'])+np.array([[x,y,0] for x in [0,3584] for y in [0,3584]])@np.array(t['rotation_matrix']).T
            bounds.append((points.min(axis=0),points.max(axis=0)))
        for i,(lo,hi) in enumerate(bounds):
            for a,b in bounds[i+1:]:self.assertTrue(np.any(hi[:2]<a[:2]) or np.any(b[:2]<lo[:2]))

    def test_repeat_produces_exact_package_without_canonical_library_copy(self):
        root=Path(r'D:\NotSoJapanToge_Geodata\p34')
        with tempfile.TemporaryDirectory(prefix='test_repeat_',dir=root) as d:
            self.assertTrue(Path(d).resolve().is_relative_to(root.resolve()))
            output=Path(d)/'fixture';m=build(output)
            self.assertEqual(m['package_sha256'],load(FIXTURE/'manifest.json')['package_sha256'])
            self.assertEqual((output/'nsjt_p34_terrain.zip').read_bytes(),(FIXTURE/'nsjt_p34_terrain.zip').read_bytes())


if __name__=='__main__':unittest.main()
