"""Real mapping/clipping/sampling behavior; no native BeamNG claims."""
from pathlib import Path
import json,sys,tempfile,unittest
import numpy as np
import shapely
from shapely.geometry import box,Polygon
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40_mapping import RegionalMapping,matched_anchors
from p40_terrain import clip_chunk,boundary_edges,TerrainSampler,SurfaceField,DEFAULT,jb


class MappingTests(unittest.TestCase):
    def setUp(self):
        self.w=np.array([[1,1],[2,1.5],[3,1.1],[4,2],[5,1.3]],float)
        self.r=self.w@np.array([[3,.2],[-.1,2]])+[500,200]
        self.bounds=[[0,0],[6,4]]

    def test_affine_reference_and_no_folds(self):
        m=RegionalMapping(self.w,self.r,self.bounds)
        np.testing.assert_allclose(m.sample(self.w)['source_xy'],self.r,atol=1e-10)
        self.assertEqual(m.alpha,1);self.assertTrue((m.determinants>0).all())
        self.assertEqual(m.report()['orientation_and_local_fold_gate'],'Passed')

    def test_folded_anchor_field_is_attenuated_not_silently_sampled(self):
        w=np.array([[x,y]for x in [1,2,3]for y in [1,2,3]],float)
        r=w.copy();r[4]+=[0,3]
        m=RegionalMapping(w,r,[[0,0],[4,4]])
        self.assertLess(m.alpha,1);self.assertGreater(m.anchor_residual.max(),0)
        self.assertTrue((m.determinants>.02).all())

    def test_reversed_ambiguous_and_outside_reject(self):
        with self.assertRaises(ValueError):RegionalMapping(self.w,self.r*np.array([-1,1]),self.bounds)
        with self.assertRaises(ValueError):RegionalMapping(np.r_[self.w,self.w[:1]],np.r_[self.r,self.r[:1]],self.bounds)
        with self.assertRaises(ValueError):RegionalMapping(self.w,self.r,self.bounds).sample([[99,0]])

    def test_shared_cell_edge_mapping_continuous_and_deterministic(self):
        m=RegionalMapping(self.w,self.r,self.bounds);n=RegionalMapping(self.w,self.r,self.bounds)
        p=np.array([[x,y]for x in np.linspace(.1,5.9,19)for y in np.linspace(.1,3.9,17)])
        np.testing.assert_array_equal(m.sample(p)['source_xy'],n.sample(p)['source_xy'])
        np.testing.assert_allclose(m.sample(p)['source_xy'],np.c_[p,np.ones(len(p))]@m.affine,atol=1e-10)

    def test_chainage_not_nearest_route(self):
        frames=[{'distance_m':s,'position':[s,0,10]}for s in [0,3,10]]
        w,r=matched_anchors(frames,[[100,0],[104,0],[120,0]],5)
        np.testing.assert_allclose(w[:,0],np.linspace(0,10,5));np.testing.assert_allclose(r[:,0],np.linspace(100,120,5))
        with self.assertRaises(ValueError):matched_anchors(frames[::-1],[[0,0],[1,0]],5)


class ChunkTests(unittest.TestCase):
    def test_clipping_hole_and_common_edge_lattice(self):
        domain=box(0,0,128,64).difference(box(20,20,31,43))
        left=clip_chunk(domain,(0,0,64,64),16,8);right=clip_chunk(domain,(64,0,128,64),32,8)
        polygons=[Polygon(f)for f in left+right]
        self.assertAlmostEqual(shapely.union_all(polygons).area,domain.area,places=7)
        self.assertTrue(all(p.intersection(box(20,20,31,43)).area<1e-9 for p in polygons))
        get=lambda f:sorted(set(round(p[1],8)for t in f for p in t if abs(p[0]-64)<1e-9))
        self.assertEqual(get(left),get(right));self.assertEqual(get(left),list(np.arange(0,65,8)))

    def test_invalid_lattice_and_nonmanifold_rejected(self):
        with self.assertRaises(ValueError):clip_chunk(box(0,0,65,64),(0,0,65,64),16,8)
        with self.assertRaises(ValueError):boundary_edges(np.zeros((4,3)),np.array([[0,1,2],[1,0,3],[0,1,3]]))

    def test_sampling_serialized_triangles_and_holes(self):
        with tempfile.TemporaryDirectory()as td:
            p=Path(td);v=np.array([[0,0,10],[1,0,11],[0,1,12]],float)
            np.savez_compressed(p/'regional_geometry.npz',vertices=v,triangles=[[0,1,2]],landuse=[100,100,100],source_lonlat=[[139,36],[139.1,36],[139,36.1]])
            (p/'domain.geojson').write_bytes(jb(shapely.geometry.mapping(Polygon(v[:,:2]))))
            q=TerrainSampler(p).sample(np.array([[.2,.3],[.9,.9]]))
            self.assertAlmostEqual(q['z'][0],10.8);self.assertEqual(q['landuse_code'][0],100)
            self.assertTrue(q['valid'][0]);self.assertFalse(q['valid'][1]);self.assertTrue(np.isnan(q['z'][1]))
            self.assertAlmostEqual(np.linalg.norm(q['normal'][0]),1)

    def test_long_true_nearest_boundary_is_not_lost_to_midpoint_neighbors(self):
        class Identity:
            def sample(self,p):return {'source_xy':p,'simplex':np.zeros(len(p),int),'confidence':np.ones(len(p)),'jacobian_determinant':np.ones(len(p))}
        frames=[{'distance_m':float(x),'position':[float(x),0,50]}for x in [0,1,2,3]]
        # Thirteen remote-height short segments have close midpoints; the very
        # long true nearest segment has its midpoint 500m away.
        segs=[[[0,0,5],[1000,0,5]]]+[[[i,10,100],[i+.1,10,100]]for i in range(13)]
        vertices=np.asarray(segs,float).reshape(-1,3);edges=np.arange(len(vertices)).reshape(-1,2)
        field=SurfaceField(Identity(),lambda p:np.zeros(len(p)),lambda p:np.ones(len(p)),frames,[[0,0],[3,0]],vertices,edges,DEFAULT)
        z=field.sample(np.array([[0,.08]]))['z'][0]
        self.assertLess(abs(z-5),.001)


class FrozenPilotTests(unittest.TestCase):
    def test_actual_generated_artifact_if_present(self):
        root=Path(r'D:\NotSoJapanToge_Geodata\p40\terrain02')
        if not root.exists():self.skipTest('Private actual pilot is not supplied')
        a=np.load(root/'regional_geometry.npz');m=json.loads((root/'manifest.json').read_text())
        self.assertEqual(len(a['vertices']),m['vertices']);self.assertEqual(len(a['triangles']),m['triangles'])
        self.assertGreater(m['coverage_area_m2'],20_000_000);self.assertGreater(len(m['chunks']),20)
        self.assertTrue(np.isfinite(a['vertices']).all());self.assertEqual(a['triangles'].max()+1,len(a['vertices']))
        polys=shapely.polygons(a['vertices'][a['triangles'],:2]);domain=shapely.geometry.shape(json.loads((root/'domain.geojson').read_text()))
        self.assertLess(abs(shapely.area(polys).sum()-domain.area),.2)
        self.assertGreater(m['mapping']['minimum_jacobian'],0)
        self.assertTrue(all(x['collisionType']in('None','Visible Mesh Final')for x in m['chunks']))
        candidate=json.loads(Path(r'D:\NotSoJapanToge_Geodata\p33\engineering03\haruna_akagi_3_7500_3301\candidate.json').read_text())
        points=np.array([f['position'][:2]for f in candidate['frames']])
        self.assertFalse(TerrainSampler(root).sample(points)['valid'].any())
        cross=np.asarray([f['cross_section']for f in candidate['frames']]);lane=Polygon(np.r_[cross[:,0,:2],cross[::-1,-1,:2]])
        self.assertLess(shapely.area(shapely.intersection(polys,lane)).sum(),.001)


if __name__=='__main__':unittest.main()
