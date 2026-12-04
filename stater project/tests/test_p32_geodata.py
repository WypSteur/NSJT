from pathlib import Path
import io
import importlib.util
import json
import sys
import tempfile
import unittest
import zipfile
import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p32_geodata import (BBOX,STORE,DemSampler,_load_osm,cached_download,decode_dem,
                        iter_mlit_features,sha,tile_extent,tile_ids,tile_xy,validate_bbox)

class GeodataTests(unittest.TestCase):
    def test_bounded_acquisition_budget(self):
        self.assertEqual(len(tile_ids(BBOX,14)),352)
        with self.assertRaises(ValueError):tile_ids(BBOX,17)
        with self.assertRaises(ValueError):validate_bbox([130,30,145,42])

    def test_tile_coordinates_enclose_requested_point(self):
        x,y=tile_xy(139,36.48,14);w,s,e,n=tile_extent(int(x),int(y),14)
        self.assertTrue(w<=139<=e and s<=36.48<=n)

    def test_gsi_native_values_missing_signed_and_size(self):
        a=np.zeros((256,256,3),dtype='uint8');a[0,0]=[128,0,0];a[0,1]=[255,255,156];a[0,2]=[0,1,0]
        stream=io.BytesIO();Image.fromarray(a).save(stream,format='PNG');z=decode_dem(stream.getvalue())
        self.assertTrue(np.isnan(z[0,0]));self.assertEqual(z[0,1],-1);self.assertEqual(z[0,2],2.56)
        small=io.BytesIO();Image.new('RGB',(2,2)).save(small,format='PNG')
        with self.assertRaises(ValueError):decode_dem(small.getvalue())

    def test_cache_never_accepts_mutated_payload_or_wrong_url(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'tile.png';p.write_bytes(b'original')
            p.with_suffix('.png.download.json').write_text(json.dumps({'url':'https://example.test/source','size':8,'sha256':sha(b'original')}))
            self.assertEqual(cached_download('https://example.test/source',p)['size'],8)
            with self.assertRaises(ValueError):cached_download('https://example.test/different',p)
            p.write_bytes(b'altered!')
            with self.assertRaises(ValueError):cached_download('https://example.test/source',p)

    def test_existing_unproven_raw_file_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'x';p.write_bytes(b'x')
            with self.assertRaisesRegex(ValueError,'provenance'):cached_download('https://example.test/x',p)

    def test_missing_osm_references_and_partial_response_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'osm.json'
            for data in [{'remark':'runtime error','elements':[]},{'elements':[{'type':'way','id':1,'nodes':[2,3],'tags':{'highway':'primary'}}]}]:
                p.write_text(json.dumps(data))
                with self.assertRaises(ValueError):_load_osm(p)

    def test_official_stream_reader_rejects_wrong_crs_and_truncation(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'bad.zip'
            for text in ['{\n"crs":{"properties":{"name":"EPSG:4326"}},\n"features": [\n]\n}', '{\n"features": [\n']:
                with zipfile.ZipFile(p,'w') as z:z.writestr('x.geojson',text)
                with self.assertRaises((ValueError,json.JSONDecodeError)):list(iter_mlit_features(p))

    @unittest.skipUnless((STORE/'raw'/'osm_highways.json').exists(),'Actual locally acquired P3.2 dataset not available')
    def test_actual_osm_complete_identity_references(self):
        data,nodes,ways=_load_osm(STORE/'raw'/'osm_highways.json')
        self.assertEqual(len(nodes),456144);self.assertEqual(len(ways),68477)
        self.assertTrue(any(w.get('tags',{}).get('bridge') for w in ways))
        self.assertTrue(any(w.get('tags',{}).get('tunnel') for w in ways))

    @unittest.skipUnless((STORE/'raw'/'mlit'/'L03-b-21_5438-jgd2011_GML.zip').exists(),'Actual official archive unavailable')
    def test_actual_landuse_source_first_polygon_and_category(self):
        source=iter_mlit_features(STORE/'raw'/'mlit'/'L03-b-21_5438-jgd2011_GML.zip')
        first=next(source);source.close()
        self.assertEqual(first['properties']['土地利用種別'],'0500')
        self.assertEqual(first['geometry']['coordinates'][0][0],[138.,36.])

    @unittest.skipUnless(importlib.util.find_spec('rasterio') and (STORE/'processed'/'dem_gsi_mercator.tif').exists(),'P3.2 GIS raster unavailable')
    def test_actual_dem_coverage_and_missing_outside_not_fabricated(self):
        sampler=DemSampler()
        try:
            z=sampler.sample([138.9,139.05,139.2],[36.5,36.45,36.55])
            self.assertTrue(np.isfinite(z).all());self.assertTrue((z>0).all())
            self.assertTrue(np.isnan(sampler.sample(0,0)))
        finally:sampler.close()

if __name__=='__main__':unittest.main()
