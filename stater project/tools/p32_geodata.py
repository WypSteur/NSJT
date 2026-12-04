"""Bounded cached acquisition and actual GIS normalization, never BeamNG staging.

Raw downloads are immutable and hash checked. Separate processed products contain
no original stage payload. No synthetic elevation is substituted for missing DEM.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import io
import json
import math
from pathlib import Path
import urllib.error
import urllib.parse
import urllib.request
import zipfile
import numpy as np
from PIL import Image
from p32_geo_frame import GeoFrame

ROOT = Path(__file__).resolve().parents[1]
STORE = Path(r'D:\NotSoJapanToge_Geodata\p32')
BBOX = [138.80, 36.35, 139.25, 36.60]  # west,south,east,north; approximately40x28km
GSI_TERMS = 'https://www.gsi.go.jp/kikakuchousei/kikakuchousei40182.html'

def sha(data):
    return hashlib.sha256(data).hexdigest()

def write_json(path, data):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(data, sort_keys=True, indent=2, allow_nan=False, ensure_ascii=False) + '\n').encode('utf-8')
    if path.exists() and path.read_bytes() == payload:
        return sha(payload)
    path.write_bytes(payload)
    return sha(payload)

def validate_bbox(bbox):
    w,s,e,n = bbox
    if not (138.5 <= w < e <= 139.5 and 36.2 <= s < n <= 36.8 and (e-w)*(n-s) <= .15):
        raise ValueError('AOI exceeds explicitly bounded Haruna-Akagi pilot')
    return bbox

def cached_download(url, path, limit=100_000_000, data=None):
    """No refresh/overwrite: a cache hit must match its recorded SHA and URL."""
    path = Path(path); sidecar = path.with_suffix(path.suffix + '.download.json')
    if path.exists():
        if not sidecar.exists():
            raise ValueError('Existing raw download lacks provenance: ' + str(path))
        record = json.loads(sidecar.read_text(encoding='utf-8'))
        value = path.read_bytes()
        if record['url'] != url or record['sha256'] != sha(value) or record['size'] != len(value):
            raise ValueError('Raw cache provenance/hash mismatch: ' + str(path))
        return record
    path.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, data=data, headers={'User-Agent':'NotSoJapanToge-Geodata/0.1 (private bounded GIS study)'})
    with urllib.request.urlopen(request, timeout=240) as response:
        value = response.read(limit + 1)
        if len(value) > limit:
            raise ValueError('Bounded download limit exceeded')
        record = {'url':url, 'headers':dict(response.headers), 'status':response.status,
                  'size':len(value), 'sha256':sha(value), 'downloaded_utc':datetime.now(timezone.utc).isoformat()}
    # Never store an Overpass failure under the successful dataset identity.
    if 'overpass' in url:
        parsed = json.loads(value)
        if parsed.get('remark') or 'elements' not in parsed:
            raise ValueError('Incomplete Overpass result: ' + str(parsed.get('remark')))
    with path.open('xb') as stream:
        stream.write(value)
    write_json(sidecar, record)
    return record

def tile_xy(lon, lat, zoom):
    n = 2**zoom
    return (lon+180)/360*n, (1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*n

def tile_extent(x, y, zoom):
    n = 2**zoom
    return [x/n*360-180, math.degrees(math.atan(math.sinh(math.pi*(1-2*(y+1)/n)))),
            (x+1)/n*360-180, math.degrees(math.atan(math.sinh(math.pi*(1-2*y/n))))]

def tile_ids(bbox, zoom):
    validate_bbox(bbox)
    x0,y1 = tile_xy(bbox[0], bbox[1], zoom); x1,y0 = tile_xy(bbox[2], bbox[3], zoom)
    result = [(x,y) for y in range(math.floor(y0), math.floor(y1)+1) for x in range(math.floor(x0),math.floor(x1)+1)]
    if len(result)>500:
        raise ValueError('Tile budget exceeded; choose bounded zoom/extent')
    return result

def decode_dem(value):
    rgb = np.asarray(Image.open(io.BytesIO(value)).convert('RGB'), dtype=np.int32)
    if rgb.shape != (256,256,3):
        raise ValueError('Not a native256x256 GSI DEM tile')
    code = rgb[:,:,0]*65536 + rgb[:,:,1]*256 + rgb[:,:,2]
    heights = np.where(code > 8388608, code - 16777216, code).astype(np.float64)*.01
    heights[code == 8388608] = np.nan
    return heights

def acquire_dem(store=STORE, bbox=BBOX, zoom=14):
    """DEM5A preferred, DEM5B/DEM10B explicit only for absent/incomplete tiles.

    Each layer's actual no-data mask remains in raw PNG. Per-pixel source codes
    prevent fallback masquerading as five-metre or one-metre coverage.
    """
    tasks=tile_ids(bbox,zoom)
    def fetch(pair):
        x,y=pair; layers=[]; covered=np.zeros((256,256),dtype=bool)
        for layer in ('dem5a_png','dem5b_png','dem_png'):
            path=Path(store)/'raw'/'gsi'/f'{layer}_{zoom}_{x}_{y}.png'
            url=f'https://cyberjapandata.gsi.go.jp/xyz/{layer}/{zoom}/{x}/{y}.png'
            try:
                record=cached_download(url,path,400000)
                z=decode_dem(path.read_bytes());valid=np.isfinite(z)
                layers.append({'layer':layer,'file':str(path),'record':record,'valid_pixels':int(valid.sum()),
                               'nodata_pixels':int((~valid).sum())})
                covered |= valid
                if covered.all(): break
            except urllib.error.HTTPError as exc:
                if exc.code !=404:raise
                layers.append({'layer':layer,'url':url,'http_status':404,'coverage':'absent tile'})
        return {'x':x,'y':y,'zoom':zoom,'extent_lonlat':tile_extent(x,y,zoom),'layers':layers,
                'uncovered_pixels':int((~covered).sum())}
    with ThreadPoolExecutor(max_workers=4) as executor:
        tiles=list(executor.map(fetch,tasks))
    manifest={'schema':'nsjt-gsi-dem-acquisition-1','bbox':bbox,'zoom':zoom,'tiles':tiles,
              'resolution_policy':'z14 ~7.7m ground pixels here; DEM5A/B nominal5m or DEM10B nominal10m sources, linearly smoothed tiles',
              'vertical':'GSI service elevation values revised to Survey Results2024 on2026-03-31; metres above geoid/TP reference, not ellipsoidal. Per-tile survey epoch unencoded; no source-stage Z calibration.',
              'terms':GSI_TERMS,'attribution':'Geospatial Information Authority of Japan (GSI); processed by Not so Japan Toge'}
    write_json(Path(store)/'raw'/'gsi'/'manifest.json',manifest)
    return manifest

def acquire_coverage_probes(store=STORE):
    """Four spatial probes at each layer's maximum zoom, not a coverage polygon."""
    points={'haruna_road':(138.925,36.49),'ikaho':(138.919,36.497),
            'valley':(139.015,36.46),'akagi_road':(139.175,36.51)}
    records=[]
    for name,(lon,lat) in points.items():
        for layer,zoom in [('dem1a_png',17),('dem5a_png',15),('dem5b_png',15),('dem_png',14)]:
            x,y=map(math.floor,tile_xy(lon,lat,zoom))
            url=f'https://cyberjapandata.gsi.go.jp/xyz/{layer}/{zoom}/{x}/{y}.png'
            path=Path(store)/'raw'/'coverage_probes'/f'{name}_{layer}_{zoom}_{x}_{y}.png'
            try:
                record=cached_download(url,path,400000);values=decode_dem(path.read_bytes())
                records.append({'point':name,'lonlat':[lon,lat],'layer':layer,'zoom':zoom,'file':str(path),
                                'valid_pixels':int(np.isfinite(values).sum()),'nodata_pixels':int(np.isnan(values).sum()),**record})
            except urllib.error.HTTPError as exc:
                if exc.code!=404:raise
                records.append({'point':name,'lonlat':[lon,lat],'layer':layer,'zoom':zoom,'url':url,'http_status':404})
    result={'records':records,'policy':'Four point-adjacent tileprobes only, not complete1m coverage audit'}
    write_json(Path(store)/'raw'/'coverage_probes'/'manifest.json',result);return result

def acquire_osm(store=STORE,bbox=BBOX):
    validate_bbox(bbox); w,s,e,n=bbox
    query=f'[out:json][timeout:180][maxsize:80000000];way[highway]({s:.2f},{w:.2f},{n:.2f},{e:.2f});(._;>;);out body;'
    raw=Path(store)/'raw';raw.mkdir(parents=True,exist_ok=True)
    qpath=raw/'osm_highways.query.txt'
    if qpath.exists() and qpath.read_text()!=query:
        raise ValueError('Frozen Overpass query differs from requested bounds/query')
    elif not qpath.exists():qpath.write_text(query)
    record=cached_download('https://overpass-api.de/api/interpreter',raw/'osm_highways.json',80_000_000,
                           urllib.parse.urlencode({'data':query}).encode())
    return record

def iter_mlit_features(zip_path):
    """Stream actual official line-oriented GeoJSON dialect, strict JSON parser.

    Avoid loading two 221MB land-use vectors into a multi-GB Python object tree.
    Reject unsupported serialization instead of silently losing feature lines.
    """
    with zipfile.ZipFile(zip_path) as archive:
        names=[n for n in archive.namelist() if n.lower().endswith('.geojson')]
        if len(names)!=1:raise ValueError('Expected exactly one official GeoJSON member')
        with io.TextIOWrapper(archive.open(names[0]),encoding='utf-8-sig') as stream:
            header=[];started=False;ended=False
            for line in stream:
                line=line.strip()
                if not line:continue
                if not started:
                    if line=='"features": [':
                        metadata=json.loads('\n'.join(header)+ '\n"features": []}')
                        crs=metadata.get('crs',{}).get('properties',{}).get('name')
                        if crs!='urn:ogc:def:crs:EPSG::6668':raise ValueError('Unsupported official vector CRS: '+str(crs))
                        started=True
                    else:header.append(line)
                elif line in (']','}'):
                    ended=True
                else:
                    if ended:raise ValueError('Unexpected trailing GeoJSON contents')
                    value=json.loads(line.removesuffix(','))
                    if value.get('type')!='Feature':raise ValueError('Unsupported vector feature serialization')
                    yield value
            if not started or not ended:raise ValueError('Truncated official GeoJSON')

def normalize_mlit(store=STORE,frame=None,bbox=BBOX):
    from shapely.geometry import shape,box
    import rasterio
    from rasterio.transform import from_origin
    frame=frame or GeoFrame();validate_bbox(bbox);w,s,e,n=bbox;area=box(*bbox)
    out=Path(store)/'processed';out.mkdir(parents=True,exist_ok=True)
    road_features=[];counts={};land=np.zeros((round((n-s)*1200),round((e-w)*800)),dtype='uint16')
    land_cells=0;missing=0
    for path in sorted((Path(store)/'raw'/'mlit').glob('*.zip')):
        record=json.loads(path.with_suffix(path.suffix+'.download.json').read_text())
        if sha(path.read_bytes())!=record['sha256']:raise ValueError('MLIT ZIP changed')
        retained=0;total=0
        for index,feature in enumerate(iter_mlit_features(path)):
            total+=1;geometry=feature['geometry'];coords=geometry['coordinates']
            if geometry['type']=='LineString':
                # Cheap bbox rejection before creating Shapely objects.
                a=np.asarray(coords)
                if a[:,0].max()<w or a[:,0].min()>e or a[:,1].max()<s or a[:,1].min()>n:continue
                original=shape(geometry)
                if not original.intersects(area):continue
                clipped=original.intersection(area)
                lines=list(clipped.geoms) if clipped.geom_type=='MultiLineString' else [clipped]
                for j,line in enumerate(lines):
                    if line.geom_type!='LineString' or line.length==0:continue
                    lonlat=np.asarray(line.coords);x,y=frame.to_local(lonlat[:,0],lonlat[:,1])
                    road_features.append({'type':'Feature','id':f'{path.stem}:{index}:{j}',
                        'properties':{'source_zip':path.name,'source_feature_index':index,**feature['properties']},
                        'geometry':{'type':'LineString','coordinates':np.column_stack([x,y]).tolist()}})
                retained+=1
            elif geometry['type']=='Polygon' and path.name.startswith('L03'):
                a=np.asarray(coords[0]);cx=float(a[:-1,0].mean());cy=float(a[:-1,1].mean())
                if not (w<=cx<e and s<=cy<n):continue
                if len(coords)!=1 or abs(np.ptp(a[:,0])-.00125)>1e-7 or abs(np.ptp(a[:,1])-1/1200)>1e-7:
                    raise ValueError('Unexpected land-use cell geometry')
                row=int((n-cy)*1200);col=int((cx-w)*800);code=int(feature['properties']['土地利用種別'])
                if land[row,col] and land[row,col]!=code:raise ValueError('Overlapping land-use categories')
                land[row,col]=code;land_cells+=1;retained+=1
            else:raise ValueError('Unsupported required MLIT geometry: '+geometry['type'])
        counts[path.name]={'source_features':total,'retained_features':retained,'source_sha256':record['sha256']}
    road_path=out/'mlit_roads.local.geojson'
    write_json(road_path,{'type':'FeatureCollection','coordinate_frame':frame.metadata(),'features':road_features,
                         'accuracy':'N13 published horizontal standard deviation25m, not lane/collision geometry; no supplied node-link topology'})
    land_path=out/'mlit_landuse_2021.tif'
    with rasterio.open(land_path,'w',driver='GTiff',width=land.shape[1],height=land.shape[0],count=1,dtype='uint16',
                       crs='EPSG:6668',transform=from_origin(w,n,1/800,1/1200),nodata=0,compress='deflate') as target:
        target.write(land,1);target.set_band_description(1,'Official2021 nominal100m land-use mesh; source code,0missing')
    report={'schema':'nsjt-mlit-normalization-1','bbox':bbox,'files':counts,'road_segments':len(road_features),
            'road_file':str(road_path),'road_sha256':sha(road_path.read_bytes()),'landuse_file':str(land_path),
            'landuse_sha256':sha(land_path.read_bytes()),'landuse_shape':list(land.shape),'landuse_source_cells':land_cells,
            'landuse_nodata_cells':int((land==0).sum()),'landuse_counts':{str(int(c)):int((land==c).sum()) for c in np.unique(land)},
            'landuse_resolution':'1/800degree longitude by1/1200degree latitude (official nominal100m mesh, not exact100x100m)',
            'landuse_year':2021,'road_year':2024,'N13_accuracy_horizontal_stddev_m':25}
    write_json(out/'mlit_report.json',report);return report

def acquire_mlit(store=STORE):
    records=[]
    for mesh in ('5438','5439'):
        for folder,name in [('N13/N13-24',f'N13-24_{mesh}_GEOJSON.zip'),('L03-b/L03-b-21',f'L03-b-21_{mesh}-jgd2011_GML.zip')]:
            url=f'https://nlftp.mlit.go.jp/ksj/gml/data/{folder}/{name}'
            record=cached_download(url,Path(store)/'raw'/'mlit'/name)
            records.append({'file':name,**record})
    return records

def _load_osm(path):
    data=json.loads(Path(path).read_text(encoding='utf-8'))
    if data.get('remark'):raise ValueError('Incomplete Overpass extract')
    elements=data['elements'];ids=[(a['type'],a['id']) for a in elements]
    if len(ids)!=len(set(ids)):raise ValueError('Duplicate OSM element identity')
    nodes={a['id']:a for a in elements if a['type']=='node'}
    ways=[a for a in elements if a['type']=='way' and 'highway' in a.get('tags',{})]
    for way in ways:
        if len(way.get('nodes',[]))<2 or any(n not in nodes for n in way['nodes']):
            raise ValueError('Incomplete way node references: '+str(way['id']))
    return data,nodes,ways

def normalize_osm(store=STORE,frame=None):
    frame=frame or GeoFrame();raw=Path(store)/'raw'/'osm_highways.json'
    data,nodes,ways=_load_osm(raw)
    features=[]
    for way in sorted(ways,key=lambda a:a['id']):
        coords=[(nodes[n]['lon'],nodes[n]['lat']) for n in way['nodes']]
        x,y=frame.to_local(*zip(*coords))
        features.append({'type':'Feature','id':way['id'],'properties':{'osm_way_id':way['id'],'node_ids':way['nodes'],**way['tags']},
                         'geometry':{'type':'LineString','coordinates':np.column_stack([x,y]).tolist()}})
    output={'type':'FeatureCollection','coordinate_frame':frame.metadata(),'source_sha256':sha(raw.read_bytes()),
            'selection_bbox_lonlat':BBOX,'geometry_policy':'Complete source ways touching bbox, not clipped; retain full node reference topology',
            'osm_base':data.get('osm3s',{}).get('timestamp_osm_base'),'features':features}
    out=Path(store)/'processed'/'osm_roads.local.geojson';write_json(out,output)
    return {'file':str(out),'way_count':len(ways),'node_count':len(nodes),'sha256':sha(out.read_bytes())}

def normalize_dem(store=STORE):
    import rasterio
    from rasterio.transform import from_origin
    manifest=json.loads((Path(store)/'raw'/'gsi'/'manifest.json').read_text())
    tiles=manifest['tiles'];xs=sorted({t['x'] for t in tiles});ys=sorted({t['y'] for t in tiles});zoom=manifest['zoom']
    z=np.full((len(ys)*256,len(xs)*256),np.nan,dtype='float32');source=np.zeros(z.shape,dtype='uint8')
    codes={'dem5a_png':1,'dem5b_png':2,'dem_png':3}
    for tile in tiles:
        row=(tile['y']-ys[0])*256;col=(tile['x']-xs[0])*256
        window=z[row:row+256,col:col+256];codes_window=source[row:row+256,col:col+256]
        for layer in tile['layers']:
            if 'file' not in layer:continue
            value=Path(layer['file']).read_bytes()
            if sha(value)!=layer['record']['sha256']:raise ValueError('DEM raw hash mismatch')
            values=decode_dem(value);mask=~np.isfinite(window)&np.isfinite(values)
            window[mask]=values[mask];codes_window[mask]=codes[layer['layer']]
    pixel=2*math.pi*6378137/(2**zoom*256)
    transform=from_origin(xs[0]*256*pixel-math.pi*6378137, math.pi*6378137-ys[0]*256*pixel,pixel,pixel)
    out=Path(store)/'processed'/'dem_gsi_mercator.tif';out.parent.mkdir(parents=True,exist_ok=True)
    with rasterio.open(out,'w',driver='GTiff',width=z.shape[1],height=z.shape[0],count=2,dtype='float32',
                       crs='EPSG:3857',transform=transform,nodata=float('nan'),compress='deflate') as target:
        target.write(z,1);target.write(source.astype('float32'),2)
        target.set_band_description(1,'GSI elevation m; no ellipsoidal conversion; epoch unknown')
        target.set_band_description(2,'source code:0 missing,1 DEM5A,2 DEM5B,3 DEM10B')
    report={'file':str(out),'sha256':sha(out.read_bytes()),'shape':list(z.shape),'valid_pixels':int(np.isfinite(z).sum()),
            'nodata_pixels':int((~np.isfinite(z)).sum()),'min_m':float(np.nanmin(z)),'max_m':float(np.nanmax(z)),
            'source_pixel_counts':{k:int((source==v).sum()) for k,v in codes.items()},'mercator_pixel_size_m':pixel,
            'ground_pixel_size_m_at_36_48':pixel*math.cos(math.radians(36.48)),
            'vertical':manifest['vertical'],'source_manifest_sha256':sha((Path(store)/'raw'/'gsi'/'manifest.json').read_bytes())}
    write_json(Path(store)/'processed'/'dem_report.json',report);return report

class DemSampler:
    """Nearest native GSI pixel, no interpolation/filled gaps, geographic input.

    Terrain heights are not road deck heights (especially bridges/tunnels).
    """
    def __init__(self,path=STORE/'processed'/'dem_gsi_mercator.tif'):
        import rasterio
        from pyproj import Transformer
        self.dataset=rasterio.open(path);self.project=Transformer.from_crs(4326,3857,always_xy=True)
    def sample(self,lon,lat):
        x,y=self.project.transform(lon,lat)
        points=np.column_stack([np.atleast_1d(x),np.atleast_1d(y)])
        result=np.array([a[0] for a in self.dataset.sample(points,indexes=1)],dtype=float)
        return result if np.ndim(lon) else float(result[0])
    def close(self):self.dataset.close()

def audit(store=STORE):
    raw=Path(store)/'raw';records=[]
    for p in sorted(raw.rglob('*.download.json')):
        # Initial acquisition helper's unchanged metadata is retained separately;
        # the canonical payload-qualified sidecar below carries the same hash.
        if p.name=='osm_highways.download.json':continue
        record=json.loads(p.read_text(encoding='utf-8'));payload=p.with_name(p.name.removesuffix('.download.json'))
        valid=payload.is_file() and sha(payload.read_bytes())==record['sha256']
        if not valid:raise ValueError('Raw data corrupt or absent: '+str(payload))
        if 'mlit' in payload.parts:
            land=payload.name.startswith('L03')
            provenance={'family':'MLIT L03-b' if land else 'MLIT N13','edition':2021 if land else 2024,
                'source_crs':'EPSG:6668 / JGD2011 geographic; sourceGeoJSONlonlat',
                'vertical':'Not a terrain elevation source','resolution_accuracy':'nominal100m mesh' if land else '25m horizontal standard deviation; no node-link topology',
                'license':'CC BY4.0 / MLIT government standard terms; attribution and modifications notice',
                'license_url':'https://nlftp.mlit.go.jp/ksj/other/agreement_01.html',
                'source_url':'https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-L03-b-2021.html' if land else 'https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-N13-2024.html'}
        elif payload.name=='osm_highways.json':
            osm=json.loads(payload.read_text(encoding='utf-8'))
            provenance={'family':'OpenStreetMap through Overpass','edition':osm.get('osm3s',{}).get('timestamp_osm_base'),
                'source_crs':'OSM WGS84-like longitude/latitude, not survey epoch calibrated',
                'vertical':'OSM ele tags not adopted as calibrated road elevation',
                'resolution_accuracy':'Heterogeneous volunteer mapping, no universal position accuracy',
                'license':'ODbL1.0; copyright OpenStreetMap contributors; attribution/share-alike obligations for covered database products',
                'license_url':'https://www.openstreetmap.org/copyright','query_sha256':sha((raw/'osm_highways.query.txt').read_bytes())}
        else:
            provenance={'family':'GSI DEM tile','edition':'Downloaded2026-11-20; tile survey epoch unencoded',
                'source_crs':'GSI XYZ tiling; storedEPSG3857; JGD2024horizontalinheritsJGD2011numbers',
                'vertical':'Survey Results2024 service revision2026-03-31; TP/geoid referenced metres, not ellipsoidal',
                'resolution_accuracy':'Layer-specific nominal1/5/10m; actual zoom recorded in filename; .01m encoding not accuracy',
                'license':'PDL1.0 with GSI terms and applicable Survey Act procedures; attribution and modifications notice',
                'license_url':GSI_TERMS,'source_url':'https://maps.gsi.go.jp/development/ichiran.html'}
        records.append({'file':str(payload),**record,'provenance':provenance})
    result={'schema':'nsjt-geodata-audit-1','bbox':BBOX,'records':records,'download_bytes':sum(a['size'] for a in records),
            'source_stage_assets_included':False,'original_stage_runtime_dependency':False}
    write_json(Path(store)/'audit.json',result);return result

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=['acquire','coverage','normalize','audit'])
    parser.add_argument('--store',type=Path,default=STORE);args=parser.parse_args()
    if args.command=='acquire':
        result={'osm':acquire_osm(args.store),'mlit':acquire_mlit(args.store),'dem':acquire_dem(args.store)}
    elif args.command=='coverage':result=acquire_coverage_probes(args.store)
    elif args.command=='normalize':result={'osm':normalize_osm(args.store),'dem':normalize_dem(args.store),'mlit':normalize_mlit(args.store)}
    else:result=audit(args.store)
    print(json.dumps(result,ensure_ascii=True))

if __name__=='__main__':main()
