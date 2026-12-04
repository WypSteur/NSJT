"""Bounded real OSM itinerary graph and generated-territory compression.

No game operations or source-stage mutation. OSM node identity, direction and
layer are retained; geometric road crossings never create invented junctions.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
import networkx as nx
import numpy as np

SCHEMA = 'nsjt-p32-routes-1'
DRIVABLE = {'primary','secondary','tertiary','unclassified','residential','living_street','service',
            'primary_link','secondary_link','tertiary_link'}
CLASS_COST = {'primary':1.4,'secondary':1.08,'tertiary':1.,'unclassified':1.1,
              'residential':1.65,'living_street':2.2,'service':3.,'primary_link':1.7,
              'secondary_link':1.4,'tertiary_link':1.3}
PROFILE = {'id':'rural_two_lane_proposal_1','width_m':6.5,'max_grade':0.08,
           'min_horizontal_radius_m':45.,'min_vertical_radius_m':500.,
           'sample_spacing_m':10.,'banking_limit':0.04,
           'status':'Proposed engineering screening settings; not Japanese legal design standard or vehicle safety guarantee',
           'source_endpoint_grade_exception':'Original stage geometry remains immutable; separate source-matching seam transition required'}


def canonical(v):
    return (json.dumps(v,sort_keys=True,indent=2,ensure_ascii=False,allow_nan=False)+'\n').encode('utf-8')


def write_json(p,v):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);b=canonical(v)
    if p.exists() and p.read_bytes()!=b:raise ValueError('Refuse overwrite differing route evidence: '+str(p))
    if not p.exists():p.write_bytes(b)


def haversine(a,b):
    lon1,lat1,lon2,lat2=map(math.radians,[*a,*b]);dlat=lat2-lat1;dlon=lon2-lon1
    q=math.sin(dlat/2)**2+math.cos(lat1)*math.cos(lat2)*math.sin(dlon/2)**2
    return 6371008.8*2*math.atan2(math.sqrt(q),math.sqrt(max(0,1-q)))


def access_allowed(tags):
    """Conservative car-access order. Destination/private/unknown restrictions excluded.

    Conditional restrictions cannot be evaluated without date/time; retain as
    unsupported and reject from routable graph rather than silently allow.
    """
    if tags.get('highway') not in DRIVABLE or tags.get('area')=='yes':return False
    if tags.get('construction') or tags.get('proposed'):return False
    if any(k in tags for k in ('access:conditional','vehicle:conditional','motor_vehicle:conditional','motorcar:conditional')):return False
    access=next((tags[k] for k in ('motorcar','motor_vehicle','vehicle','access') if k in tags),'yes')
    return access in ('yes','permissive','designated','official')


def build_graph(payload):
    elements=payload.get('elements',[])
    if payload.get('remark'):raise ValueError('Incomplete Overpass response: '+str(payload['remark']))
    nodes={int(x['id']):x for x in elements if x.get('type')=='node'}
    graph=nx.MultiDiGraph();rejected=Counter();incomplete=[]
    for way in sorted((x for x in elements if x.get('type')=='way'),key=lambda x:x['id']):
        tags=way.get('tags',{})
        if not access_allowed(tags):rejected['nonroutable_or_restricted_way']+=1;continue
        refs=way.get('nodes',[])
        if not refs or any(n not in nodes for n in refs):incomplete.append(way['id']);continue
        oneway=tags.get('oneway','yes' if tags.get('junction')=='roundabout' else 'no')
        if oneway not in ('yes','1','true','-1','no','0','false'):rejected['unsupported_oneway']+=1;continue
        for i,(a,b) in enumerate(zip(refs,refs[1:])):
            aa,bb=nodes[a],nodes[b];length=haversine((aa['lon'],aa['lat']),(bb['lon'],bb['lat']))
            if a==b or length<=.001:continue
            for nid in (a,b):
                q=nodes[nid];graph.add_node(nid,lon=float(q['lon']),lat=float(q['lat']),tags=q.get('tags',{}))
            orientations=[(a,b,1),(b,a,-1)] if oneway in ('no','0','false') else [(b,a,-1)] if oneway=='-1' else [(a,b,1)]
            for u,v,direction in orientations:
                edge_id=f"way/{way['id']}/segment/{i}/{direction}"
                graph.add_edge(u,v,key=edge_id,id=edge_id,way_id=way['id'],segment_index=i,
                               direction=direction,length_m=length,tags=dict(tags),
                               layer=tags.get('layer','0'),bridge=tags.get('bridge'),tunnel=tags.get('tunnel'))
    if incomplete:raise ValueError('Missing referenced OSM nodes for routable ways: '+str(incomplete[:20]))
    graph.graph.update(rejected=dict(rejected),schema=SCHEMA,turn_restrictions='Unknown: relation turn restrictions not modeled',
                       topology='Exact shared OSM node IDs only; no geometric crossing snap',source_timestamp=payload.get('osm3s',{}).get('timestamp_osm_base'))
    return graph


def nearest_node(graph,lonlat,max_distance_m=1500):
    if not graph:raise ValueError('Empty drivable graph')
    distance,nid=min((haversine(lonlat,(d['lon'],d['lat'])),n) for n,d in graph.nodes(data=True))
    if distance>max_distance_m:raise ValueError(f'Access anchor farther than {max_distance_m} m from routable graph: {distance}')
    return nid,float(distance)


def route_edges(graph,path,prior_usage=None,diversity_weight=0.,class_weight=1.):
    edges=[]
    for u,v in zip(path,path[1:]):
        choices=[]
        for key,e in graph[u][v].items():
            base=1+class_weight*(CLASS_COST[e['tags']['highway']]-1)
            reuse=(prior_usage or {}).get((e['way_id'],e['segment_index']),0)
            choices.append((e['length_m']*(base+diversity_weight*reuse),key,e))
        edges.append(min(choices,key=lambda t:(t[0],t[1]))[2])
    return edges


def shortest_route(graph,start,end,usage=None,diversity_weight=0.,class_weight=1.):
    simple=nx.DiGraph()
    for u,v,key,e in graph.edges(keys=True,data=True):
        factor=1+class_weight*(CLASS_COST[e['tags']['highway']]-1)
        cost=e['length_m']*(factor+diversity_weight*(usage or {}).get((e['way_id'],e['segment_index']),0))
        old=simple.get_edge_data(u,v)
        if old is None or (cost,key)<(old['weight'],old['edge_key']):simple.add_edge(u,v,weight=cost,edge_key=key)
    try:path=nx.shortest_path(simple,start,end,weight='weight',method='dijkstra')
    except (nx.NetworkXNoPath,nx.NodeNotFound) as exc:raise ValueError('No connected allowed-car itinerary') from exc
    if len(path)<2:raise ValueError('Access anchors collapse to same graph node')
    return path,route_edges(graph,path,usage,diversity_weight,class_weight)


def undirected_signature(edges):return {(e['way_id'],e['segment_index']) for e in edges}


def overlap_length(edges,other):
    signature=undirected_signature(other)
    return sum(e['length_m'] for e in edges if (e['way_id'],e['segment_index']) in signature)/sum(e['length_m'] for e in edges)


def discover(graph,start,end,count=3,max_length_ratio=2.,max_shared_fraction=.78):
    """Actual graph diversity; refuse three cosmetic variants.

    Every additional candidate penalizes entire previously used physical segments.
    It must differ in >=22% of route length and stay within declared detour bound.
    No geometric straight-line edge or summit waypoint is inserted.
    """
    first=shortest_route(graph,start,end);reference_length=sum(e['length_m'] for e in first[1]);selected=[first];usage=Counter(undirected_signature(first[1]))
    for _ in range(1,count):
        best=None
        for penalty in (1.,2.,4.,8.,16.):
            path,edges=shortest_route(graph,start,end,usage,penalty,1.)
            length=sum(e['length_m'] for e in edges)
            overlaps=[overlap_length(edges,old[1]) for old in selected]
            if length<=reference_length*max_length_ratio and max(overlaps)<=max_shared_fraction:
                best=(path,edges);break
        if best is None:break
        selected.append(best);usage.update(undirected_signature(best[1]))
    if len(selected)<count:raise ValueError(f'Only {len(selected)} materially distinct connected itineraries; require {count}')
    return selected


def resample_xy(points,spacing=25.):
    p=np.asarray(points,float)
    if p.ndim!=2 or p.shape[1]!=2 or len(p)<2 or not np.isfinite(p).all():raise ValueError('Finite XY polyline required')
    ds=np.linalg.norm(np.diff(p,axis=0),axis=1)
    keep=np.r_[True,ds>1e-6];p=p[keep]
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    if len(p)<2:raise ValueError('Degenerate itinerary')
    sample=np.r_[np.arange(0,s[-1],spacing),s[-1]]
    return sample,np.column_stack([np.interp(sample,s,p[:,i]) for i in range(2)])


def geometric_metrics(points,z=None):
    """Sampled centerline evidence, not road-surface or native feasibility."""
    p=np.asarray(points,float);ds=np.linalg.norm(np.diff(p,axis=0),axis=1)
    if len(p)<3 or np.any(ds<=0):raise ValueError('At least three noncoincident XY samples required')
    a=np.linalg.norm(p[1:-1]-p[:-2],axis=1);b=np.linalg.norm(p[2:]-p[1:-1],axis=1);c=np.linalg.norm(p[2:]-p[:-2],axis=1)
    u=p[1:-1]-p[:-2];v=p[2:]-p[1:-1];cross=np.abs(u[:,0]*v[:,1]-u[:,1]*v[:,0]);curvature=2*cross/np.maximum(a*b*c,1e-12)
    out={'horizontal_length_m':float(ds.sum()),'sample_count':len(p),'max_sampled_horizontal_curvature_per_m':float(curvature.max()),
         'min_sampled_curve_radius_m':None if curvature.max()<1e-10 else float(1/curvature.max()),
         'curvature_quantiles_per_m':dict(zip(('p50','p90','p95','p99'),map(float,np.quantile(curvature,[.5,.9,.95,.99])))),
         'ascent_m':None,'descent_m':None,'max_abs_sampled_grade':None,'grade_quantiles_abs':None,'elevation_coverage_fraction':0.}
    if z is not None:
        z=np.array([np.nan if v is None else v for v in z],float)
        valid=np.isfinite(z);out['elevation_coverage_fraction']=float(valid.mean())
        if valid.all():
            dz=np.diff(z);grade=dz/ds;out.update(ascent_m=float(np.maximum(dz,0).sum()),descent_m=float(np.maximum(-dz,0).sum()),
                min_elevation_m=float(z.min()),max_elevation_m=float(z.max()),max_abs_sampled_grade=float(np.abs(grade).max()),
                grade_quantiles_abs=dict(zip(('p50','p90','p95','p99'),map(float,np.quantile(np.abs(grade),[.5,.9,.95,.99])))))
    return out


def compress_generated(points,dem_z,start_z,end_z,factor,profile=PROFILE):
    """Compress only generated corridor XY; real DEM relief relative to endpoint trend.

    Source stage endpoint heights stay exactly supplied. This produces design
    elevations, explicitly NOT geodetic/source-stage measured altitudes. Does
    not claim endpoint heading, exact seams, protected terrain or collision fit.
    """
    p=np.asarray(points,float);z=np.array(dem_z,float)
    if not 0<factor<=1 or len(z)!=len(p) or not np.isfinite(z).all():raise ValueError('Complete DEM and factor (0,1] required')
    if not np.isfinite([start_z,end_z]).all():raise ValueError('Original source endpoint Z values required')
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];t=s/s[-1]
    q=p[0]+(p-p[0])*factor
    design_z=start_z+(end_z-start_z)*t+(z-((1-t)*z[0]+t*z[-1]))
    metrics=geometric_metrics(q,design_z);violations=[]
    if metrics['max_abs_sampled_grade']>profile['max_grade']:violations.append('sampled_grade')
    if metrics['min_sampled_curve_radius_m'] is not None and metrics['min_sampled_curve_radius_m']<profile['min_horizontal_radius_m']:violations.append('sampled_horizontal_curvature')
    return {'schema':SCHEMA,'factor_xy':factor,'source_stage_z_unchanged':True,'source_stage_scale':1,
            'generated_xyz_m':np.column_stack([q,design_z]).tolist(),'metrics':metrics,'profile':profile,
            'feasibility':'Rejected by screening' if violations else 'Partial centerline screen only',
            'violations':violations,'unknown':['Source-seam frames and exact boundary fit','TerrainBlock yaw compatibility','Swept-road collision clearance','Bridge deck heights','Vertical curves','Full-width road/terrain geometry'],
            'vertical_provenance':'Generated design: unchanged source endpoint Z plus GSI relative-relief residual; not real absolute ground elevation'}


def route_record(graph,path,edges,route_id,project,sample_dem=None):
    lonlat=[[graph.nodes[n]['lon'],graph.nodes[n]['lat']] for n in path]
    xy=np.array([project(*p) for p in lonlat]);s,samples=resample_xy(xy,25.)
    heights=[None]*len(samples) if sample_dem is None else [sample_dem(*p) for p in samples]
    metrics=geometric_metrics(samples,heights)
    classes=[]
    for e in edges:
        h=e['tags']['highway']
        if classes and classes[-1]['class']==h:classes[-1]['length_m']+=e['length_m']
        else:classes.append({'class':h,'length_m':e['length_m']})
    class_lengths=Counter()
    for e in edges:class_lengths[e['tags']['highway']]+=e['length_m']
    return {'id':route_id,'schema':SCHEMA,'status':'Verified exact OSM graph connectivity; road drivability/legal routing remains unverified',
            'osm_node_ids':path,'osm_edges':edges,'lonlat':lonlat,'projected_xy_m':xy.tolist(),
            'sample_distance_m':s.tolist(),'sample_projected_xy_m':samples.tolist(),'sample_ground_elevation_m':heights,
            'metrics':metrics,'osm_geodesic_length_m':sum(e['length_m'] for e in edges),'road_class_sequence':classes,'road_class_lengths_m':dict(class_lengths),
            'bridge_way_ids':sorted({e['way_id'] for e in edges if e['bridge'] and e['bridge']!='no'}),
            'tunnel_way_ids':sorted({e['way_id'] for e in edges if e['tunnel'] and e['tunnel']!='no'}),
            'landuse_proportions':None,'water_crossings':None,
            'unknown':['Road width/lane count where OSM untagged','DEM surface is not bridge/tunnel road elevation','Intersection turn restrictions','Landuse and water-crossing overlay pending actual context data'],
            'curvature_caution':'25m resampled OSM polyline Menger curvature; cornered centerline, not engineered road radius',
            'grade_caution':'GSI ground samples at 25m; raster noise/bridges/tunnels may overstate actual road grade'}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=['graph','discover']);parser.add_argument('--osm',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--start',type=float,nargs=2,metavar=('LON','LAT'));parser.add_argument('--end',type=float,nargs=2,metavar=('LON','LAT'))
    args=parser.parse_args();payload=json.loads(args.osm.read_text(encoding='utf-8'));graph=build_graph(payload)
    if args.command=='graph':
        write_json(args.output,{'schema':SCHEMA,'nodes':graph.number_of_nodes(),'directed_edges':graph.number_of_edges(),'weak_components':nx.number_weakly_connected_components(graph),'metadata':graph.graph});return
    if args.start is None or args.end is None:parser.error('discover requires --start lon lat and --end lon lat')
    # Import PROJ only for true data processing; never use approximate substitute.
    from pyproj import Transformer
    project=Transformer.from_crs('EPSG:4326','EPSG:6677',always_xy=True).transform
    start,sd=nearest_node(graph,args.start);end,ed=nearest_node(graph,args.end)
    routes=discover(graph,start,end)
    records=[route_record(graph,p,e,f'haruna_akagi_{i+1}',project) for i,(p,e) in enumerate(routes)]
    write_json(args.output,{'schema':SCHEMA,'source_osm_sha256':hashlib.sha256(args.osm.read_bytes()).hexdigest(),
               'frame':{'crs':'EPSG:6677','axis':'Easting,Northing metres via always_xy=True','vertical':'Unknown until GSI samples'},
               'access_anchors':{'start_lonlat':args.start,'end_lonlat':args.end,'start_osm_node':start,'end_osm_node':end,'snap_distances_m':[sd,ed]},
               'routes':records,'overlap_fraction':[[overlap_length(a[1],b[1]) for b in routes] for a in routes],'metadata':graph.graph})





def select_rural_partial(route, min_length_m=500., profile=PROFILE):
    """Longest contiguous measured, nonbridge/tunnel rural subcorridor.

    This is a partial generation input, never substitutes for failed full route
    validation. Uses raw25mDEM grades and Menger curvature; no hidden smoothing.
    """
    p=np.asarray(route['sample_local_xy_m'],float)
    z=np.array([np.nan if a is None else a for a in route['sample_ground_elevation_m']],float)
    s=np.asarray(route['sample_distance_m']);ds=np.diff(s)
    chord_ds=np.linalg.norm(np.diff(p,axis=0),axis=1)
    good=np.isfinite(z[:-1])&np.isfinite(z[1:])&(np.abs(np.diff(z)/chord_ds)<=profile['max_grade'])
    a=p[1:-1]-p[:-2];b=p[2:]-p[1:-1];c=p[2:]-p[:-2]
    k=2*np.abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])/np.maximum(np.linalg.norm(a,axis=1)*np.linalg.norm(b,axis=1)*np.linalg.norm(c,axis=1),1e-12)
    bad=k>1/profile['min_horizontal_radius_m'];good[:-1]&=~bad;good[1:]&=~bad
    # Map physical source edges onto projected route arc without geometric snap.
    orig=np.asarray(route['local_xy_m']);edge_s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(orig,axis=0),axis=1))]
    for i,e in enumerate(route['osm_edges']):
        tags=e['tags'];allowed=tags['highway'] in {'secondary','tertiary','unclassified'} and tags.get('bridge','no')=='no' and tags.get('tunnel','no')=='no'
        if not allowed:good[(s[:-1]<edge_s[i+1])&(s[1:]>edge_s[i])]=False
    runs=[];start=None
    for i,v in enumerate(np.r_[good,False]):
        if v and start is None:start=i
        if not v and start is not None:
            end=i;length=float(s[end]-s[start])
            if length>=min_length_m:runs.append((length,start,end))
            start=None
    if not runs:return None
    length,start,end=max(runs,key=lambda a:(a[0],-a[1]));pts=p[start:end+1];heights=z[start:end+1]
    return {'schema':SCHEMA,'id':route['id']+'_rural_partial','parent_route':route['id'],
            'status':'Partial technical generator input only; no source-stage junctions',
            'sample_index_range':[start,end],'source_route_distance_range_m':[float(s[start]),float(s[end])],
            'local_xyz_m':np.column_stack([pts,heights]).tolist(),'metrics':geometric_metrics(pts,heights),'profile':profile,
            'selection':'Longest contiguous tertiary/secondary/unclassified run, untagged bridge/tunnel=false, rawDEM grade<=8%, sampled radius>=45m; no smoothing',
            'unknown':['Road swept-width fit and full-width grade','DEM road deck uncertainty','Undocumented bridges/tunnels','Road/terrain/forest collision clearance','Native import/contact']}


def preview_routes(bundle, output_dir):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    output_dir=Path(output_dir);output_dir.mkdir(parents=True,exist_ok=True)
    fig,axs=plt.subplots(1,2,figsize=(14,7));colors=['#b44338','#286aa0','#3c873e']
    for r,color in zip(bundle['routes'],colors):
        p=np.asarray(r['local_xy_m']);z=np.array([np.nan if v is None else v for v in r['sample_ground_elevation_m']]);s=np.asarray(r['sample_distance_m'])
        axs[0].plot(p[:,0]/1000,p[:,1]/1000,color=color,lw=1.6,label=f"{r['id']}: {r['osm_geodesic_length_m']/1000:.2f} km")
        axs[1].plot(s/1000,z,color=color,label=r['id'])
    p=np.array(bundle['routes'][0]['local_xy_m']);axs[0].scatter(p[[0,-1],0]/1000,p[[0,-1],1]/1000,color='black',s=30)
    axs[0].set_aspect('equal');axs[0].set_xlabel('Local true-east-at-origin (km)');axs[0].set_ylabel('Local north-at-origin (km)');axs[0].set_title('Three exact connected OSM itineraries; no basemap imagery');axs[0].legend(fontsize=8);axs[0].grid(alpha=.2)
    axs[1].set_xlabel('Road-chainage (km)');axs[1].set_ylabel('GSI ground elevation (m; not bridge deck)');axs[1].set_title('Ground samples; source-stage Z has independent origin');axs[1].grid(alpha=.2);axs[1].legend(fontsize=8)
    fig.tight_layout();fig.savefig(output_dir/'real_routes_and_profiles.png',dpi=160);plt.close(fig)


def enrich_routes(projected_bundle, output_dir, dem_path, landuse_path=None):
    """Consume exact discovered paths and real DEM, export true-EN generator API."""
    from p32_geo_frame import GeoFrame
    from p32_geodata import DemSampler
    frame=GeoFrame();dem=DemSampler(dem_path);bundle=json.loads(json.dumps(projected_bundle));partials=[]
    try:
        for r in bundle['routes']:
            r['local_xy_m']=[list(map(float,frame.to_local(*v))) for v in r['lonlat']]
            s,p=resample_xy(r['local_xy_m'],25.);lon,lat=frame.to_geographic(p[:,0],p[:,1]);z=dem.sample(lon,lat)
            heights=[None if not np.isfinite(v) else float(v) for v in z]
            r.update(sample_distance_m=s.tolist(),sample_local_xy_m=p.tolist(),sample_lonlat=np.column_stack([lon,lat]).tolist(),sample_ground_elevation_m=heights,metrics=geometric_metrics(p,heights))
            u=p[1:-1]-p[:-2];v=p[2:]-p[1:-1];chord=p[2:]-p[:-2]
            curve=2*np.abs(u[:,0]*v[:,1]-u[:,1]*v[:,0])/np.maximum(np.linalg.norm(u,axis=1)*np.linalg.norm(v,axis=1)*np.linalg.norm(chord,axis=1),1e-12)
            r['sample_curvature_per_m']=[None,*curve.tolist(),None]
            r['segment_ground_grade']=[None if not np.isfinite(v) else float(v) for v in np.diff(z)/np.diff(s)]
            d=np.array(r['local_xy_m'][-1])-np.array(r['local_xy_m'][0]);r['geographic_general_heading_deg_east_of_north']=float(np.degrees(np.arctan2(d[0],d[1])))
            r['full_route_rural_profile_screen']={'status':'Rejected as direct engineered centerline' if (r['metrics']['min_sampled_curve_radius_m'] or float('inf'))<PROFILE['min_horizontal_radius_m'] or (r['metrics']['max_abs_sampled_grade'] or float('inf'))>PROFILE['max_grade'] else 'Centerline screen only',
                'native_collision':'Unknown','road_width':'Unknown except source OSM tags','clearance':'Unknown','vertical_curvature':'Unknown'}
            partial=select_rural_partial(r)
            if partial:partials.append(partial)
    finally:dem.close()
    bundle['frame']=frame.metadata();bundle['dem_sha256']=hashlib.sha256(Path(dem_path).read_bytes()).hexdigest()
    bundle['profile']=PROFILE;bundle['partial_candidates']=partials
    if landuse_path is not None:
        import rasterio
        classes={100:'rice_field',200:'other_agriculture',500:'forest',600:'barren',700:'built_up',901:'road',902:'rail',1000:'other_land',1100:'river_or_lake',1600:'golf'}
        with rasterio.open(landuse_path) as dataset:
            for r in bundle['routes']:
                codes=[int(v[0]) for v in dataset.sample(r['sample_lonlat'],indexes=1)]
                counts=Counter(codes);r['sample_landuse_codes']=codes
                r['landuse_proportions']={classes.get(code,'unknown_'+str(code)):count/len(codes) for code,count in sorted(counts.items())}
                r['landuse_caution']='2021 MLIT nominal100m zoning at25m road samples; proportions spatially correlated, not property/vegetation survey'
                r['rural_zoning_fraction']=sum(r['landuse_proportions'].get(k,0.) for k in ('rice_field','other_agriculture','forest'))
        bundle['landuse_sha256']=hashlib.sha256(Path(landuse_path).read_bytes()).hexdigest()
        for partial in partials:
            r=next(a for a in bundle['routes'] if a['id']==partial['parent_route']);i,j=partial['sample_index_range']
            counts=Counter(r['sample_landuse_codes'][i:j+1]);partial['landuse_counts']=dict(counts)
    else:bundle['landuse_sha256']=None
    bundle['access_anchors']['status']='Exact road nodes near preliminary rigid-match source terminal hypotheses; source-to-OSM residual is separate, not exact stage attachment'
    output_dir=Path(output_dir);write_json(output_dir/'real_routes.json',bundle)
    if partials:
        rural=[p for p in partials if sum(int(v) for k,v in p.get('landuse_counts',{}).items() if int(k) in (100,200,500))/sum(p.get('landuse_counts',{}).values() or [1])>=.8]
        chosen=max(rural or partials,key=lambda p:p['metrics']['horizontal_length_m'])
        chosen['rural_selection_status']='Verified MLIT>=80%forest/agriculture samples' if rural else 'Unknown rurality; no>=80%zoning candidate'
        chosen['selection_priority']='Hard rawgrade/radius/bridge screen then>=80%MLITrural zoning, then longest; not global artistic route selection'
        chosen['frame']=frame.metadata();chosen['dem_sha256']=bundle['dem_sha256'];write_json(output_dir/'rural_partial.json',chosen)
    compression=[]
    for r in bundle['routes']:
        if r['metrics']['elevation_coverage_fraction']!=1:continue
        p=r['sample_local_xy_m'];z=r['sample_ground_elevation_m'];length=r['metrics']['horizontal_length_m']
        for target in (5000.,7500.,10000.,length):
            c=compress_generated(p,z,668.01685,.008499975,min(1,target/length));c['route_id']=r['id'];c['target_length_m']=target
            c['actual_source_port_contract']='Akina lower end Z668.01685 to Akagi lower end Z0.0085; geographic fit hypotheses only'
            c['original_source_Z_difference_m']=668.01685-.0085
            c['minimum_length_from_endpoint_grade_only_m']=(668.01685-.0085)/PROFILE['max_grade']
            c['minimum_length_for_retained_design_elevation_variation_m']=float(np.abs(np.diff(np.array(c['generated_xyz_m'])[:,2])).sum()/PROFILE['max_grade'])
            compression.append(c)
    write_json(output_dir/'compression_candidates.json',{'schema':SCHEMA,'candidates':compression,
        'stage_transforms_applied':False,'combined_release_gate':'BLOCKED pending stage orientation/terrain yaw/source-Z-to-GSI datum adaptation and exact endpoint matching'})
    preview_routes(bundle,output_dir)
    return bundle


if __name__=='__main__':
    import sys
    if len(sys.argv)>1 and sys.argv[1]=='analyze':
        parser=argparse.ArgumentParser(description='Analyze previously discovered exact OSM paths with actual GSI DEM and MLIT landuse')
        parser.add_argument('command');parser.add_argument('--input',type=Path,required=True);parser.add_argument('--output-dir',type=Path,required=True)
        parser.add_argument('--dem',type=Path,required=True);parser.add_argument('--landuse',type=Path)
        a=parser.parse_args();r=enrich_routes(json.loads(a.input.read_text(encoding='utf-8')),a.output_dir,a.dem,a.landuse)
        print(json.dumps({'routes':len(r['routes']),'partial_candidates':len(r['partial_candidates'])}))
    else:main()
