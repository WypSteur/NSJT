import sys,unittest,json,zipfile
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r_clearance import TerrainIndex,triangle_contacts,contact_points,payload_triangles,classify_contact,BASE,DATA

class ClearanceTests(unittest.TestCase):
    def test_exact_triangle_not_aabb(self):
        a=np.array([[[0,0,0],[2,0,0],[0,2,0]]],float)
        b=np.array([[[1.5,1.5,0],[2,1.5,0],[1.5,2,0]]],float)
        self.assertFalse(triangle_contacts(a,b)[0])
        self.assertFalse(triangle_contacts(a,b+[0,0,.01])[0])
        self.assertTrue(triangle_contacts(a,b-[1,1,0])[0])
    def test_vertical_crossing_and_witness(self):
        a=np.array([[0,0,0],[2,0,0],[0,2,0]],float)
        b=np.array([[.5,.5,-1],[.5,.5,1],[.5,1,1]],float)
        self.assertTrue(triangle_contacts(a[None],b[None])[0])
        points=contact_points(a,b);self.assertGreaterEqual(len(points),2);self.assertLess(abs(points[:,2]).max(),1e-8)
    def test_root_band_does_not_confuse_tall_triangle_with_contact(self):
        t=TerrainIndex(np.array([[0,0,0],[2,0,0],[0,2,0]]),[[0,1,2]])
        source=np.array([[[.5,.5,-1],[.5,.5,10],[.5,1,10]]])
        result=t.compare_triangles(source,root_z=0)
        self.assertEqual(result['above_root_contact_pairs'],0)
        elevated=TerrainIndex(np.array([[0,0,2],[2,0,2],[0,2,2]]),[[0,1,2]])
        result=elevated.compare_triangles(source,root_z=0)
        self.assertEqual(result['above_root_contact_pairs'],1)
        self.assertAlmostEqual(result['above_root_contact_witnesses'][0]['above_root_m'],2)
    def test_pitched_original_root_axis_is_not_world_z(self):
        terrain=TerrainIndex(np.array([[-2,-2,2],[2,-2,2],[0,2,2]]),[[0,1,2]])
        source=np.array([[[0,0,0],[0,0,3],[0,1,3]]],float)
        raw=terrain.compare_triangles(source,root_z=0)
        corrected=terrain.compare_triangles(source,root_z=0,root_frame={'position':[0,0,0],'rotationMatrix':[0,0,1,0,1,0,-1,0,0]})
        self.assertEqual(raw['above_root_contact_pairs'],1)
        self.assertEqual(corrected['above_root_contact_pairs'],0)
    def test_burial_without_surface_intersection(self):
        t=TerrainIndex(np.array([[0,0,2],[4,0,2],[0,4,2]]),[[0,1,2]])
        source=np.array([[[.5,.5,0],[1,.5,0],[.5,1,0]]])
        result=t.compare_triangles(source)
        self.assertEqual(result['surface_contact_pairs'],0);self.assertGreater(result['burial_sample_count'],0)
        self.assertEqual(result['max_burial_sample_depth_m'],2)
    def test_multi_surface_sampling_retained(self):
        v=np.array([[0,0,1],[2,0,1],[0,2,1],[0,0,3],[2,0,3],[0,2,3]])
        sampled=TerrainIndex(v,[[0,1,2],[3,4,5]]).sample([[.5,.5,0]])
        self.assertEqual(sorted(z for _,z in sampled[0]),[1,3])
    def test_degenerate_is_not_silently_clear(self):
        with self.assertRaises(ValueError):triangle_contacts(np.zeros((1,3,3)),np.zeros((1,3,3)))
    def test_coplanar_contact_coordinates(self):
        a=np.array([[0,0,4],[2,0,4],[0,2,4]],float);b=a+[.25,.25,0]
        points=contact_points(a,b);self.assertGreater(len(points),0);self.assertTrue(np.allclose(points[:,2],4))
    def test_boundary_touch_is_distinguished_from_penetration(self):
        a=np.array([[0,0,0],[2,0,0],[0,2,0]],float)
        crossing=np.array([[.5,.5,-1],[.5,.5,1],[.5,1,1]],float)
        boundary=np.array([[0,0,0],[2,0,0],[0,-2,0]],float)
        self.assertEqual(classify_contact(a,crossing)['classification'],'transverse interior/interior crossing')
        self.assertEqual(classify_contact(a,boundary)['classification'],'coplanar boundary touch')
        self.assertEqual(classify_contact(a,a)['classification'],'coplanar positive-area overlap')
    def test_retained_actual_forest_above_root_nominee(self):
        # This is the real P4.0 flagged source instance, not a mirrored model of
        # the algorithm. It proves an XY/root-only check missed actual geometry
        # above the root screen; botanical identity is deliberately not inferred.
        terrain=TerrainIndex.from_npz(DATA/'p40/terrain02/regional_geometry.npz')
        key='NSJT_FOREST_TYPE_5e1f6015d41c0257986c9249b981b049ead4706748047a75fc742c357f90208a'
        with zipfile.ZipFile(BASE) as z:
            definition=json.loads(z.read('levels/not_so_japan_toge/art/forest/managedItemData.json'))[key]
            row=json.loads(z.read('levels/not_so_japan_toge/forest/'+key+'.forest4.json').splitlines()[120])
            local,_=payload_triangles(z.read(definition['shapeFile'].lstrip('/')))
        world=local@np.asarray(row['rotationMatrix']).reshape(3,3)*row['scale']+row['pos']
        result=terrain.compare_triangles(world,root_z=row['pos'][2])
        self.assertGreater(result['above_root_contact_pairs'],0)
        self.assertGreater(max(p['above_root_m'] for p in result['above_root_contact_witnesses']),1.5)

if __name__=='__main__':unittest.main()
