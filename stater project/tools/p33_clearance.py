"""P3.3 rigid-stage, cached full-width source protection checks.

Source-local data are read from pinned immutable archives, never extracted back
into originals. All authored triangle details are conservative protection;
collisionType does not turn decorative source scenery into free corridor space.
"""
from __future__ import annotations
import argparse, hashlib, itertools, json, math, zipfile
from pathlib import Path
import numpy as np
from p1_geometry import apply_transform, scene_transform, load_scene_records
from p30_clearance import (_local_triangles, swept_cells, check_frames,
    junction_contact_details, check_generated_triangles, frame_sections, _array,
    TETRAS, FACES, triangle_tetra_interior, _points_on_polyline)
import p32_placement as placement_api

ROOT=Path(__file__).resolve().parents[1]
SOURCE_DIR=Path(r'D:\Initial D The Arcade Map Ports')
CACHE=Path(r'D:\NotSoJapanToge_Geodata\p33\cache\clearance')
PILOTS={'akina':'gameproject_akina_day_dry','akagi':'gameproject_akagi'}


def sha(data):return hashlib.sha256(data).hexdigest()

def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))

def immutable_json(path,value):
    path=Path(path);data=(json.dumps(value,sort_keys=True,separators=(',',':'))+'\n').encode()
    if path.exists():
        if path.read_bytes()!=data:raise ValueError('Cache identity reused for different contents')
    else:path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    return value


def rigid_matrix(placement):
    """Same anchor convention as p32_placement.point, never independent yaw."""
    placement_api.validate(placement)
    basis=np.column_stack([placement_api.direction(v.tolist(),placement) for v in np.eye(3)])
    out=np.eye(4);out[:3,:3]=basis;out[:3,3]=placement_api.point([0,0,0],placement)
    return out


def transformed_bounds(bounds,matrix):
    b=np.asarray(bounds,float)
    if b.shape!=(2,3) or not np.isfinite(b).all() or np.any(b[0]>b[1]):raise ValueError('Invalid source bounds')
    corners=np.array(list(itertools.product(*zip(b[0],b[1]))))
    points=apply_transform(corners,matrix)
    return np.array([points.min(axis=0),points.max(axis=0)])


def relevant_boxes(bounds,query_boxes):
    b=np.asarray(bounds);q=np.asarray(query_boxes)
    return np.any(np.all(q[:,1]>=b[0],axis=1)&np.all(q[:,0]<=b[1],axis=1))


def source_index(source_dir=SOURCE_DIR,cache_dir=CACHE):
    """Cached source-local instance transforms/bounds, with source hash verification.

    Full retained source coverage is recorded even where no corridor is nearby.
    Hidden objects and eight explicitly approved distant shells are accounted for
    separately; no other world object is silently excluded.
    """
    source_dir=Path(source_dir);cache_dir=Path(cache_dir)
    catalog=read(ROOT/'reports/p1/pilot_geometry_catalog.json')
    policy=read(ROOT/'reports/p25r_circles/final01/evidence.local.json')['candidates']
    import p25r_background_policy
    excluded={(c['stage'],c['source_reference']) for c in policy if c['generated_name'] in p25r_background_policy.PINS}
    if len(excluded)!=8:raise ValueError('Eight approved shell instances must remain exact')
    source_pins={}
    for pilot,sid in PILOTS.items():
        stage=next(s for s in catalog['stages'] if s['stage_id']==sid)
        path=source_dir/(sid+'.zip');actual=sha(path.read_bytes())
        if actual!=stage['source_sha256']:raise ValueError('Original source archive hash mismatch')
        source_pins[pilot]={'archive':str(path),'sha256':actual}
    key=sha(json.dumps({'version':3,'pins':source_pins,'catalog':sha((ROOT/'reports/p1/pilot_geometry_catalog.json').read_bytes()),'excluded':sorted(excluded)},sort_keys=True).encode())
    target=cache_dir/('instances_'+key+'.json')
    if target.exists():
        result=read(target)
        if result['cache_key']!=key:raise ValueError('Bad source cache identity')
        return result
    result={'schema':'nsjt-clearance-source-index/2','cache_key':key,'source_pins':source_pins,'instances':[],
        'coverage':{'source_scene_records':0,'source_tsstatic':0,'forest_placements':0,'terrain_records':0,'approved_shell_exclusions':0,'source_hidden_exclusions':0,'exclusion_records':[],'unsupported_bounds':[]}}
    for pilot,sid in PILOTS.items():
        stage=next(s for s in catalog['stages'] if s['stage_id']==sid)
        assets={a['member'].lower():a for a in stage['assets']}
        with zipfile.ZipFile(source_dir/(sid+'.zip')) as z:
            members={m.lower():m for m in z.namelist()}
            for r in load_scene_records(z):
                result['coverage']['source_scene_records']+=1
                ref=r['_member']+':'+str(r['_line']);identity=pilot+':'+ref
                if r['class']=='TSStatic':
                    result['coverage']['source_tsstatic']+=1
                    if (pilot,ref) in excluded:
                        result['coverage']['approved_shell_exclusions']+=1
                        result['coverage']['exclusion_records'].append({'id':identity,'reason':'Approved distant-background shell policy','collisionType':r.get('collisionType')});continue
                    if r.get('hidden') is True and r.get('collisionType')=='None':
                        result['coverage']['source_hidden_exclusions']+=1
                        result['coverage']['exclusion_records'].append({'id':identity,'reason':'Original hidden and explicit collision None','collisionType':r['collisionType']});continue
                    shape=r['shapeName'].lstrip('/').lower();asset=assets.get(shape)
                    if not asset or not asset.get('local_instantiated_bounds'):
                        result['coverage']['unsupported_bounds'].append(identity);continue
                    b=asset['local_instantiated_bounds'];matrix=scene_transform(r)
                    result['instances'].append({'id':identity,'stage':pilot,'shape':members[shape],
                        'kind':'source_scenery' if r.get('collisionType')=='None' else 'source_collision',
                        'source_matrix':matrix.tolist(),'source_bounds':transformed_bounds([b['min_xyz'],b['max_xyz']],matrix).tolist(),
                        'metadata':{'collisionType':r.get('collisionType','<omitted>'),'source_shape':shape,
                            'position_omitted':'position' not in r,'rotation_omitted':'rotationMatrix' not in r}})
                elif r['class']=='TerrainBlock':
                    result['coverage']['terrain_records']+=1
                    ta=next(t for t in stage['terrain_array_assessment'] if t['scene_member']==r['_member'] and t['scene_line']==r['_line'])
                    extent=(ta['size']-1)*r['squareSize'];matrix=scene_transform(r)
                    corners=apply_transform([[0,0,0],[extent,0,0],[extent,extent,0],[0,extent,0]],matrix)
                    result['instances'].append({'id':identity,'stage':pilot,'kind':'source_terrain','source_corners':corners.tolist(),
                        'source_bounds':[corners.min(axis=0).tolist(),corners.max(axis=0).tolist()],
                        'metadata':{'height_interpretation':'Source stored flat height/maxHeight=0; native rigid terrain rotation/contact remains independently blocked'}})
            defs=json.loads(z.read(members[('levels/'+sid+'/art/forest/manageditemdata.json').lower()]))
            for member in sorted(m for m in z.namelist() if m.endswith('.forest4.json')):
                for line,raw in enumerate(z.read(member).splitlines(),1):
                    r=json.loads(raw);result['coverage']['forest_placements']+=1
                    shape=defs[r['type']]['shapeFile'].lstrip('/').lower();asset=assets[shape];b=asset['local_instantiated_bounds']
                    matrix=np.eye(4);matrix[:3,:3]=np.asarray(r['rotationMatrix']).reshape(3,3)*r['scale'];matrix[:3,3]=r['pos']
                    result['instances'].append({'id':pilot+':'+member+':'+str(line),'stage':pilot,'shape':members[shape],
                        'kind':'source_forest','source_matrix':matrix.tolist(),'source_bounds':transformed_bounds([b['min_xyz'],b['max_xyz']],matrix).tolist(),
                        'metadata':{'type':r['type'],'ctxid':r.get('ctxid'),'scope':'Conservative all-detail source geometry, not native forest collision selection'}})
    immutable_json(target,result);return result


def local_triangles(z,member,archive_hash,cache_dir=CACHE):
    """One content-addressed immutable numerical cache per actually needed shape."""
    key=sha((archive_hash+'\n'+member+'\np30-supported-triangles-v1').encode());target=Path(cache_dir)/('tri_'+key+'.npy')
    if target.exists():
        manifest=read(target.with_suffix('.json'))
        if sha(target.read_bytes())!=manifest['sha256']:raise ValueError('Triangle cache checksum mismatch')
        return np.load(target,allow_pickle=False)
    triangles=_local_triangles(z.read(member))
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('xb') as stream:np.save(stream,triangles,allow_pickle=False)
    immutable_json(target.with_suffix('.json'),{'schema':'nsjt-triangle-cache/1','key':key,'sha256':sha(target.read_bytes()),'archive_sha256':archive_hash,'source_member':member})
    return triangles


def source_obstacles(query_boxes,placements,source_dir=SOURCE_DIR,cache_dir=CACHE):
    q=np.asarray(query_boxes,float).reshape(-1,2,3)
    if not len(q) or not np.isfinite(q).all() or np.any(q[:,0]>q[:,1]):raise ValueError('Finite ordered query bounds required')
    if set(placements)!=set(PILOTS):raise ValueError('Both complete stage placements required')
    index=source_index(source_dir,cache_dir);matrices={k:rigid_matrix(v) for k,v in placements.items()};selected=[]
    coverage=dict(index['coverage']);coverage.update(nominated_records=0,nominated_forest=0,exact_shapes=0,unresolved_geometry=[])
    for row in index['instances']:
        b=transformed_bounds(row['source_bounds'],matrices[row['stage']])
        if relevant_boxes(b,q):selected.append((row,b))
    result=[]
    for pilot in PILOTS:
        pin=index['source_pins'][pilot]
        with zipfile.ZipFile(pin['archive']) as z:
            cache={}
            for row,b in selected:
                if row['stage']!=pilot:continue
                coverage['nominated_forest' if row['kind']=='source_forest' else 'nominated_records']+=1
                out={k:row[k] for k in ('id','kind','metadata')};out['bounds']=b.tolist()
                if row['kind']=='source_terrain':
                    corners=apply_transform(row['source_corners'],matrices[pilot]);out['triangles']=corners[[[0,1,2],[0,2,3]]]
                    out['conditional_native_semantics']=True
                else:
                    member=row['shape']
                    if member not in cache:
                        try:cache[member]=local_triangles(z,member,pin['sha256'],cache_dir);coverage['exact_shapes']+=1
                        except (ValueError,KeyError) as e:cache[member]=str(e)
                    if isinstance(cache[member],str):
                        out['unknown']=cache[member];coverage['unresolved_geometry'].append(row['id'])
                    else:out['triangles']=apply_transform(cache[member],matrices[pilot]@np.asarray(row['source_matrix']))
                result.append(out)
    return result,coverage



def stage_overlap(placements,source_dir=SOURCE_DIR,cache_dir=CACHE,max_examples=100):
    """Whole stage conservative 3D overlap, refining enormous skybox bounds.

    Every skybox triangle remains protected: nomination can be discharged only
    if no exact triangle AABB meets the other instance bound. Other nominated
    pairs remain Unknown pending triangle-triangle refinement.
    """
    from shapely.geometry import box
    from shapely.strtree import STRtree
    index=source_index(source_dir,cache_dir);stages={};sky={}
    for pilot in PILOTS:
        matrix=rigid_matrix(placements[pilot]);rows=[r for r in index['instances'] if r['stage']==pilot]
        bounds=np.array([transformed_bounds(r['source_bounds'],matrix) for r in rows])
        stages[pilot]=(rows,bounds)
        # This is exact geometric refinement, not background deletion.
        with zipfile.ZipFile(index['source_pins'][pilot]['archive']) as z:
            for row in rows:
                if 'skybox' not in row.get('shape','').lower():continue
                triangles=apply_transform(local_triangles(z,row['shape'],index['source_pins'][pilot]['sha256'],cache_dir),matrix@np.asarray(row['source_matrix']))
                sky[row['id']]=(triangles.min(axis=1),triangles.max(axis=1))
    a,ab=stages['akina'];b,bb=stages['akagi']
    tree=STRtree([box(v[0,0],v[0,1],v[1,0],v[1,1]) for v in bb]);count=0;rawcount=0;examples=[];kinds={};discharged=0
    def meets_sky(identity,bounds):
        if identity not in sky:return True
        lo,hi=sky[identity]
        return bool(np.any(np.all(hi>=bounds[0],axis=1)&np.all(lo<=bounds[1],axis=1)))
    for row,bounds in zip(a,ab):
        nominated=tree.query(box(bounds[0,0],bounds[0,1],bounds[1,0],bounds[1,1]))
        indices=nominated[(bb[nominated,1,2]>=bounds[0,2])&(bb[nominated,0,2]<=bounds[1,2])]
        rawcount+=len(indices)
        for j in indices:
            if not meets_sky(row['id'],bb[j]) or not meets_sky(b[j]['id'],bounds):discharged+=1;continue
            count+=1;key=row['kind']+' / '+b[j]['kind'];kinds[key]=kinds.get(key,0)+1
            if len(examples)<max_examples:examples.append({'a':row['id'],'b':b[j]['id'],'a_bounds':bounds.tolist(),'b_bounds':bb[j].tolist()})
    return {'schema':'nsjt-p33-stage-overlap/2','status':'Unknown' if count else 'Verified conservative retained-instance/sky-triangle-AABB separation',
        'raw_aabb_candidate_pairs':rawcount,'skybox_triangle_bounds_discharged_pairs':discharged,'aabb_candidate_pairs':count,'pair_kinds':kinds,'examples':examples,'example_limit':max_examples,
        'stage_instance_counts':{k:len(v[0]) for k,v in stages.items()},
        'stage_bounds':{k:[v[1][:,0].min(axis=0).tolist(),v[1][:,1].max(axis=0).tolist()] for k,v in stages.items()},
        'scope':'All retained source instances including forests and terrain; skybox candidates refined with actual source triangle bounds, remaining AABB contacts Unknown',
        'native_terrain_gate':'Unknown for source TerrainBlock yaw/contact; static mathematical transformed plane only'}


def evaluate_surfaces(vertices,faces,placements,*,source_dir=SOURCE_DIR,cache_dir=CACHE,batch_size=128):
    """Actual generated terrain/road boundary triangles against protected source.

    No support-floor exemption or implicit ground intersection policy. Closed
    structures additionally require the P30 volume-containment check.
    """
    vertices=np.asarray(vertices,float);faces=np.asarray(faces,int)
    if vertices.ndim!=2 or vertices.shape[1]!=3 or faces.ndim!=2 or faces.shape[1]!=3 or not np.isfinite(vertices).all() or np.any(faces<0) or np.any(faces>=len(vertices)) or not len(faces):
        raise ValueError('Finite indexed generated triangular surface required')
    triangles=vertices[faces];boxes=[]
    for start in range(0,len(triangles),batch_size):
        block=triangles[start:start+batch_size];boxes.append([block.min(axis=(0,1)),block.max(axis=(0,1))])
    obstacles,coverage=source_obstacles(boxes,placements,source_dir,cache_dir)
    report=check_generated_triangles(vertices,faces,obstacles);report['coverage']=coverage
    report['obstacle_metadata']=[{k:v for k,v in o.items() if k!='triangles'} for o in obstacles]
    if coverage['unsupported_bounds']:
        report['unresolved'].extend({'id':v,'reason':'Missing required source broadphase bounds'} for v in coverage['unsupported_bounds'])
        if not report['intersections']:report['status']='Unknown'
    return report


def evaluate(frames,placements,*,source_dir=SOURCE_DIR,cache_dir=CACHE,junctions=(),depth=.4,vehicle_height=2.5,margin=.5,transition_length=40.):
    """Full crowned-strip swept clearance, exact narrowly named seam contacts.

    Any source-wide bounds failure remains Unknown; a clean narrow-phase alone
    cannot erase missing required geometry. Terrain is a conditional mathematical
    plane and cannot resolve native TerrainBlock support.
    """
    frames=list(frames);station=np.array([f.get('distance_m',f.get('chainage_m',i)) for i,f in enumerate(frames)])
    if len(frames)<2 or transition_length<=0 or np.any(np.diff(station)<=0):raise ValueError('Ordered physical chainage required')
    ramp=margin*np.minimum(1,np.minimum(station-station[0],station[-1]-station)/transition_length)
    _,cross,_=frame_sections(frames,margin)
    boxes=[]
    for i in range(len(frames)-1):
        block=cross[i:i+2].reshape(-1,3)
        boxes.append([block.min(axis=0)-[0,0,depth],block.max(axis=0)+[0,0,vehicle_height]])
    obstacles,coverage=source_obstacles(boxes,placements,source_dir,cache_dir)
    report=check_frames(frames,obstacles,depth,vehicle_height,ramp,junctions=junctions)
    report['junction_contact_details']=junction_contact_details(frames,obstacles,report,depth,vehicle_height,ramp)
    report.update(schema='nsjt-p33-clearance/1',coverage=coverage,placements=placements,source_obstacle_count=len(obstacles),
        obstacle_metadata=[{k:v for k,v in o.items() if k!='triangles'} for o in obstacles],
        terrain_native_gate='Unknown: source terrain mathematical plane does not establish yaw/rendering/collision behavior',
        cache='Source hash keyed local instance index; triangle payloads lazy and reusable for changed layouts')
    if coverage['unsupported_bounds']:
        report['unresolved'].extend({'id':v,'reason':'Missing required source broadphase bounds'} for v in coverage['unsupported_bounds'])
        if not report['refined_intersections']:report['status']='Unknown'
    report['runtime_drivable']='Unknown; no BeamNG launch or tire-contact test'
    return report



# Versioned P33 copies of the inherited narrow-phase orchestration. Their only
# geometric change is bounded clip interpolation: no invented source contacts
# beyond original triangle edges when both plane distances are negative.
def _clip_triangle_tetra(triangle,tetra,tolerance):
    """P33: bounded interpolation; tolerance classification must never extrapolate.

    Every output remains in the convex input triangle. The frozen P30 module
    and its historical results are unchanged. SAT nomination remains unchanged.
    """
    polygon=list(np.asarray(triangle,float))
    for face in FACES:
        a,b,c=tetra[list(face)];n=np.cross(b-a,c-a);length=np.linalg.norm(n)
        if length<1e-12:continue
        n/=length
        if (tetra.mean(axis=0)-a)@n<0:n=-n
        if not polygon:break
        result=[]
        for p,q in zip(polygon,polygon[1:]+polygon[:1]):
            dp=(p-a)@n;dq=(q-a)@n;ip=dp>=-tolerance;iq=dq>=-tolerance
            if ip:result.append(p)
            if ip!=iq and abs(dp-dq)>1e-15:result.append(p+(q-p)*np.clip(dp/(dp-dq),0.,1.))
        polygon=result
    return np.array(polygon).reshape(-1,3)




def _contact_only_on_edge(triangle,vertices,edge,tolerance):
    for tetra in TETRAS:
        poly=_clip_triangle_tetra(triangle,vertices[list(tetra)],tolerance)
        if len(poly) and not _points_on_polyline(poly,edge,tolerance):return False
    return True


def check_sections(sections,obstacles,depth=0.4,vehicle_height=2.5,margin=0.,tolerance=1e-7,junctions=()):
    cells=swept_cells(sections,depth,vehicle_height,margin);hits=[];unknown=[];broad=0
    cell_boxes=np.array([c['bounds'] for c in cells])
    for obstacle in obstacles:
        box=np.asarray(obstacle['bounds'],float)
        indices=np.flatnonzero(np.all(cell_boxes[:,1]>=box[0],axis=1)&np.all(cell_boxes[:,0]<=box[1],axis=1))
        selected=[cells[i] for i in indices]
        if not selected:continue
        broad+=1
        if obstacle.get('triangles') is None:
            unknown.append({'id':obstacle['id'],'kind':obstacle.get('kind'),
                'reason':obstacle.get('unknown','No exact supported geometry available'),
                'segments':[c['index'] for c in selected]});continue
        tri=_array(obstacle['triangles'],(3,3)).reshape(-1,3,3)
        lo=tri.min(axis=1);hi=tri.max(axis=1)
        for c in selected:
            mask=np.all(hi>=c['bounds'][0],axis=1)&np.all(lo<=c['bounds'][1],axis=1)
            indices=np.flatnonzero(mask)
            if not len(indices):continue
            inside=set()
            for tetra in TETRAS:
                inside.update(int(indices[k]) for k in triangle_tetra_interior(tri[indices],c['vertices'][list(tetra)],tolerance))
            for joint in junctions:
                if joint['obstacle_id']!=obstacle['id']:continue
                end=joint['end'];at=0 if end=='start' else len(cells)-1
                if end not in ('start','end'):raise ValueError('Invalid junction end')
                if c['index']!=at:continue
                section=np.asarray(sections[0 if end=='start' else -1],float)
                edge=np.asarray(joint['edge'],float)
                if edge.ndim!=2 or edge.shape[1]!=3 or len(edge)<2 or not np.allclose(edge[[0,-1]],section,rtol=0,atol=tolerance):
                    raise ValueError('Junction exception must equal the exact generated section')
                lateral=section[0]-section[1];inward=np.cross(lateral,[0,0,1.])
                delta=np.mean(sections[1],axis=0)-np.mean(section,axis=0) if end=='start' else np.mean(sections[-2],axis=0)-np.mean(section,axis=0)
                if inward@delta<0:inward=-inward
                inward/=np.linalg.norm(inward)
                source_edge=np.asarray(joint.get('source_edge',edge),float)
                # Source edge is the entire measured cross section; a source
                # triangle can span several checked strips. The generated strip
                # still must coincide with its independently supplied section.
                inside={k for k in inside if not _contact_only_on_edge(tri[k],c['vertices'],source_edge,tolerance)}
            if inside:hits.append({'id':obstacle['id'],'kind':obstacle.get('kind'),
                'segment':c['index'],'triangle_indices':sorted(inside),'triangle_count':len(inside)})
    return {'schema':'nsjt-clearance-1','status':'Blocked' if hits else ('Unknown' if unknown else 'Verified static envelope clearance'),
        'method':'Closed triangle/tetrahedron SAT; exceptions only for nominated source triangles touching the exact shared deck edge',
        'segments':len(cells),'broadphase_candidates':broad,'refined_intersections':hits,'unresolved':unknown,
        'design_clearances':{'depth_m':depth,'vehicle_height_m':vehicle_height,'lateral_margin_m':margin,'numerical_tolerance_m':tolerance},
        'limitations':['Piecewise-linear sampled envelope; caller must bound backend interpolation between samples',
                      'Source triangles across all authored details are conservative scenery protection, not native collision selection',
                      'Static evidence does not establish tire forces, surface friction or native contacts']}




def check_frames(frames,obstacles,depth=0.4,vehicle_height=2.5,margin=0.,tolerance=1e-7,junctions=()):
    """Check every cross-section strip, including measured crowns/nonplanarity."""
    original,cross,margins=frame_sections(frames,margin)
    results=[]
    for strip in range(cross.shape[1]-1):
        js=[]
        for j in junctions:
            at=0 if j['end']=='start' else -1
            js.append(dict(j,edge=cross[at,strip:strip+2],source_edge=original[at]))
        results.append(check_sections(cross[:,strip:strip+2],obstacles,depth,vehicle_height,0.,tolerance,js))
    hits={};unknown={}
    for r in results:
        for h in r['refined_intersections']:
            key=(h['id'],h['segment']);hits.setdefault(key,dict(h,triangle_indices=[]))
            hits[key]['triangle_indices']=sorted(set(hits[key]['triangle_indices'])|set(h['triangle_indices']))
            hits[key]['triangle_count']=len(hits[key]['triangle_indices'])
        for u in r['unresolved']:unknown[u['id']]=u
    result=dict(results[0]);result.update(cross_section_strips=cross.shape[1]-1,
        refined_intersections=list(hits.values()),unresolved=list(unknown.values()),
        lateral_margin_m={'minimum':float(margins.min()),'maximum':float(margins.max())},
        status='Blocked' if hits else ('Unknown' if unknown else 'Verified static envelope clearance'))
    return result


def junction_contact_details(frames,obstacles,report,depth,vehicle_height,margin=0.,tolerance=1e-7):
    """Quantify flagged contact polygons; never erase a reported intersection."""
    original,cross,_=frame_sections(frames,margin);by_id={o['id']:o for o in obstacles};details=[]
    for hit in report['refined_intersections']:
        i=hit['segment']
        if i not in (0,len(frames)-2):continue
        end='start' if i==0 else 'end';at=0 if i==0 else -1;edge=original[at]
        tangent=np.asarray(frames[at]['tangent'],float)*(1 if at==0 else -1)
        outward=tangent.copy();outward[2]=0;outward/=np.linalg.norm(outward)
        lateral=edge[0]-edge[-1];lateral[2]=0;lateral/=np.linalg.norm(lateral)
        tris=by_id[hit['id']]['triangles'][hit['triangle_indices']];points=[]
        for strip in range(cross.shape[1]-1):
            cell=swept_cells(cross[i:i+2,strip:strip+2],depth,vehicle_height)[0]
            for triangle in tris:
                for tet in TETRAS:
                    poly=_clip_triangle_tetra(triangle,cell['vertices'][list(tet)],tolerance)
                    points.extend(poly.tolist())
        if not points:continue
        points=np.unique(np.array(points),axis=0);origin=np.asarray(frames[at]['position']);offset=points-origin
        section_lat=(edge-origin)@lateral;order=np.argsort(section_lat)
        elevations=np.interp(offset@lateral,section_lat[order],edge[order,2])
        distances=[]
        for p in points:
            distances.append(min(np.linalg.norm(p-(a+np.clip((p-a)@(b-a)/((b-a)@(b-a)),0,1)*(b-a))) for a,b in zip(edge,edge[1:])))
        details.append({'id':hit['id'],'kind':hit['kind'],'end':end,'segment':i,'triangle_indices':hit['triangle_indices'],
            'intersection_points_m':points.tolist(),'outward_station_m':[float(np.min(offset@outward)),float(np.max(offset@outward))],
            'lateral_m':[float(np.min(offset@lateral)),float(np.max(offset@lateral))],
            'height_above_section_m':[float(np.min(points[:,2]-elevations)),float(np.max(points[:,2]-elevations))],
            'max_distance_from_section_polyline_m':float(max(distances))})
    return details




P33_BOUNDED_JUNCTION_SOURCES={
    'akina:levels/gameproject_akina_day_dry/main/missiongroup/exported/items.level.json:792':('start',.02),
    'akagi:levels/gameproject_akagi/main/missiongroup/exported/items.level.json:1203':('end',.02),
    'akagi:levels/gameproject_akagi/main/missiongroup/exported/items.level.json:895':('end',.0002),
}
P33_EXACT_SHARED_EDGE_SOURCES={
    'akina:levels/gameproject_akina_day_dry/main/missiongroup/exported/items.level.json:871':'start',
}


def named_obstacles(ids,placements,source_dir=SOURCE_DIR,cache_dir=CACHE):
    """Materialize only independently reported source consumers, not a new search."""
    index=source_index(source_dir,cache_dir);ids=set(ids);rows=[r for r in index['instances'] if r['id'] in ids]
    if len(rows)!=len(ids):raise ValueError('Named source identity absent')
    result=[]
    for pilot in PILOTS:
        pin=index['source_pins'][pilot];matrix=rigid_matrix(placements[pilot])
        with zipfile.ZipFile(pin['archive']) as z:
            for row in rows:
                if row['stage']!=pilot:continue
                out={k:row[k] for k in ('id','kind','metadata')}
                out['bounds']=transformed_bounds(row['source_bounds'],matrix).tolist()
                if row['kind']=='source_terrain':
                    corners=apply_transform(row['source_corners'],matrix);out['triangles']=corners[[[0,1,2],[0,2,3]]]
                else:out['triangles']=apply_transform(local_triangles(z,row['shape'],pin['sha256'],cache_dir),matrix@np.asarray(row['source_matrix']))
                result.append(out)
    return result


def qualify_frame_contacts(raw,frames):
    """Exact road/roadside edge or measured, named sub-2cm source marking lips.

    Cannot waive any station away from the two boundary spans, nonlisted source
    scenery, forest, terrain, or a failed detail measurement. Static only.
    """
    failures=[];accepted=[];lookup={(d['id'],d['segment']):d for d in raw['junction_contact_details']}
    for hit in raw['refined_intersections']:
        d=lookup.get((hit['id'],hit['segment']));valid=False;why=None
        endpoint_ok=bool(d and d['end'] in ('start','end') and hit['segment']==(0 if d['end']=='start' else len(frames)-2))
        if endpoint_ok and P33_EXACT_SHARED_EDGE_SOURCES.get(hit['id'])==d['end']:
            valid=d['max_distance_from_section_polyline_m']<=1e-6;why='Exact named source roadside edge'
        policy=P33_BOUNDED_JUNCTION_SOURCES.get(hit['id'])
        if endpoint_ok and policy and d['end']==policy[0]:
            valid=(max(abs(x) for x in d['outward_station_m'])<=.005 and max(abs(x) for x in d['height_above_section_m'])<=policy[1] and d['max_distance_from_section_polyline_m']<=policy[1]+.005)
            why='Named bounded retained-source marking/ground lip'
        row={'id':hit['id'],'segment':hit['segment'],'measurement':d,'qualification':why if valid else None}
        (accepted if valid else failures).append(row)
    failures.extend(raw['unresolved'])
    return {'schema':'nsjt-p33-frame-contact-qualification/1','status':'Blocked' if failures else 'Verified static envelope with exact/bounded source junction contacts',
        'raw_status':raw['status'],'anticipated_junction_contacts':accepted,'unqualified_intersections':failures,
        'policy':{'station_absolute_m':.005,'named_height_limits_m':P33_BOUNDED_JUNCTION_SOURCES,'exact_roadside_ids':P33_EXACT_SHARED_EDGE_SOURCES},
        'native_tire_contact':'Unknown; new target seams require native low-speed test'}

def triangle_contact_points(a,b,tolerance=1e-7):
    """Exact geometric contact polygon/line after clipping to a triangle prism."""
    a=np.asarray(a,float);b=np.asarray(b,float);normal=np.cross(b[1]-b[0],b[2]-b[0])
    norm=np.linalg.norm(normal)
    if norm<1e-12:return np.empty((0,3))
    normal/=norm;poly=list(a)
    for p,q,r in ((b[0],b[1],b[2]),(b[1],b[2],b[0]),(b[2],b[0],b[1])):
        inward=np.cross(normal,q-p)
        if (r-p)@inward<0:inward=-inward
        inward/=np.linalg.norm(inward);result=[]
        for x,y in zip(poly,poly[1:]+poly[:1]):
            dx,dy=(x-p)@inward,(y-p)@inward;ix,iy=dx>=-tolerance,dy>=-tolerance
            if ix:result.append(x)
            if ix!=iy and abs(dx-dy)>1e-15:result.append(x+(y-x)*np.clip(dx/(dx-dy),0.,1.))
        poly=result
        if not poly:return np.empty((0,3))
    points=[]
    for x,y in zip(poly,poly[1:]+poly[:1]):
        dx,dy=(x-b[0])@normal,(y-b[0])@normal
        if abs(dx)<=tolerance:points.append(x)
        if dx*dy<0:points.append(x+(y-x)*dx/(dx-dy))
    return np.unique(np.asarray(points).reshape(-1,3),axis=0)


def qualify_deck_surface(vertices,faces,obstacles,raw,frames,source_ends):
    by_id={o['id']:o for o in obstacles};generated=np.asarray(vertices)[faces];accepted=[];failed=[]
    for hit in raw['intersections']:
        points=[]
        for gi,si in hit['triangle_pairs']:
            points.extend(triangle_contact_points(generated[gi],by_id[hit['id']]['triangles'][si]).tolist())
        if not points:failed.append(dict(hit,reason='SAT contact could not be independently localized'));continue
        points=np.unique(np.asarray(points),axis=0);possible=[]
        for end,at in [('start',0),('end',-1)]:
            f=frames[at];edge=np.asarray(f.get('cross_section',[f['left'],f['right']]),float)
            distances=[min(np.linalg.norm(p-(a+np.clip((p-a)@(b-a)/((b-a)@(b-a)),0,1)*(b-a))) for a,b in zip(edge,edge[1:])) for p in points]
            if (hit['id']==source_ends[end] or P33_EXACT_SHARED_EDGE_SOURCES.get(hit['id'])==end) and max(distances)<=1e-6:
                possible.append({'end':end,'qualification':'Exact named source road/roadside boundary contact','maximum_distance_m':float(max(distances))});continue
            policy=P33_BOUNDED_JUNCTION_SOURCES.get(hit['id'])
            if not policy or policy[0]!=end:continue
            origin=np.asarray(f['position']);direction=np.asarray(f['tangent'])*(1 if end=='start' else -1);direction[2]=0;direction/=np.linalg.norm(direction)
            lateral=edge[0]-edge[-1];lateral[2]=0;lateral/=np.linalg.norm(lateral);offset=points-origin
            lat=(edge-origin)@lateral;order=np.argsort(lat);height=points[:,2]-np.interp(offset@lateral,lat[order],edge[order,2])
            station=offset@direction
            if max(abs(station))<=.005 and max(abs(height))<=policy[1] and max(distances)<=policy[1]+.005:
                possible.append({'end':end,'qualification':'Named bounded retained-source junction contact',
                                 'outward_station_m':[float(min(station)),float(max(station))],
                                 'height_above_section_m':[float(min(height)),float(max(height))],
                                 'maximum_distance_m':float(max(distances))})
        row={'id':hit['id'],'triangle_pair_count':len(hit['triangle_pairs']),'contact_points_m':points.tolist(),'qualifications':possible}
        (accepted if possible else failed).append(row)
    failed.extend(raw['unresolved'])
    return {'status':'Blocked' if failed else 'Verified generated deck surface with bounded retained-source junction contacts',
            'raw_status':raw['status'],'anticipated_junction_contacts':accepted,'unqualified_intersections':failed,
            'native_tire_contact':'Unknown'}



def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--candidate',required=True);p.add_argument('--placements',required=True);p.add_argument('--output',required=True);p.add_argument('--cache',default=str(CACHE));a=p.parse_args()
    output=Path(a.output)
    if output.exists():raise ValueError('Fresh evidence output required')
    candidate=read(a.candidate);report=evaluate(candidate['frames'],read(a.placements),cache_dir=Path(a.cache),junctions=candidate.get('junctions',()))
    immutable_json(output,report);print(json.dumps({'status':report['status'],'intersections':len(report['refined_intersections']),'unresolved':len(report['unresolved']),'coverage':report['coverage']}))

if __name__=='__main__':main()

