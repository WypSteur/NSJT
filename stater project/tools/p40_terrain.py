"""Generated-only broad regional terrain, immutable source/road exclusion.

Chunks use invariant boundary vertices and distance-adaptive interiors. Clipped
polygons are constrained triangulated, never filled under protected road lanes.
The serialized mesh is authoritative for all downstream surface sampling.
"""
from __future__ import annotations
import argparse, hashlib, json, math
from pathlib import Path
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point, box, shape, mapping
from shapely.ops import unary_union
from scipy.spatial import Delaunay, cKDTree
from p40_mapping import RegionalMapping, matched_anchors

ROOT=Path(__file__).resolve().parents[1]
DEFAULT={'schema':'nsjt-p40-terrain-config/1','route_buffer_m':1800.,'chunk_size_m':512.,
         'boundary_spacing_m':16.,'near_spacing_m':16.,'middle_spacing_m':32.,'far_spacing_m':64.,
         'near_band_m':80.,'middle_band_m':500.,'reference_relief_factor':.30,
         'boundary_adaptation_m':120.,'source_clearance_m':.08,'seed':4001}
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def jb(x):return (json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()


def _polygons(value):
    if value is None:return []
    if isinstance(value,(str,Path)):value=load(value)
    if value.get('type')=='FeatureCollection':return [shape(f['geometry']) for f in value['features']]
    if value.get('type')=='Feature':return [shape(value['geometry'])]
    return [shape(value)]


def clip_chunk(domain,bounds,spacing,boundary_spacing):
    """Conforming finite chunk; same edge lattice on every neighboring chunk."""
    x0,y0,x1,y1=bounds
    if spacing<=0 or boundary_spacing<=0 or not math.isclose((x1-x0)/boundary_spacing,round((x1-x0)/boundary_spacing)):
        raise ValueError('Chunk boundaries require a common exact lattice')
    edge=np.arange(x0,x1+boundary_spacing*.5,boundary_spacing)
    ey=np.arange(y0,y1+boundary_spacing*.5,boundary_spacing)
    pts=[*( (x,y0) for x in edge),*((x,y1) for x in edge),*((x0,y) for y in ey),*((x1,y) for y in ey)]
    pts.extend((x,y) for x in np.arange(x0+spacing,x1,spacing) for y in np.arange(y0+spacing,y1,spacing))
    p=np.unique(np.asarray(pts,float),axis=0);dt=Delaunay(p);out=[]
    clipped=domain.intersection(box(x0,y0,x1,y1))
    if clipped.is_empty:return out
    for f in dt.simplices:
        poly=Polygon(p[f]).intersection(clipped)
        if poly.is_empty:continue
        geoms=list(poly.geoms) if hasattr(poly,'geoms') else [poly]
        for g in geoms:
            if g.geom_type!='Polygon' or g.area<1e-8:continue
            for t in shapely.constrained_delaunay_triangles(g).geoms:
                xyz=np.asarray(t.exterior.coords)[:3,:2]
                ab=xyz[1]-xyz[0];ac=xyz[2]-xyz[0];signed=ab[0]*ac[1]-ab[1]*ac[0]
                if abs(signed)<1e-8:continue
                if signed<0:xyz=xyz[::-1]
                out.append(xyz)
    return out


def boundary_edges(vertices,triangles):
    e=np.sort(np.concatenate((triangles[:,[0,1]],triangles[:,[1,2]],triangles[:,[2,0]])),axis=1)
    u,n=np.unique(e,axis=0,return_counts=True)
    if np.any(n>2):raise ValueError('Nonmanifold terrain edge')
    return u[n==1]


class SurfaceField:
    def __init__(self,mapping_adapter,dem,landuse,frames,reference_xy,boundary_xyz=None,boundary_segments=None,config=None):
        self.mapping=mapping_adapter;self.dem=dem;self.landuse=landuse;self.config=DEFAULT if config is None else config
        w,r=matched_anchors(frames,reference_xy,65)
        self.road_xy=w;full=np.asarray([f['position'] for f in frames]);s=np.asarray([f['distance_m'] for f in frames])
        self.road_z=np.interp(np.linspace(0,s[-1],65),s,full[:,2])
        self.ref_z=np.asarray(dem(r),float)
        if not np.isfinite(self.ref_z).all():raise ValueError('Reference route DEM gaps')
        self.boundary=np.asarray(boundary_xyz if boundary_xyz is not None else [],float).reshape(-1,3)
        self.segments=np.asarray(boundary_segments if boundary_segments is not None else [],int).reshape(-1,2)
        if len(self.segments):
            a=self.boundary[self.segments[:,0]];b=self.boundary[self.segments[:,1]]
            self.boundary_tree=shapely.STRtree(shapely.linestrings(np.stack((a[:,:2],b[:,:2]),axis=1)))

    def sample(self,xy):
        xy=np.asarray(xy,float);m=self.mapping.sample(xy);raw=np.asarray(self.dem(m['source_xy']),float)
        # Smooth global anchor blend: no nearest-road switch or strip folding.
        d2=np.sum((xy[:,None,:]-self.road_xy[None,:,:])**2,axis=2)
        weights=np.exp(-np.minimum(d2,4e8)/(2*550.**2))+1e-14;weights/=weights.sum(axis=1)[:,None]
        design_base=weights@self.road_z;ref_base=weights@self.ref_z
        z=design_base+self.config['reference_relief_factor']*(raw-ref_base)
        boundary_distance=np.full(len(xy),np.inf)
        if len(self.segments):
            # Exact nearest geometry, never nearest segment midpoint: long
            # mountain edges can have remote midpoints and still touch query.
            pairs=self.boundary_tree.query_nearest(shapely.points(xy),all_matches=False)
            ix=np.empty(len(xy),int);ix[pairs[0]]=pairs[1]
            seg=self.segments[ix];a=self.boundary[seg[:,0]];b=self.boundary[seg[:,1]];d=b-a
            t=np.clip(np.sum((xy-a[:,:2])*d[:,:2],axis=1)/np.maximum(np.sum(d[:,:2]**2,axis=1),1e-20),0,1)
            foot=a+t[:,None]*d;boundary_distance=np.linalg.norm(xy-foot[:,:2],axis=1);bz=foot[:,2]
            blend=np.clip(boundary_distance/self.config['boundary_adaptation_m'],0,1);blend=blend*blend*(3-2*blend)
            z=bz*(1-blend)+z*blend
        return {'z':z,'dem_height':raw,'landuse_code':np.asarray(self.landuse(m['source_xy']),int),
                **m,'boundary_distance_m':boundary_distance}


def generate(output,config,context):
    output=Path(output)
    if output.exists():raise ValueError('Fresh versioned terrain output required')
    c=dict(DEFAULT);c.update(config)
    if c['schema']!='nsjt-p40-terrain-config/1':raise ValueError('Versioned terrain config required')
    candidate_path=Path(context['candidate_path']);candidate=load(candidate_path)
    if candidate['id']!='haruna_akagi_3_7500_3301':raise ValueError('Frozen selected route required')
    routes_path=Path(context.get('reference_routes_path',ROOT/'reports/p32_routes01/final02/real_routes.json'))
    routes=load(routes_path);ref=next(r for r in routes['routes'] if r['id']==candidate['reference_route'])['local_xy_m']
    frames=candidate['frames'];route=LineString([f['position'][:2] for f in frames])
    landscape_path=Path(context.get('landscape_path',r'D:\NotSoJapanToge_Geodata\p33\landscape03\terrain_geometry.npz'))
    if landscape_path.is_dir():landscape_path=landscape_path/'terrain_geometry.npz'
    a=np.load(landscape_path);lv=a['vertices'];lt=a['triangles'];foundation=unary_union(shapely.polygons(lv[lt,:2]))
    pgeo=load(context['protected_geojson'])
    source_ground=unary_union([shape(f['geometry']) for f in pgeo['features'] if f.get('properties',{}).get('role')=='source_ground'])
    cross=np.asarray([f['cross_section']for f in frames],float)
    lane=Polygon(np.r_[cross[:,0,:2],cross[::-1,-1,:2]])
    # Context's protected_exclusions contains source ground only. The explicit
    # actual road lane is mandatory even when that convenience field exists.
    protected=unary_union([source_ground,lane,*([shape(context['protected_exclusions'])]if context.get('protected_exclusions') else [])])
    # Every actual source polygon is excluded, not a guessed stage-wide AABB.
    exclusions=unary_union([protected.buffer(c['source_clearance_m']),foundation])
    coverage=route.buffer(c['route_buffer_m'],quad_segs=16)
    if context.get('coverage_geojson'):coverage=unary_union([coverage,*_polygons(context['coverage_geojson'])])
    domain=coverage.difference(exclusions)
    if domain.is_empty or not domain.is_valid:raise ValueError('Invalid regional coverage/exclusion')
    size=c['chunk_size_m'];bb=np.asarray(domain.bounds).reshape(2,2);bounds=np.array([np.floor(bb[0]/size)*size,np.ceil(bb[1]/size)*size])
    w,r=matched_anchors(frames,ref,33);adapter=RegionalMapping(w,r,bounds+np.array([[-1,-1],[1,1]]))
    boundary_v=lv;boundary_s=boundary_edges(lv,lt)
    boundary_file=context.get('boundaries_npz',context.get('boundary_npz'))
    source_segments_selected=0
    if boundary_file:
        q=np.load(boundary_file)
        if 'boundary_world_xyz' in q:
            seg=q['boundary_world_xyz'];lines=shapely.linestrings(seg[:,:,:2])
            # Clip complete source segments against the actual exterior. A
            # midpoint filter loses long segments with partially exposed ends.
            portions=shapely.intersection(lines,source_ground.boundary.buffer(.001))
            exposed=[]
            for original,g in zip(seg,portions):
                if g.is_empty:continue
                pieces=list(g.geoms)if hasattr(g,'geoms')else[g]
                d=original[1]-original[0];denom=np.dot(d[:2],d[:2])
                if denom<1e-12:continue
                for piece in pieces:
                    if piece.geom_type!='LineString' or piece.length<1e-5:continue
                    ends=np.asarray(piece.coords)[[0,-1],:2]
                    param=np.clip((ends-original[0,:2])@d[:2]/denom,0,1)
                    exposed.append(original[0]+param[:,None]*d)
            sv=np.asarray(exposed).reshape(-1,3);ss=np.arange(len(sv)).reshape(-1,2)
        else:sv=q['vertices'];ss=q['segments']
        source_segments_selected=len(ss)
        boundary_s=np.r_[boundary_s,ss+len(boundary_v)];boundary_v=np.r_[boundary_v,sv]
    from p32_geo_frame import GeoFrame
    from p32_geodata import DemSampler
    import rasterio
    gf=GeoFrame(*routes['frame']['origin_lonlat']);dem_path=Path(context.get('dem_path',r'D:\NotSoJapanToge_Geodata\p32\processed\dem_gsi_mercator.tif'))
    land_path=Path(context.get('landuse_path',r'D:\NotSoJapanToge_Geodata\p32\processed\mlit_landuse_2021.tif'))
    if sha(dem_path)!=routes['dem_sha256'] or sha(land_path)!=routes['landuse_sha256']:raise ValueError('Retained geographic data hash mismatch')
    dem=DemSampler(dem_path);land=rasterio.open(land_path)
    def h(xy):return dem.sample(*gf.to_geographic(xy[:,0],xy[:,1]))
    def l(xy):return np.asarray([v[0] for v in land.sample(zip(*gf.to_geographic(xy[:,0],xy[:,1])),indexes=1)],int)
    field=SurfaceField(adapter,h,l,frames,ref,boundary_v,boundary_s,c)
    vertices=[];triangles=[];chunks=[];lookup={}
    for ix in range(int(bounds[0,0]/size),int(bounds[1,0]/size)):
        for iy in range(int(bounds[0,1]/size),int(bounds[1,1]/size)):
            cell=box(ix*size,iy*size,(ix+1)*size,(iy+1)*size)
            if not cell.intersects(domain):continue
            distance=cell.distance(route);spacing=c['near_spacing_m'] if distance<c['near_band_m'] else c['middle_spacing_m'] if distance<c['middle_band_m'] else c['far_spacing_m']
            faces=clip_chunk(domain,cell.bounds,spacing,c['boundary_spacing_m']);start=len(triangles)
            for face in faces:
                ids=[]
                for xy in face:
                    key=tuple(np.round(xy,7))
                    if key not in lookup:lookup[key]=len(vertices);vertices.append(key)
                    ids.append(lookup[key])
                triangles.append(ids)
            if len(triangles)>start:chunks.append({'id':f'p40_terrain_{ix}_{iy}','bounds_xy':list(cell.bounds),'spacing_m':spacing,'distance_from_road_m':float(distance),'triangle_range':[start,len(triangles)],'collisionType':'Visible Mesh Final' if distance<c['middle_band_m'] else 'None','collision_status':'Proposed generated-only off-road ground outside protected lane; independent source clearance and native contact required'})
    xy=np.asarray(vertices,float);t=np.asarray(triangles,int);samples=[]
    try:
        for lo in range(0,len(xy),10000):samples.append(field.sample(xy[lo:lo+10000]))
    finally:dem.close();land.close()
    combine=lambda key:np.concatenate([v[key] for v in samples])
    z=combine('z');raw=combine('dem_height');valid=np.isfinite(z)
    if not valid.all():raise ValueError(f'Regional DEM coverage missing at {(~valid).sum()} vertices; no zero-height fallback')
    v=np.c_[xy,z];source=combine('source_xy');lon,lat=gf.to_geographic(source[:,0],source[:,1])
    edge=boundary_edges(v,t)
    delta=z-raw
    report={'schema':'nsjt-p40-regional-terrain/1','candidate':candidate['id'],'classification':'Generated gameplay relief from real regional mapping; not original terrain or measured geodetic heights',
            'config':c,'vertices':len(v),'triangles':len(t),'chunks':chunks,'coverage_area_m2':float(domain.area),'bounds_world_xyz':[v.min(0).tolist(),v.max(0).tolist()],
            'maximum_distance_from_road_m':max(Point(p).distance(route) for p in xy[::max(1,len(xy)//1000)]),'mapping':adapter.report(),
            'source_boundary_policy':'Actual supplied boundary segments fit without changing source vertices; protected XY footprints excluded; final triangle/source clearance separately required',
            'source_boundary_segments_selected':source_segments_selected,
            'foundation_policy':'Frozen landscape03 retained separately, exact footprint excluded and exposed boundary used as height constraint',
            'generated_height_minus_real_DEM_m':[float(delta.min()),float(delta.max())],
            'collision_policy':'Near/intermediate chunks Visible Mesh Final outside protected lane/frozen shoulder/source polygons; distant chunks None. No generic surface below road; native off-road contact unverified',
            'lod_policy':'Single active mixed-resolution conforming mesh; invariant16m chunkedge lattice, no runtime overlapping LOD levels',
            'interpolation_error_policy':'Mesh planar interpolation authoritative; independent midpoint DEM/design error assessment required',
            'runtime_ready':False,'native_visual_contact':'Unknown','remaining_gates':['independent_protected_geometry_clearance','native_rendering','source_boundary_seam_error','driver_view_horizon_coverage'],
            'provenance':{'candidate':{'path':str(candidate_path),'sha256':sha(candidate_path)},'reference_routes':{'path':str(routes_path),'sha256':sha(routes_path)},'frozen_landscape':{'path':str(landscape_path),'sha256':sha(landscape_path)},'dem':{'path':str(dem_path),'sha256':sha(dem_path)},'landuse':{'path':str(land_path),'sha256':sha(land_path)},'generator_sha256':sha(__file__),'mapping_generator_sha256':sha(Path(__file__).with_name('p40_mapping.py'))}}
    output.mkdir(parents=True)
    np.savez_compressed(output/'regional_geometry.npz',vertices=v,triangles=t,source_xy=source,dem_height=raw,landuse=combine('landuse_code'),confidence=combine('confidence'),source_lonlat=np.c_[lon,lat],boundary_edges=edge)
    np.savez_compressed(output/'mapping.npz',world=adapter.world,source=adapter.source,simplices=adapter.triangulation.simplices)
    (output/'manifest.json').write_bytes(jb(report));(output/'domain.geojson').write_bytes(jb(mapping(domain)));(output/'exclusions.geojson').write_bytes(jb(mapping(exclusions)))
    return report


class TerrainSampler:
    """Barycentric queries against serialized triangles; never fills mesh holes."""
    def __init__(self,output):
        self.output=Path(output);a=np.load(self.output/'regional_geometry.npz');self.v=a['vertices'];self.t=a['triangles'];self.land=a['landuse'];self.lonlat=a['source_lonlat']
        self.coverage=shape(load(self.output/'domain.geojson'));self.polys=shapely.polygons(self.v[self.t,:2]);self.tree=shapely.STRtree(self.polys)
    def sample(self,xy):
        xy=np.asarray(xy,float);n=len(xy);z=np.full(n,np.nan);normal=np.full((n,3),np.nan);land=np.zeros(n,int);ll=np.full((n,2),np.nan)
        pairs=self.tree.query(shapely.points(xy),predicate='intersects')
        if pairs.size:
            queries,ids=pairs;_,first=np.unique(queries,return_index=True);queries=queries[first];ids=ids[first];verts=self.v[self.t[ids]]
            mat=np.stack((verts[:,1,:2]-verts[:,0,:2],verts[:,2,:2]-verts[:,0,:2]),axis=2);uv=np.linalg.solve(mat,(xy[queries]-verts[:,0,:2])[...,None])[...,0];weights=np.c_[1-uv.sum(1),uv]
            z[queries]=np.sum(weights*verts[:,:,2],axis=1);nn=np.cross(verts[:,1]-verts[:,0],verts[:,2]-verts[:,0]);nn/=np.linalg.norm(nn,axis=1)[:,None];normal[queries]=nn
            land[queries]=self.land[self.t[ids,np.argmax(weights,axis=1)]];ll[queries]=np.einsum('ni,nij->nj',weights,self.lonlat[self.t[ids]])
        return {'z':z,'normal':normal,'slope_degrees':np.degrees(np.arccos(np.clip(normal[:,2],-1,1))),'landuse_code':land,'source_lonlat':ll,'valid':np.isfinite(z)}
    def __call__(self,x,y=None):return self.sample(np.asarray(x,float) if y is None else np.column_stack((x,y)))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--context',type=Path,required=True);p.add_argument('--config',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    print(json.dumps(generate(args.output,{} if args.config is None else load(args.config),load(args.context))))
