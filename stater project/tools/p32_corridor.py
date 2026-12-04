"""Generated-only GIS road/DEM side terrain; never transforms original assets.

Outputs are partial engineering assets, not an authorized playable world. Terrain
has a geometric lane exclusion so it cannot serve as a hidden road support floor.
"""
from __future__ import annotations
import hashlib
import io
import json
import math
from pathlib import Path
import uuid
import zipfile
import numpy as np
from shapely.geometry import Polygon,LineString,Point
from p30_backend import prepare_sections,make_deck,dae_mesh,json_bytes
from p22_registry import CanonicalRegistry,fingerprint

VERSION='nsjt-p32-gis-corridor-1'
PROFILE={'id':'rural_two_lane_engineering_v1','width_m':6.0,'crown_fraction':.02,
         'deck_depth_m':.30,'road_lift_above_dem_m':.08,'max_abs_grade':.08,
         'min_horizontal_radius_m':45.,'max_vertical_curvature_per_m':1/150,
         'terrain_half_width_m':45.,'terrain_adaptation_width_m':15.,
         'tree_road_setback_m':12.,'tree_max_slope':.5,
         'status':'Declared engineering design profile; not a legal or safe-speed standard'}


def alignment_metrics(points,profile):
    p=np.asarray(points,float)
    if p.ndim!=2 or p.shape[1]!=3 or len(p)<3 or not np.isfinite(p).all():
        raise ValueError('At least three finite sampled XYZ positions required; NoData is not zero')
    d=np.diff(p,axis=0);ds=np.linalg.norm(d[:,:2],axis=1)
    if np.any(ds<.01):raise ValueError('Duplicate/vertical alignment segment')
    grade=d[:,2]/ds
    a=np.linalg.norm(p[1:-1,:2]-p[:-2,:2],axis=1)
    b=np.linalg.norm(p[2:,:2]-p[1:-1,:2],axis=1)
    c=np.linalg.norm(p[2:,:2]-p[:-2,:2],axis=1)
    cross=np.abs(d[:-1,0]*d[1:,1]-d[:-1,1]*d[1:,0])
    k=2*cross/np.maximum(a*b*c,1e-15)
    vk=np.abs(np.diff(grade))/((ds[:-1]+ds[1:])*.5)/(1+((grade[:-1]+grade[1:])*.5)**2)**1.5
    violations=[]
    if abs(grade).max()>profile['max_abs_grade']:violations.append('longitudinal_grade')
    if k.max()>1/profile['min_horizontal_radius_m']:violations.append('horizontal_curvature')
    if vk.max()>profile['max_vertical_curvature_per_m']:violations.append('vertical_curvature')
    if not LineString(p[:,:2]).is_simple:violations.append('centerline_self_intersection')
    return {'length_horizontal_m':float(ds.sum()),'length_3d_m':float(np.linalg.norm(d,axis=1).sum()),
            'ascent_m':float(np.maximum(d[:,2],0).sum()),'descent_m':float(np.maximum(-d[:,2],0).sum()),
            'max_abs_grade':float(abs(grade).max()),'max_curvature_per_m':float(k.max()),
            'min_radius_m':None if k.max()<1e-15 else float(1/k.max()),
            'max_vertical_curvature_per_m':float(vk.max()),'violations':violations,
            'feasible_sampled_alignment':not violations,'sampling_limitation':'Discrete sample screening, not continuous proof or native vehicle acceptance'}


def road_frames(points,profile):
    p=np.array(points,float,copy=True);p[:,2]+=profile['road_lift_above_dem_m']
    tangent=np.gradient(p,axis=0);tangent/=np.linalg.norm(tangent,axis=1)[:,None]
    frames=[]
    for center,t in zip(p,tangent):
        left=np.array([-t[1],t[0],0.]);left/=np.linalg.norm(left)
        normal=np.cross(t,left);normal/=np.linalg.norm(normal)
        half=profile['width_m']/2;drop=profile['crown_fraction']*half
        sec=np.array([center+left*half-[0,0,drop],center,center-left*half-[0,0,drop]])
        frames.append({'position':center.tolist(),'tangent':t.tolist(),'normal':normal.tolist(),
                       'width':profile['width_m'],'cross_section':sec.tolist()})
    return frames


def side_terrain(sections,points,dem_sampler,profile):
    """No terrain vertices or triangle interiors inside the road-lane polygon."""
    xy=np.asarray(points)[:,:2];delta=np.gradient(xy,axis=0);delta/=np.linalg.norm(delta,axis=1)[:,None]
    left=np.column_stack((-delta[:,1],delta[:,0]));half=profile['width_m']/2
    offsets=np.array([half,half+1.5,half+5,half+15,profile['terrain_half_width_m']])
    if np.any(np.diff(offsets)<=0):raise ValueError('Terrain corridor too narrow')
    road_poly=Polygon(np.concatenate((sections[:,0,:2],sections[::-1,-1,:2])))
    if not road_poly.is_valid:raise ValueError('Road footprint is self-intersecting')
    vertices=[];faces=[];adaptation=[]
    for side,edge in ((1,0),(-1,-1)):
        q=xy[:,None,:]+side*left[:,None,:]*offsets[None,:,None]
        ground=np.asarray(dem_sampler(q.reshape(-1,2)),float).reshape(q.shape[:2])
        if not np.isfinite(ground).all():raise ValueError('DEM coverage gap on terrain corridor')
        target=sections[:,edge,2]-.06
        weights=np.clip(1-(offsets-half)/profile['terrain_adaptation_width_m'],0,1)
        z=ground+(target[:,None]-ground[:,0,None])*weights
        adaptation.extend((z-ground).ravel())
        grid=np.concatenate((q,z[:,:,None]),axis=2);start=len(vertices)
        vertices.extend(grid.reshape(-1,3));cols=len(offsets)
        for i in range(len(xy)-1):
            for j in range(cols-1):
                a=start+i*cols+j;b=a+cols
                for tri in ((a,b,a+1),(a+1,b,b+1)):
                    ids=list(tri);v=np.array([vertices[k] for k in ids]);cross=np.cross(v[1]-v[0],v[2]-v[0])
                    if abs(cross[2])<1e-9:raise ValueError('Folded/degenerate terrain tile')
                    if cross[2]<0:ids.reverse()
                    poly=Polygon(np.array([vertices[k][:2] for k in ids]))
                    if poly.intersection(road_poly).area>1e-7:raise ValueError('Terrain overlaps drivable lane; hidden support prohibited')
                    faces.append(ids)
    return np.asarray(vertices),np.asarray(faces,int),{'road_lane_excluded':True,
        'max_generated_height_adaptation_m':float(max(abs(np.asarray(adaptation)))),
        'source_dem_modified':False,'adaptation_status':'Generated-only shoulder/cutting design, not unchanged DEM',
        'terrain_collision':'Visible Mesh Final outside lane only','terrain_material':'DIRT'}


def generated_forest(points,dem_sampler,landuse_sampler,type_name,profile,seed=32):
    """Class/slope/setback-conditioned cells; no source forest edits or new manager."""
    if landuse_sampler is None or type_name is None:return [],{'status':'Unknown land-use/type input; no fabricated vegetation'}
    line=LineString(np.asarray(points)[:,:2]);bounds=line.buffer(profile['terrain_half_width_m']).bounds
    placed=[];unknown=0
    for x in np.arange(math.floor(bounds[0]/20)*20,bounds[2]+1,20):
        for y in np.arange(math.floor(bounds[1]/20)*20,bounds[3]+1,20):
            h=hashlib.sha256(f'p32/{seed}/{x}/{y}'.encode()).digest()
            q=np.array([x+(h[0]/255-.5)*8,y+(h[1]/255-.5)*8])
            dist=line.distance(Point(q))
            if not profile['tree_road_setback_m']<=dist<=profile['terrain_half_width_m']:continue
            land=landuse_sampler([q])[0]
            if land in (None,'unknown'):unknown+=1;continue
            if land!='forest':continue
            heights=np.asarray(dem_sampler([q,q+[2,0],q+[0,2]]),float)
            if not np.isfinite(heights).all():continue
            slope=float(np.linalg.norm((heights[1:]-heights[0])/2))
            if slope>profile['tree_max_slope']:continue
            yaw=h[2]/255*math.tau;c,s=math.cos(yaw),math.sin(yaw)
            native={'ctxid':0,'pos':[float(q[0]),float(q[1]),float(heights[0])],
                    'rotationMatrix':[c,-s,0,s,c,0,0,0,1],'scale':.85+h[3]/255*.3,'type':type_name}
            placed.append({'instance_id':str(uuid.uuid5(uuid.NAMESPACE_URL,f'nsjt/p32/forest/{seed}/{x}/{y}')),
                           'native_record':native,'landuse_evidence':'forest zoning; not an observed individual tree',
                           'slope':slope,'distance_from_road_m':dist})
    return placed,{'status':'Generated design placements conditioned on observed zoning/DEM',
                   'count':len(placed),'unknown_cells_skipped':unknown,'new_forest_managers':0,
                   'merge_policy':'Append only to existing unified Forest after protected-stage clearance; partial prototype is not staged'}


def prototype(points,dem_sampler,profile=None,*,provenance,frame_id,landuse_sampler=None,forest_type=None,seed=32):
    profile=dict(PROFILE if profile is None else profile)
    if not frame_id or not provenance:raise ValueError('Explicit coordinate frame and source provenance required')
    points=np.asarray(points,float);metrics=alignment_metrics(points,profile)
    frames=road_frames(points,profile);sections,centers,normals,tangents,_=prepare_sections(frames)
    v,t,top=make_deck(sections,normals,profile['deck_depth_m'])
    earth_v,earth_t,terrain_report=side_terrain(sections,centers,dem_sampler,profile)
    plantings,plant_report=generated_forest(points,dem_sampler,landuse_sampler,forest_type,profile,seed)
    origin=centers[0].copy();ident=fingerprint({'version':VERSION,'points':points.tolist(),'profile':profile,'provenance':provenance,'frame':frame_id})[:24]
    meshes={'road':(v,t,'NSJT_P32_RURAL_ASPHALT','Visible Mesh Final'),
            'terrain_sides':(earth_v,earth_t,'NSJT_P32_DEM_EARTH','Visible Mesh Final')}
    zoning_counts={}
    if landuse_sampler is not None:
        centers_xy=earth_v[earth_t].mean(axis=1)[:,:2]
        zoning=np.asarray(landuse_sampler(centers_xy))
        if zoning.shape!=(len(earth_t),):raise ValueError('Land-use sampler coverage shape')
        del meshes['terrain_sides']
        for category,material in [('agriculture','NSJT_P32_FIELD'),('forest','NSJT_P32_FOREST_FLOOR'),('other','NSJT_P32_DEM_EARTH')]:
            mask=zoning==category if category!='other' else ~np.isin(zoning,['agriculture','forest'])
            faces=earth_t[mask]
            zoning_counts[category]=int(mask.sum())
            if not len(faces):continue
            ids,inverse=np.unique(faces,return_inverse=True)
            meshes['terrain_'+category]=(earth_v[ids],inverse.reshape(-1,3),material,'Visible Mesh Final')
    files={};scene=[];stats={}
    base='levels/not_so_japan_toge/art/generated/p32_geo/'+ident+'/'
    for role,(verts,tris,material,collision) in meshes.items():
        member=base+role+'.dae';name='p32_'+ident+'_'+role
        files[member]=dae_mesh(verts-origin,tris,material,name)
        scene.append({'class':'TSStatic','name':name,'persistentId':str(uuid.uuid5(uuid.NAMESPACE_URL,'nsjt/p32/'+name)),
                      '__parent':'P32GeneratedCorridors','shapeName':'/'+member,'position':origin.tolist(),
                      'scale':[1,1,1],'isRenderEnabled':True,'collisionType':collision,'decalType':'None'})
        stats[role]={'vertices':len(verts),'triangles':len(tris)}
    materials={}
    for name,color,ground in [('NSJT_P32_RURAL_ASPHALT',[.18,.18,.18,1],'ASPHALT_OLD'),('NSJT_P32_DEM_EARTH',[.29,.25,.16,1],'DIRT'),
                              ('NSJT_P32_FIELD',[.38,.39,.19,1],'DIRT'),('NSJT_P32_FOREST_FLOOR',[.16,.23,.10,1],'DIRT')]:
        materials[name]={'name':name,'class':'Material','mapTo':name,'version':1.5,'groundType':ground,
                         'Stages':[{'baseColorFactor':color,'roughnessFactor':.95,'metallicFactor':0}],
                         'persistentId':str(uuid.uuid5(uuid.NAMESPACE_URL,'nsjt/p32/'+name))}
    files['levels/not_so_japan_toge/art/generated/p32_geo/main.materials.json']=json_bytes(materials)
    files['p32_partial/scene_patch.jsonl']=b''.join((json.dumps(r,sort_keys=True)+'\n').encode() for r in scene)
    files['p32_partial/forest_patch.json']=json_bytes({'schema':VERSION,'placements':plantings,'policy':plant_report})
    report={'schema':VERSION,'classification':'PARTIAL GIS-derived engineering geometry; NOT a complete stage connection or runtime package',
            'runtime_ready':False,'frame_id':frame_id,'provenance':provenance,'profile':profile,'metrics':metrics,'seed':seed,
            'terrain':dict(terrain_report,zoning_triangle_counts=zoning_counts,zoning_policy='Nominal100m land-use zoning, not measured field parcels'),'forest':plant_report,'geometry':stats,'road_top_triangles':top,
            'source_stage_edits':False,'original_terrain_edits':False,'new_level_identifiers':[],
            'stage_join_status':'BLOCKED: original-stage layout/matching/terrain contracts not approved or verified',
            'source_endpoint_seams':'Not attached in this partial geographic component; no seam-preservation claim',
            'protected_clearance':'Unknown until complete proposed stage transforms accepted and all-source checks run',
            'native_status':'Unknown; no staging or launch','road_height_status':'Generated design: source DEM sample plus declared road lift/crown',
            'material_draw_binding':'Unknown until native verification','identity':ident,'origin_world_m':origin.tolist()}
    return {'files':files,'scene':scene,'report':report,'geometry':{'road_vertices':v,'road_triangles':t,
            'terrain_vertices':earth_v,'terrain_triangles':earth_t},'materials':materials}


def emit_partial(output,artifact,accepted_registry):
    """Content hashes and registry append; no duplicate canonical asset library."""
    output=Path(output)
    if output.exists():raise ValueError('Fresh partial output directory required')
    registry=CanonicalRegistry.load(accepted_registry);before=registry.to_dict();input_id=fingerprint(artifact['report']['provenance'])
    files=dict(artifact['files']);registrations=[]
    mat_path='levels/not_so_japan_toge/art/generated/p32_geo/main.materials.json'
    mat=registry.register(resource_type='generated_geo_materials',archive_sha256=input_id,virtual_path=mat_path,
        content_sha256=hashlib.sha256(files[mat_path]).hexdigest(),semantics={'role':'partial rural corridor materials','definitions':artifact['materials']},
        dependencies={},extension='.json',equivalence='exact',provenance={'origin':'project-authored solid materials'})
    for name,payload in sorted(files.items()):
        if not name.endswith('.dae'):continue
        item=registry.register(resource_type='generated_geo_mesh',archive_sha256=input_id,virtual_path=name,
            content_sha256=hashlib.sha256(payload).hexdigest(),semantics={'role':Path(name).stem,'frame':artifact['report']['frame_id']},
            dependencies={'material_definitions':mat['canonical_id']},extension='.dae',equivalence='exact',
            provenance=artifact['report']['provenance'])
        registrations.append({'path':name,'canonical_id':item['canonical_id']})
    after=registry.to_dict();old={r['canonical_id']:r for r in before['resources']};new={r['canonical_id']:r for r in after['resources']}
    if any(new[k]!=v for k,v in old.items()):raise ValueError('Accepted canonical resource changed')
    report=dict(artifact['report'],registry_existing_ids_unchanged=True,registered_generated_assets=registrations,
                accepted_library_materialized=False,original_zip_runtime_dependencies=[])
    files['p32_partial/report.json']=json_bytes(report)
    manifest={'schema':VERSION,'runtime_ready':False,'files':{n:{'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)} for n,b in sorted(files.items())}}
    def package():
        stream=io.BytesIO()
        with zipfile.ZipFile(stream,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for n,b in sorted(files.items()):
                info=zipfile.ZipInfo(n,date_time=(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o600<<16
                z.writestr(info,b)
        return stream.getvalue()
    first=package();second=package()
    if first!=second:raise ValueError('Incremental package determinism failure')
    output.mkdir(parents=True);(output/'p32_geo_overlay.NOT_RUNTIME.zip').write_bytes(first)
    (output/'manifest.json').write_bytes(json_bytes(manifest));(output/'registry.json').write_bytes(json_bytes(after));(output/'report.json').write_bytes(json_bytes(report))
    result={'package_sha256':hashlib.sha256(first).hexdigest(),'package_bytes':len(first),'repeat_build_identical':True,
            'runtime_ready':False,'source_assets_copied':0,'existing_canonical_ids_unchanged':True}
    (output/'build_result.json').write_bytes(json_bytes(result));return result
