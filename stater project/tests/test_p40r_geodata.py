from pathlib import Path
import sys,tempfile,unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r_geodata import SmoothDem
from p40_context import DATA,load,sha

class DemDesignTests(unittest.TestCase):
    def test_design_smoothing_reduces_pixel_spike_without_filling_missing_cells(self):
        import rasterio
        from rasterio.transform import from_origin
        with tempfile.TemporaryDirectory()as d:
            path=Path(d)/'impulse.tif';a=np.zeros((21,21),np.float32);a[10,10]=100;a[0]=np.nan
            with rasterio.open(path,'w',driver='GTiff',width=21,height=21,count=1,dtype='float32',crs='EPSG:3857',transform=from_origin(0,210,10,10),nodata=np.nan)as ds:ds.write(a,1)
            before=sha(path);sample=SmoothDem(path,20)
            self.assertGreater(sample.array[10,10],0);self.assertLess(sample.array[10,10],100)
            self.assertTrue(np.isnan(sample.array[0]).all());self.assertEqual(sha(path),before)
    def test_explicit_bilinear_interpolation_and_no_nodata_zero_fill(self):
        import rasterio
        from rasterio.transform import from_origin
        from pyproj import Transformer
        inv=Transformer.from_crs(3857,4326,always_xy=True)
        with tempfile.TemporaryDirectory()as d:
            path=Path(d)/'small.tif'
            with rasterio.open(path,'w',driver='GTiff',width=2,height=2,count=1,dtype='float32',crs='EPSG:3857',transform=from_origin(0,20,10,10),nodata=np.nan)as ds:ds.write(np.array([[0,10],[20,30]],np.float32),1)
            sampler=SmoothDem(path);lon,lat=inv.transform([10,100],[10,100]);z=sampler.sample(lon,lat)
            self.assertAlmostEqual(z[0],15,places=5);self.assertTrue(np.isnan(z[1]))
    def test_actual_bounded_extension_preserves_every_original_finite_pixel(self):
        import rasterio
        m=load(DATA/'p40r/dem_extension01/manifest.json')
        self.assertEqual(len(m['tiles']),2);self.assertEqual(sha(m['original_raster']),m['original_sha256']);self.assertEqual(sha(m['new_raster']),m['new_sha256'])
        with rasterio.open(m['original_raster'])as old,rasterio.open(m['new_raster'])as new:
            row,col=new.index(old.bounds.left+old.res[0]/2,old.bounds.top-old.res[1]/2)
            a=old.read(1);b=new.read(1,window=((row,row+old.height),(col,col+old.width)));valid=np.isfinite(a)
            self.assertTrue(np.array_equal(a[valid],b[valid]));self.assertGreater(new.width*new.height,old.width*old.height)

if __name__=='__main__':unittest.main()
