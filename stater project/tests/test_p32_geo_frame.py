from pathlib import Path
import importlib.util
import sys
import unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p32_geo_frame import GeoFrame

@unittest.skipUnless(importlib.util.find_spec('pyproj'),'P3.2 isolated GIS interpreter required')
class GeographicFrameTests(unittest.TestCase):
    def test_authoritative_epsg_axis_and_conversion(self):
        frame=GeoFrame();m=frame.metadata()
        self.assertEqual(m['projected_native_axis_order'],['Northing','Easting'])
        east,north=frame.projected(139,36.48)
        self.assertAlmostEqual(east,-74671.75737109815,places=5)
        self.assertAlmostEqual(north,53579.99993255315,places=5)
        params=m['projected_crs']['conversion']['parameters']
        self.assertEqual(next(p['value'] for p in params if p['name']=='Latitude of natural origin'),36)

    def test_local_origin_and_roundtrip_all_study_corners(self):
        f=GeoFrame();self.assertTrue(np.allclose(f.to_local(139,36.48),[0,0]))
        lon=np.array([138.8,139.25,138.8,139.25]);lat=np.array([36.35,36.35,36.60,36.60])
        x,y=f.to_local(lon,lat);a,b=f.to_geographic(x,y)
        self.assertTrue(np.allclose(a,lon,rtol=0,atol=1e-10));self.assertTrue(np.allclose(b,lat,rtol=0,atol=1e-10))

    def test_true_north_and_east_geodesic_at_origin(self):
        from pyproj import Geod
        f=GeoFrame();g=Geod(ellps='GRS80')
        lon,lat,_=g.fwd(139,36.48,0,100)
        x,y=f.to_local(lon,lat);self.assertLess(abs(x),.0001);self.assertAlmostEqual(y,100,delta=.01)
        lon,lat,_=g.fwd(139,36.48,90,100)
        x,y=f.to_local(lon,lat);self.assertLess(abs(y),.0001);self.assertAlmostEqual(x,100,delta=.01)

    def test_convergence_is_not_assumed_constant(self):
        f=GeoFrame();self.assertNotAlmostEqual(f.convergence(138.8,36.6),f.convergence(139.25,36.35),places=2)
        self.assertLess(f.convergence(139,36.48),0)

    def test_no_vertical_transform_and_outside_origin_rejected(self):
        self.assertIn('No vertical transformation',GeoFrame().metadata()['vertical'])
        with self.assertRaises(ValueError):GeoFrame(0,0)

if __name__=='__main__':unittest.main()
