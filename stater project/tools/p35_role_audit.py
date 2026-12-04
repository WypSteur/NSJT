"""Bounded source-wide flat-terrain role evidence; no game or source writes.

The P33 protection cache excluded hidden/approved shells and used 255 intervals
for terrain. This audit deliberately visits every source record, includes those
exclusions, and uses P34 native observed span 256*14. Bounds nominate geometry;
only supported triangles refined against the finite plane prove intersection.
"""
from __future__ import annotations
import argparse, collections, hashlib, itertools, json, re, zipfile
from pathlib import Path
import numpy as np
from shapely.geometry import MultiPoint, box
from p1_geometry import load_scene_records, scene_transform, apply_transform
from p24_forest_terrain import parse_terrain
from p30_clearance import _local_triangles

ROOT=Path(__file__).resolve().parents[1]
SOURCES=Path(r'D:\Initial D The Arcade Map Ports')
NATIVE=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p34_terrain02\recovery_diagnostic01\observations.local.json')
ENGINE=Path(r'D:\SteamLibrary\steamapps\common\BeamNG.drive')
PILOTS={'akina':'gameproject_akina_day_dry','akagi':'gameproject_akagi'}

def sha(data):return hashlib.sha256(data).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def encoded(v):return (json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def clip_xy(triangle,span):
    """Sutherland-Hodgman clipping, retaining 3D interpolated elevations."""
    poly=list(np.asarray(triangle,float))
    for axis,sign,limit in ((0,1,0),(0,-1,-span),(1,1,0),(1,-1,-span)):
        if not poly:break
        out=[]
        for a,b in zip(poly,poly[1:]+poly[:1]):
            da=sign*a[axis]-limit;db=sign*b[axis]-limit
            if da>=0:out.append(a)
            if (da>=0)!=(db>=0):out.append(a+(b-a)*da/(da-db))
        poly=out
    return np.asarray(poly).reshape(-1,3)

def triangle_role(triangles,span):
    ts=np.asarray(triangles,float).reshape(-1,3,3)
    lo=ts.min(axis=1);hi=ts.max(axis=1)
    candidates=ts[(hi[:,0]>=0)&(lo[:,0]<=span)&(hi[:,1]>=0)&(lo[:,1]<=span)]
    projected=0;touch=0;zlo=float('inf');zhi=-float('inf')
    for tri in candidates:
        poly=clip_xy(tri,span)
        if not len(poly):continue
        projected+=1;mn=float(poly[:,2].min());mx=float(poly[:,2].max())
        zlo=min(zlo,mn);zhi=max(zhi,mx)
        if mn<=1e-7 and mx>=-1e-7:touch+=1
    return {'status':'Verified by test','scope':'All parser-supported source details; not native selected render/collision LOD',
            'triangle_count':len(ts),'projected_overlap_triangles':projected,'finite_plane_contact_triangles':touch,
            'overlap_height_range_above_terrain_m':None if not projected else [zlo,zhi]}

def bounds_role(bounds,matrix,inverse,span):
    corners=apply_transform(list(itertools.product(*zip(bounds['min_xyz'],bounds['max_xyz']))),inverse@matrix)
    overlap=MultiPoint(corners[:,:2]).convex_hull.intersects(box(0,0,span,span))
    return {'xy_overlap':bool(overlap),'terrain_local_bounds':[corners.min(0).tolist(),corners.max(0).tolist()],
            'scope':'Conservative projected authored instance bounds; overlap is not contact proof'}

def scan_script(text):
    pattern=re.compile(r'terrain|\bgetHeight\b|\bgetNormal\b|\bcastRayStatic\b|\bgetGroundHeight\b',re.I)
    return [{'line':i,'text':line} for i,line in enumerate(text.splitlines(),1) if pattern.search(line)]

def installed_search():
    paths=['lua/ge/extensions/editor/terrainEditor.lua','lua/ge/extensions/editor/api/terrain.lua',
           'lua/ge/extensions/core/terrain.lua','lua/ge/extensions/editor/terrainAndRoadImporter.lua',
           'lua/ge/extensions/util/terrainGenerator.lua']
    out=[]
    pattern=re.compile(r'rotat|setTransform|setPosition|registerObject|applyTransform',re.I)
    for rel in paths:
        p=ENGINE/rel;raw=p.read_bytes();lines=raw.decode('utf-8-sig').splitlines()
        hits=[{'line':i+1,'context':lines[max(0,i-2):i+3]} for i,l in enumerate(lines) if pattern.search(l)]
        out.append({'path':str(p),'sha256':sha(raw),'matching_contexts':hits})
    return {'schema':'nsjt-p35-terrain-native-paths/1','files':out,
            'terrain_specific_rotation_path':'Unknown: none established in these five installed terrain consumers',
            'known_supported_operation':'terrainEditor.lua registers TerrainBlock then calls setPosition when import applyTransform enabled',
            'native_cpp_available':False,'post_registration_yaw_tested':False,
            'conclusion':'No new credible terrain-specific yaw mechanism established. Generic setters do not establish terrain support; proceed to exact planar candidate, not another unchanged native diagnostic.'}

def build(output):
    output=Path(output)
    if output.exists():raise ValueError('Fresh role-audit directory required')
    catpath=ROOT/'reports/p1/pilot_geometry_catalog.json';catalog=read(catpath);native=read(NATIVE)
    result={'schema':'nsjt-p35-source-terrain-role/1','catalog_sha256':sha(catpath.read_bytes()),
            'native_observations_sha256':sha(NATIVE.read_bytes()),'stages':{},
            'limits':['No native visual/contact acceptance','Bounds overlap is not actual surface use',
                      'Absence of source script queries does not establish all engine/editor features independent of TerrainBlock'],
            'omission_authorized':False,'stage_or_sources_modified':False}
    for pilot,sid in PILOTS.items():
        catalog_stage=next(s for s in catalog['stages'] if s['stage_id']==sid)
        path=SOURCES/(sid+'.zip');digest=sha(path.read_bytes())
        if digest!=catalog_stage['source_sha256']:raise ValueError('Immutable archive hash mismatch')
        with zipfile.ZipFile(path) as z:
            members={n.casefold():n for n in z.namelist()}
            if len(members)!=len(z.namelist()):raise ValueError('Case-ambiguous archive members')
            records=load_scene_records(z);terrain=next(r for r in records if r['class']=='TerrainBlock')
            decoded=parse_terrain(z.read(terrain['terrainFile'].lstrip('/')))
            observed=[n for n in native if n.get('kind')=='terrain' and n.get('stage')==pilot]
            if len(observed)!=2:raise ValueError('Incomplete actual native terrain evidence')
            # Native bounds are 3584 m nominal; authored diagonal deviations remain.
            span=decoded['size']*terrain['squareSize'];matrix=scene_transform(terrain);inverse=np.linalg.inv(matrix)
            corners=apply_transform([[0,0,0],[span,0,0],[span,span,0],[0,span,0]],matrix)
            assets={a['member'].casefold():a for a in catalog_stage['assets']}
            rows=[];shapes={};forest_overlaps=[];forest_ids=[];forest_count=0;forest_origin_overlaps=0
            for r in records:
                ref=r['_member']+':'+str(r['_line'])
                row={'source_reference':ref,'class':r['class'],'name':r.get('name'),'source_position':r.get('position'),
                     'position_omitted':'position' not in r,'hidden':r.get('hidden'),'collisionType':r.get('collisionType','<omitted>')}
                if r['class']=='TSStatic':
                    source_path=r['shapeName'].lstrip('/');member=members[source_path.casefold()];asset=assets[member.casefold()];bounds=asset.get('local_instantiated_bounds')
                    row['shape']=member
                    if not bounds:row['disposition']='Unknown: source catalog has no shape bounds'
                    else:
                        row.update(bounds_role(bounds,scene_transform(r),inverse,span))
                        row['disposition']='Bounds-disjoint from finite footprint' if not row['xy_overlap'] else 'Bounds nominate exact geometry refinement'
                        if row['xy_overlap']:
                            try:
                                if member not in shapes:shapes[member]=_local_triangles(z.read(member))
                                tri=apply_transform(shapes[member],inverse@scene_transform(r));row['geometry']=triangle_role(tri,span)
                            except (ValueError,KeyError,NotImplementedError) as exc:row['geometry']={'status':'Unknown','reason':str(exc)}
                elif r['class']=='DecalRoad':
                    nodes=np.asarray(r['nodes'],float);points=apply_transform(nodes[:,:3],inverse);width=nodes[:,3]/2
                    # Source nodes are world coordinates. Width-padded segment boxes conservatively include cross-sections.
                    candidate=[]
                    for i in range(len(points)-1):
                        radius=float(max(width[i:i+2]));lo=points[i:i+2,:2].min(0)-radius;hi=points[i:i+2,:2].max(0)+radius
                        if np.all(hi>=0) and np.all(lo<=span):candidate.append(i)
                    row.update(node_count=len(points),xy_overlap=bool(candidate),candidate_segment_indices=candidate,
                               disposition='Width-padded world-coordinate AI/DecalRoad segments; bounds only if nominated')
                elif r['class']=='TerrainBlock':row['disposition']='Audited finite source terrain itself'
                elif 'position' in r:
                    p=apply_transform([r['position']],inverse)[0];row['terrain_local_position']=p.tolist();row['point_in_footprint']=bool(np.all(p[:2]>=0)&np.all(p[:2]<=span))
                    row['disposition']='Point location only; global light/audio influence is not finite geometry'
                else:row['disposition']='Nongeometry/global/group metadata; no finite footprint inferred from missing position'
                rows.append(row)
            defs=json.loads(z.read('levels/'+sid+'/art/forest/managedItemData.json'))
            for member in sorted(m for m in z.namelist() if m.endswith('.forest4.json')):
                for number,line in enumerate(z.read(member).splitlines(),1):
                    r=json.loads(line);ref=member+':'+str(number);forest_ids.append(ref);forest_count+=1
                    asset=assets[defs[r['type']]['shapeFile'].lstrip('/').casefold()];mat=np.eye(4);mat[:3,:3]=np.asarray(r['rotationMatrix']).reshape(3,3)*r['scale'];mat[:3,3]=r['pos']
                    b=bounds_role(asset['local_instantiated_bounds'],mat,inverse,span)
                    origin=apply_transform([r['pos']],inverse)[0];origin_inside=bool(np.all(origin[:2]>=0)&np.all(origin[:2]<=span));forest_origin_overlaps+=origin_inside
                    if b['xy_overlap']:forest_overlaps.append({'source_reference':ref,'type':r['type'],'ctxid':r.get('ctxid'),'origin_in_footprint':origin_inside,**b})
            scripts=[]
            for member in sorted(m for m in z.namelist() if m.lower().endswith(('.lua','.cs','.js'))):
                raw=z.read(member);scripts.append({'member':member,'sha256':sha(raw),'size_bytes':len(raw),'terrain_query_lexical_hits':scan_script(raw.decode('utf-8-sig'))})
            site_member='levels/'+sid+'/city.sites.json';site_raw=z.read(site_member);site=json.loads(site_raw)
            parking=[]
            for i,r in enumerate(site['parkingSpots']):
                p=apply_transform([r['pos']],inverse)[0]
                parking.append({'source_reference':site_member+':parkingSpots['+str(i)+']',
                                'source_record':r,'terrain_local_position':p.tolist(),
                                'point_in_footprint':bool(np.all(p[:2]>=0)&np.all(p[:2]<=span)),
                                'scope':'Authored parking reference position; no invented multispot extent semantics'})
            mats={}
            for member in sorted(m for m in z.namelist() if m.endswith('.materials.json')):
                for name,definition in json.loads(z.read(member)).items():
                    if definition.get('class')=='TerrainMaterial' and definition.get('internalName') in decoded['material_names']:
                        mats[member+':'+name]=definition
            stage={'source_archive':str(path),'source_sha256':digest,'terrain_record':terrain,'binary':decoded,
                   'footprint':{'status':'Verified by test / native dimension observed','native_nominal_span_m':span,
                                'native_nominal_cells':decoded['size'],'sample_count_per_side':decoded['size'],
                                'prior_p33_cache_span_m':(decoded['size']-1)*terrain['squareSize'],
                                'dimension_evidence':'P34 getWorldBox extents nominally3584 support the candidate-span256*14 rather than255*14; actual native render/collision domain remains Unknown',
                                'matrix':matrix.tolist(),'corners_source_xyz':corners.tolist(),'area_m2':float(np.linalg.norm(np.cross(corners[1]-corners[0],corners[3]-corners[0]))),
                                'source_z_m':terrain['position'][2],'native_observations':observed},
                   'source_terrain_material_definitions':mats,'scene_records':rows,'scene_counts':dict(collections.Counter(r['class'] for r in records)),
                   'forest':{'placement_count':forest_count,'type_count':len(defs),'enumerated_identity_sha256':sha(('\n'.join(forest_ids)+'\n').encode()),
                             'bounds_overlap_count':len(forest_overlaps),'origin_overlap_count':forest_origin_overlaps,'overlaps':forest_overlaps},
                   'source_scripts':scripts,'source_direct_query_dependencies_found':sum(len(s['terrain_query_lexical_hits']) for s in scripts),
                   'parking':{'site_member':site_member,'site_payload_sha256':sha(site_raw),'spot_record_count':len(parking),
                              'position_overlap_count':sum(r['point_in_footprint'] for r in parking),'records':parking,
                              'other_site_fields':{k:v for k,v in site.items() if k!='parkingSpots'}},
                   'role_verdict':'Retain source terrain: no omission inference. Actual native visible/off-road contact role remains unverified.'}
            result['stages'][pilot]=stage
        if sha(path.read_bytes())!=digest:raise ValueError('Source changed during read-only audit')
    methods=installed_search();output.mkdir(parents=True);(output/'role_audit.json').write_bytes(encoded(result));(output/'native_rotation_search.json').write_bytes(encoded(methods))
    (output/'manifest.json').write_bytes(encoded({'schema':'nsjt-p35-role-manifest/1','files':{p.name:sha(p.read_bytes()) for p in sorted(output.iterdir())},'sources':{k:v['source_sha256'] for k,v in result['stages'].items()}}))
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);a=p.parse_args();r=build(a.output)
    print(json.dumps({k:{'scene':sum(v['scene_counts'].values()),'forest':v['forest']['placement_count'],'forest_overlaps':v['forest']['bounds_overlap_count'],'shape_bounds_overlap':sum(x.get('xy_overlap',False) for x in v['scene_records'] if x['class']=='TSStatic')} for k,v in r['stages'].items()}))
