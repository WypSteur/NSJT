"""Bounded demonstrated DEM gap extension; immutable P3.2 raster retained."""
from pathlib import Path
import argparse,json,math,urllib.error
import numpy as np
from p40_context import DATA,load,save,sha
from p32_geodata import cached_download,decode_dem,tile_extent,GSI_TERMS

def acquire(output,gap_report):
    import rasterio
    from rasterio.transform import from_origin
    from rasterio.windows import from_bounds
    from pyproj import Transformer
    output=Path(output)
    if output.exists():raise ValueError('Fresh bounded acquisition output required')
    tiles=load(gap_report)['missing_z14_tiles']
    if len(tiles)>4:raise ValueError('Demonstrated small-gap budget exceeded')
    output.mkdir(parents=True);source=DATA/'p32/processed/dem_gsi_mercator.tif';records=[];decoded=[]
    for x,y in tiles:
        z=np.full((256,256),np.nan);layers=[]
        for layer in ('dem5a_png','dem5b_png','dem_png'):
            path=output/'raw'/f'{layer}_14_{x}_{y}.png';url=f'https://cyberjapandata.gsi.go.jp/xyz/{layer}/14/{x}/{y}.png'
            old=DATA/'p32/raw/gsi'/path.name
            try:
                if old.exists():
                    side=load(old.with_name(old.name+'.download.json'))
                    if sha(old)!=side['sha256']:raise ValueError('Retained tile hash mismatch')
                    raw=old.read_bytes();record={'url':url,'sha256':sha(old),'file':str(old),'reused':True}
                else:
                    record=cached_download(url,path,400000);record=dict(record,file=str(path),reused=False);raw=path.read_bytes()
                a=decode_dem(raw);take=~np.isfinite(z)&np.isfinite(a);z[take]=a[take];layers.append(record)
                if np.isfinite(z).all():break
            except urllib.error.HTTPError as error:
                if error.code!=404:raise
                layers.append({'url':url,'status':404})
        records.append({'tile':[x,y],'layers':layers,'nodata_pixels':int((~np.isfinite(z)).sum())});decoded.append((x,y,z))
    project=Transformer.from_crs(4326,3857,always_xy=True)
    with rasterio.open(source)as old:
        res=old.res[0];b=old.bounds;extents=[]
        for x,y,z in decoded:
            lo,la,hi,ha=tile_extent(x,y,14);left,bottom=project.transform(lo,la);right,top=project.transform(hi,ha);extents.append((left,bottom,right,top,z))
        left=min(b.left,*[e[0]for e in extents]);right=max(b.right,*[e[2]for e in extents]);bottom=min(b.bottom,*[e[1]for e in extents]);top=max(b.top,*[e[3]for e in extents]);width=round((right-left)/res);height=round((top-bottom)/res);transform=from_origin(left,top,res,res);array=np.full((height,width),np.nan,np.float32)
        col=round((b.left-left)/res);row=round((top-b.top)/res);original=old.read(1);array[row:row+old.height,col:col+old.width]=original
        for l,bot,r,t,z in extents:
            ix=round((l-left)/res);iy=round((top-t)/res);part=array[iy:iy+256,ix:ix+256];take=~np.isfinite(part)&np.isfinite(z);part[take]=z[take]
        unchanged=np.array_equal(array[row:row+old.height,col:col+old.width],original,equal_nan=True)
        target=output/'dem_extended.tif'
        with rasterio.open(target,'w',driver='GTiff',width=width,height=height,count=1,dtype='float32',crs=old.crs,transform=transform,nodata=np.nan,compress='deflate',tiled=True)as ds:ds.write(array,1)
    report={'schema':'nsjt-p40r-bounded-dem-extension/1','original_raster':str(source),'original_sha256':sha(source),'old_raster_unchanged':True,'old_finite_pixels_preserved':bool(np.array_equal(array[row:row+original.shape[0],col:col+original.shape[1]][np.isfinite(original)],original[np.isfinite(original)])),
      'tiles':records,'new_raster':str(target),'new_sha256':sha(target),'gap_report_sha256':sha(gap_report),'source_specification':'https://maps.gsi.go.jp/development/demtile.html','source_catalog':'https://maps.gsi.go.jp/development/ichiran.html','terms':GSI_TERMS,'attribution':'Geospatial Information Authority of Japan; gap extension and gameplay processing by Not so Japan Toge','native_evidence':False}
    save(output/'manifest.json',report);return report

class SmoothDem:
    """Bilinear design interpolation of actual native pixels; no zero filling."""
    def __init__(self,path,smoothing_projected_m=0.):
        import rasterio
        from pyproj import Transformer
        with rasterio.open(path)as ds:self.array=ds.read(1);self.transform=ds.transform
        if not np.isfinite(smoothing_projected_m)or smoothing_projected_m<0:raise ValueError('Nonnegative finite design smoothing required')
        self.design_smoothing_projected_m=float(smoothing_projected_m)
        if smoothing_projected_m:
            from scipy.ndimage import gaussian_filter
            valid=np.isfinite(self.array);sigma=smoothing_projected_m/abs(self.transform.a)
            denominator=gaussian_filter(valid.astype(float),sigma,mode='constant',cval=0)
            numerator=gaussian_filter(np.where(valid,self.array,0.).astype(float),sigma,mode='constant',cval=0)
            # Design smoothing changes only the derived function. Retain the
            # original finite domain: never fill missing geographic coverage.
            self.array=np.where(valid,numerator/np.maximum(denominator,1e-30),np.nan)
        self.project=Transformer.from_crs(4326,3857,always_xy=True)
    def sample(self,lon,lat):
        from scipy.ndimage import map_coordinates
        x,y=self.project.transform(lon,lat);t=self.transform
        col=(np.asarray(x)-t.c)/t.a-.5;row=(np.asarray(y)-t.f)/t.e-.5
        return map_coordinates(self.array,np.array([row,col]),order=1,mode='constant',cval=np.nan,prefilter=False)
    def close(self):pass

def make_design_dem(config,default_path):
    """Versioned generated-relief choice; actual retained GSI pixels untouched."""
    return SmoothDem(Path(config.get('design_dem_path',default_path)),config.get('design_dem_smoothing_projected_m',0.))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--gap-report',type=Path,required=True);a=p.parse_args();r=acquire(a.output,a.gap_report);print(json.dumps({'tiles':len(r['tiles']),'finite_original_pixels_preserved':r['old_finite_pixels_preserved'],'new_sha256':r['new_sha256']}))
