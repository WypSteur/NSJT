"""Independent P3.5R source/native geometry and bounded clearance verifier.

Does not import the compiler transform adapter. Frozen P33 caches are not used
for instance transforms. Local triangle payloads may be reused by source hash.
Forest bounds admit both row/column serialization hypotheses, without choosing
one or claiming that the native Forest convention has been established.
"""
from __future__ import annotations
import argparse, hashlib, itertools, json, math, zipfile
from pathlib import Path
import numpy as np
from p1_geometry import load_scene_records, parse_dae
import p33_clearance as kernels

ROOT=Path(__file__).resolve().parents[1]
DATA=Path(r'D:\NotSoJapanToge_Geodata')
CANDIDATE=DATA/'p33/engineering03/haruna_akagi_3_7500_3301'
SOURCES=Path(r'D:\Initial D The Arcade Map Ports')
STAGES={'akina':'gameproject_akina_day_dry','akagi':'gameproject_akagi'}
PINS={'akina':'77c4c49f70443f873c80d9c72af1a91ca44df4eca89817fd18d6e6d4d27d4b4e',
      'akagi':'8573b3f93ac05dd3aab333a59218518917544c6f3f0ec4fbcf1661bd207ff63f'}
FAILED=DATA/'p35i/release01'
NATIVE=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p35i_runtime01\session_integrated01\runtime\beamng.log')

def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,r):Path(p).write_text(json.dumps(r,indent=2,sort_keys=True,allow_nan=False)+'\n')
def ndjson(b):return [json.loads(x) for x in b.splitlines() if x.strip()]

def stage_matrix(p):
    if p['scale']!=1 or p.get('source_anchor_xy_m',p.get('anchor_xy_m',[0,0]))!=[0,0]:
        raise ValueError('This independent verifier admits only current scale1/origin-anchor placements')
    a=math.radians(p['yaw_degrees']);c,s=math.cos(a),math.sin(a)
    return np.array([[c,-s,0],[s,c,0],[0,0,1.]]),np.asarray(p['translation_xyz_m'],float)

def source_basis(record):
    """Native scene column triplets; identity omission is a retained TSStatic witness."""
    a=np.asarray(record.get('rotationMatrix',np.eye(3).ravel()),float)
    if a.shape!=(9,) or not np.isfinite(a).all():raise ValueError('Invalid source scene basis')
    return a.reshape(3,3).T

def source_points(points,record):
    v=np.asarray(points,float);scale=np.asarray(record.get('scale',[1,1,1]),float)
    return (v*scale)@source_basis(record).T+record.get('position',[0,0,0])

def world_points(points,record,placement):
    r,t=stage_matrix(placement)
    return source_points(points,record)@r.T+t

def corners(bounds):return np.array(list(itertools.product(*zip(*bounds))),float)
def bounds(points):
    v=np.asarray(points).reshape(-1,3);return np.array([v.min(0),v.max(0)])

def forest_matrices(record):
    s=np.asarray(record['rotationMatrix'],float).reshape(3,3)
    return (s,s.T) # hypotheses only; source authored numbers/scales remain intact

def forest_bounds(local_bounds,record,placement):
    r,t=stage_matrix(placement);v=corners(local_bounds)*record['scale']
    return bounds(np.concatenate([(v@a.T+record['pos'])@r.T+t for a in forest_matrices(record)]))

def projection_heights(point,triangles):
    """Vertical origin projection, not tree-trunk/collision identification."""
    tris=np.asarray(triangles);a,b,c=tris[:,0],tris[:,1],tris[:,2]
    u=b[:,:2]-a[:,:2];v=c[:,:2]-a[:,:2];w=np.asarray(point)[:2]-a[:,:2]
    det=u[:,0]*v[:,1]-u[:,1]*v[:,0];valid=np.abs(det)>1e-7
    x=np.divide(w[:,0]*v[:,1]-v[:,0]*w[:,1],det,out=np.full(len(det),-99.),where=valid)
    y=np.divide(u[:,0]*w[:,1]-w[:,0]*u[:,1],det,out=np.full(len(det),-99.),where=valid)
    hit=valid&(x>=-1e-7)&(y>=-1e-7)&(x+y<=1+1e-7)
    return (a[:,2]+x*(b[:,2]-a[:,2])+y*(c[:,2]-a[:,2]))[hit]

def triangle_payload(z,member,cache):
    if member not in cache:
        d=parse_dae(z.read(member));parts=[]
        for inst in d['instances']:
            for primitive in d['geometries'][inst['geometry_id']]['primitives']:
                tri=primitive['triangles']
                if len(tri):
                    m=np.asarray(inst['matrix']);parts.append((tri.reshape(-1,3)@m[:3,:3].T+m[:3,3]).reshape(-1,3,3))
        if not parts:raise ValueError('No supported instantiated triangles: '+member)
        cache[member]=np.concatenate(parts)
    return cache[member]

def index_sources(placements):
    catalog=load(ROOT/'reports/p1/pilot_geometry_catalog.json')
    policy=load(ROOT/'reports/p25r_circles/final01/evidence.local.json')['candidates']
    import p25r_background_policy
    excluded={(c['stage'],c['source_reference']) for c in policy if c['generated_name'] in p25r_background_policy.PINS}
    rows=[];coverage={'scene_records':0,'tsstatic':0,'forest':0,'excluded_shells':0,'hidden_noncolliders':0,'terrain_replaced_by_planes':0,'unsupported':[]}
    for stage,sid in STAGES.items():
        path=SOURCES/(sid+'.zip')
        if digest(path)!=PINS[stage]:raise ValueError('Original archive changed')
        cat=next(x for x in catalog['stages'] if x['stage_id']==sid)
        assets={a['member'].lower():a for a in cat['assets']}
        with zipfile.ZipFile(path) as z:
            members={n.lower():n for n in z.namelist()}
            for src in load_scene_records(z):
                coverage['scene_records']+=1
                identity=src['_member']+':'+str(src['_line'])
                if src['class']=='TerrainBlock':coverage['terrain_replaced_by_planes']+=1
                if src['class']!='TSStatic':continue
                coverage['tsstatic']+=1
                if (stage,identity) in excluded:coverage['excluded_shells']+=1;continue
                if src.get('hidden') is True and src.get('collisionType')=='None':coverage['hidden_noncolliders']+=1;continue
                shape=src['shapeName'].lstrip('/').lower();asset=assets[shape]
                b=asset.get('local_instantiated_bounds')
                if not b:coverage['unsupported'].append(stage+':'+identity);continue
                local=np.array([b['min_xyz'],b['max_xyz']])
                rows.append({'id':stage+':'+identity,'stage':stage,'kind':'source_scenery' if src.get('collisionType')=='None' else 'source_collision',
                             'source':src,'shape':members[shape],'bounds':bounds(world_points(corners(local),src,placements[stage])),
                             'asymmetric_basis':bool(np.max(np.abs(source_basis(src)-source_basis(src).T))>1e-6)})
            defs=json.loads(z.read(members[('levels/'+sid+'/art/forest/manageditemdata.json').lower()]))
            for member in sorted(n for n in z.namelist() if n.endswith('.forest4.json')):
                for line,src in enumerate(ndjson(z.read(member)),1):
                    coverage['forest']+=1;shape=defs[src['type']]['shapeFile'].lstrip('/').lower();b=assets[shape]['local_instantiated_bounds']
                    rows.append({'id':stage+':'+member+':'+str(line),'stage':stage,'kind':'source_forest','source':src,'shape':members[shape],
                                 'bounds':forest_bounds([b['min_xyz'],b['max_xyz']],src,placements[stage]),'asymmetric_basis':False})
    if coverage['scene_records']!=2448 or coverage['tsstatic']!=2362 or coverage['forest']!=69337 or coverage['excluded_shells']!=8:
        raise ValueError('Complete retained source coverage changed')
    return rows,coverage

def obstacles(rows,query_boxes,placements,triangle_cache):
    q=np.asarray(query_boxes);chosen=[row for row in rows if np.any(np.all(q[:,1]>=row['bounds'][0],axis=1)&np.all(q[:,0]<=row['bounds'][1],axis=1))]
    output=[]
    for stage,sid in STAGES.items():
        r,t=stage_matrix(placements[stage])
        with zipfile.ZipFile(SOURCES/(sid+'.zip')) as z:
            cache=triangle_cache.setdefault(stage,{})
            for row in chosen:
                if row['stage']!=stage:continue
                base={k:row[k] for k in ('id','kind')};base['bounds']=row['bounds'];base['metadata']={'source_shape':row['shape']}
                try:tri=triangle_payload(z,row['shape'],cache)
                except (ValueError,KeyError) as e:output.append(dict(base,unknown=str(e)));continue
                if row['kind']=='source_forest':
                    for label,a in zip(('row_hypothesis','column_hypothesis'),forest_matrices(row['source'])):
                        output.append(dict(base,id=base['id']+':'+label,triangles=(tri*row['source']['scale']@a.T+row['source']['pos'])@r.T+t))
                else:output.append(dict(base,triangles=world_points(tri,row['source'],placements[stage])))
    return output

def parking(placements,rows,out):
    """Same source consumers, 100m road-centroid / 60m forest filter as failure review."""
    records=load(ROOT/'build/p24r_akina/release03/manifests/scene.json')['objects']
    names={x['source']:x['generated_name'] for x in records}
    obs=[json.loads(line.split('P35I_OBSERVATION|',1)[1]) for line in NATIVE.read_text(encoding='utf8').splitlines() if 'P35I_OBSERVATION|' in line]
    native={x['id']:x for x in obs if x.get('kind')=='object'}
    spawn=np.array([-7634.167536534955,2028.547123957046,665.180603])
    r,t=stage_matrix(placements['akina']);srcspawn=(spawn-t)@r
    triangles={'source':[],'failed':[],'corrected':[]};details=[];cache={}
    with zipfile.ZipFile(SOURCES/(STAGES['akina']+'.zip')) as z:
        for row in rows:
            a=row['source']
            if row['stage']!='akina' or row['kind']!='source_collision' or a.get('collisionType')!='Visible Mesh Final' or 'road_' not in a.get('shapeName','').lower():continue
            ref=a['_member']+':'+str(a['_line']);name=names[ref];n=native.get(name)
            if not n:continue
            tri=triangle_payload(z,row['shape'],cache);src=source_points(tri,a);corrected=src@r.T+t
            tr=n['transform'];b=np.asarray(tr['columns'][:3]).T
            failed=(tri*np.asarray(tr['scale']))@b.T+tr['position']
            mask=np.linalg.norm(failed.mean(1)[:,:2]-spawn[:2],axis=1)<100
            if not np.any(mask):continue
            for key,value in [('source',src),('failed',failed),('corrected',corrected)]:triangles[key].append(value[mask])
            details.append({'id':row['id'],'shape':row['shape'],'triangles_selected':int(mask.sum()),
                'failed_vertex_max_displacement_m':float(np.max(np.linalg.norm(failed-corrected,axis=2))),
                'corrected_source_rigid_residual_m':float(np.max(np.abs((corrected-t)@r-src)))})
    triangles={k:np.concatenate(v) for k,v in triangles.items()};near=[];counts={k:0 for k in triangles}
    np.savez_compressed(out/'parking_road_triangles.npz',**triangles)
    for row in rows:
        if row['stage']!='akina' or row['kind']!='source_forest':continue
        src=row['source'];p=np.asarray(src['pos'])@r.T+t
        if np.linalg.norm(p[:2]-spawn[:2])>60:continue
        hits={}
        for key,tri in triangles.items():
            pos=np.asarray(src['pos']) if key=='source' else p
            zs=projection_heights(pos,tri);accepted=zs[np.abs(zs-pos[2])<=3]
            hits[key]=accepted.tolist();counts[key]+=bool(len(accepted))
        near.append({'id':row['id'],'source_pos_m':src['pos'],'world_pos_m':p.tolist(),'projection_heights_within_3m':hits,
                     'bounds_road_aabb_nominations':sum(bool(np.all(row['bounds'][1]>=b[0]) and np.all(row['bounds'][0]<=b[1])) for b in [bounds(triangles['corrected'])])})
    if counts['source']!=counts['corrected']:raise ValueError('Rigid source/forest projection invariance failed')
    report={'schema':'nsjt-p35r-parking-regression/1','filter':{'forest_origin_radius_xy_m':60,'road_triangle_centroid_radius_xy_m':100,'origin_road_height_tolerance_m':3},
            'spawn_world_m':spawn.tolist(),'spawn_source_m':srcspawn.tolist(),'road_objects':details,'forest_examined':len(near),
            'origin_projection_counts':counts,'forest':near,
            'introduced_origin_projection_count_removed':counts['failed']-counts['corrected'],
            'native_forest_orientation':'Unknown; projections use origins only; conservative item bounds admit both interpretations',
            'native_corrected_driving':'Unknown; no launch'}
    save(out/'parking_regression.json',report)
    import matplotlib;matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    fig,axes=plt.subplots(1,3,figsize=(16,6),constrained_layout=True)
    for ax,key,title,origin in zip(axes,triangles,('Original source frame','Failed native-equivalent scene','Corrected intended native scene'),(srcspawn,spawn,spawn)):
        tri=triangles[key];ax.add_collection(PolyCollection(tri[:,:,:2]-origin[:2],facecolor='#777777',edgecolor='none',alpha=.7))
        for f in near:
            p=np.asarray(f['source_pos_m'] if key=='source' else f['world_pos_m'])-origin
            hit=bool(f['projection_heights_within_3m'][key]);ax.scatter(p[0],p[1],s=9,color='#d7191c' if hit else '#208944')
        ax.scatter(0,0,marker='*',s=120,color='#164ba0');ax.set_title(title+'\n'+str(counts[key])+' origins on road within 3m elevation')
        ax.set_xlim(-65,65);ax.set_ylim(-65,65);ax.set_aspect('equal');ax.set_xlabel('X relative to spawn (m)');ax.set_ylabel('Y relative to spawn (m)');ax.grid(alpha=.2)
    fig.suptitle('Akina Parking: identical source forest placements; no vegetation removed')
    fig.savefig(out/'parking_before_after.png',dpi=150);plt.close(fig)
    return report

def parking_details(output):
    """Actual all-detail Forest shape/road contacts under both admitted bases.

    Includes leaf cards and grass, not only collision or the screenshot trunk.
    Native Forest effective orientation and LOD/collision choice stay Unknown.
    """
    out=Path(output)
    if out.exists():raise ValueError('Fresh output directory required')
    out.mkdir(parents=True);placements=load(CANDIDATE/'placements.json');rows,_=index_sources(placements)
    origins=parking(placements,rows,out);identities={f['id'] for f in origins['forest']}
    r,t=stage_matrix(placements['akina']);cache={};all_obstacles={key:[] for key in ('source','failed','corrected')}
    with np.load(out/'parking_road_triangles.npz') as d:roads={key:d[key] for key in d.files}
    candidates=[]
    with zipfile.ZipFile(SOURCES/(STAGES['akina']+'.zip')) as z:
        for row in rows:
            if row['id'] not in identities:continue
            src=row['source'];shape=triangle_payload(z,row['shape'],cache)
            for label,a in zip(('row_hypothesis','column_hypothesis'),forest_matrices(src)):
                local=shape*src['scale']@a.T+src['pos'];world=local@r.T+t
                for key,tri in [('source',local),('failed',world),('corrected',world)]:
                    b=bounds(tri);rt=roads[key];lo,hi=rt.min(1),rt.max(1)
                    count=int(np.sum(np.all(hi>=b[0],axis=1)&np.all(lo<=b[1],axis=1)))
                    if count:
                        candidates.append({'source':row['id'],'scenario':key,'forest_basis_hypothesis':label,'actual_shape_bounds_m':b.tolist(),'road_triangle_bounds_nominations':count})
                        all_obstacles[key].append({'id':row['id']+':'+label,'kind':'forest_all_detail_geometry','bounds':b,'triangles':tri})
    reports={};summary={}
    for key,tri in roads.items():
        vertices=tri.reshape(-1,3);faces=np.arange(len(vertices)).reshape(-1,3)
        raw=kernels.check_generated_triangles(vertices,faces,all_obstacles[key]);save(out/(key+'_forest_shape_contacts.json'),raw)
        reports[key]=raw;summary[key]={'bounds_candidate_items':len(all_obstacles[key]),'shape_contact_items':len(raw['intersections']),
                                     'triangle_pairs':sum(len(x['triangle_pairs']) for x in raw['intersections'])}
    source_ids={x['id'] for x in reports['source']['intersections']};corrected_ids={x['id'] for x in reports['corrected']['intersections']}
    failed_ids={x['id'] for x in reports['failed']['intersections']}
    if source_ids!=corrected_ids:raise ValueError('Rigid all-detail tree/road contact identity invariance failed')
    result={'schema':'nsjt-p35r-parking-actual-forest-shape/1','summary':summary,
            'introduced_failed_contact_identities':sorted(failed_ids-source_ids),'source_contacts_retained_corrected':sorted(source_ids),
            'source_corrected_contact_identity_sets_equal':True,'bounds_candidates':candidates,
            'scope':'Actual authored all-detail triangles including foliage/grass; two explicitly separate source-basis hypotheses. Not native Forest orientation/LOD/collision proof or screenshot tree identification.',
            'native_driving':'Unknown; no game launch'}
    save(out/'forest_shape_contact_summary.json',result);return {k:v for k,v in result.items() if k not in ('bounds_candidates','introduced_failed_contact_identities','source_contacts_retained_corrected')}

def run(output):
    out=Path(output)
    if out.exists():raise ValueError('Fresh output directory required')
    out.mkdir(parents=True);placements=load(CANDIDATE/'placements.json');rows,coverage=index_sources(placements)
    np.savez_compressed(out/'independent_bounds.npz',bounds=np.array([x['bounds'] for x in rows]),ids=np.array([x['id'] for x in rows]))
    park=parking(placements,rows,out);candidate=load(CANDIDATE/'candidate.json');frames=candidate['frames'];cache={}
    # Nominate every full-width frame cell, then exact all-detail geometry. The
    # inherited numerical SAT kernels have no source transform responsibilities.
    station=np.array([f.get('distance_m',f.get('chainage_m',i)) for i,f in enumerate(frames)])
    ramp=.5*np.minimum(1,np.minimum(station-station[0],station[-1]-station)/40.)
    _,cross,_=kernels.frame_sections(frames,.5)
    boxes=[[c.min(0)-[0,0,.4],c.max(0)+[0,0,2.5]] for c in [cross[i:i+2].reshape(-1,3) for i in range(len(cross)-1)]]
    obs=obstacles(rows,boxes,placements,cache)
    raw=kernels.check_frames(frames,obs,.4,2.5,ramp,junctions=candidate.get('junctions',()))
    raw['junction_contact_details']=kernels.junction_contact_details(frames,obs,raw,.4,2.5,ramp)
    qualified=kernels.qualify_frame_contacts(raw,frames)
    save(out/'road_envelope_raw.json',raw);save(out/'road_envelope_qualification.json',qualified)
    surfaces={}
    for label,path in [('road',CANDIDATE/'geometry.npz'),('landscape',DATA/'p33/landscape03/terrain_geometry.npz')]:
        with np.load(path) as data:v=data['vertices'];f=data['triangles']
        tris=v[f];q=[]
        for i in range(0,len(tris),128):q.append([tris[i:i+128].min((0,1)),tris[i:i+128].max((0,1))])
        o=obstacles(rows,q,placements,cache);report=kernels.check_generated_triangles(v,f,o)
        report['input_sha256']=digest(path);report['triangle_count']=len(f)
        save(out/(label+'_surface_raw.json'),report)
        surfaces[label]={'status':report['status'],'intersections':len(report['intersections']),'unresolved':len(report['unresolved']),'triangles':len(f)}
    summary={'schema':'nsjt-p35r-clearance-requalification/1','coverage':coverage,
             'corrected_scene_basis':'Source column triplets decoded independently; world basis R @ S.T; scale applied locally before basis',
             'forest_orientation_scope':'Union of row and column hypotheses, not native Forest contract proof',
             'source_collision_objects':sum(x['kind']=='source_collision' for x in rows),
             'source_scenery_objects':sum(x['kind']=='source_scenery' for x in rows),
             'asymmetric_scenery_bases':sum(x['asymmetric_basis'] for x in rows),
             'parking_origin_counts':park['origin_projection_counts'],'road_envelope':qualified['status'],'surfaces':surfaces,
             'native_driving':'Unknown; no staging or game launch',
             'source_hashes':PINS,'old_clearance_cache_used':False}
    save(out/'summary.json',summary);return summary

def supplement(output):
    """Additional whole-stage bounds and actual unchanged planar payload checks."""
    out=Path(output)
    if out.exists():raise ValueError('Fresh output directory required')
    out.mkdir(parents=True);placements=load(CANDIDATE/'placements.json');rows,coverage=index_sources(placements)
    from shapely.geometry import box
    from shapely.strtree import STRtree
    groups={s:[row for row in rows if row['stage']==s] for s in STAGES}
    b=np.array([x['bounds'] for x in groups['akagi']]);tree=STRtree([box(v[0,0],v[0,1],v[1,0],v[1,1]) for v in b])
    raw=remaining=discharged=0;examples=[];sky={};cache={}
    # Huge sky geometry is refined by its actual source triangle AABBs. No
    # source triangles are removed or rescaled to make stages appear disjoint.
    for stage,sid in STAGES.items():
        with zipfile.ZipFile(SOURCES/(sid+'.zip')) as z:
            for row in groups[stage]:
                if 'skybox' not in row.get('shape','').lower():continue
                tri=world_points(triangle_payload(z,row['shape'],cache),row['source'],placements[stage])
                sky[row['id']]=(tri.min(1),tri.max(1))
    def sky_meets(row,bounds_):
        if row['id'] not in sky:return True
        lo,hi=sky[row['id']];return bool(np.any(np.all(hi>=bounds_[0],axis=1)&np.all(lo<=bounds_[1],axis=1)))
    for a in groups['akina']:
        indices=tree.query(box(a['bounds'][0,0],a['bounds'][0,1],a['bounds'][1,0],a['bounds'][1,1]))
        indices=indices[(b[indices,1,2]>=a['bounds'][0,2])&(b[indices,0,2]<=a['bounds'][1,2])];raw+=len(indices)
        for j in indices:
            other=groups['akagi'][j]
            if not sky_meets(a,other['bounds']) or not sky_meets(other,a['bounds']):discharged+=1;continue
            remaining+=1
            if len(examples)<100:examples.append({'a':a['id'],'b':other['id'],'a_kind':a['kind'],'b_kind':other['kind']})
    overlap={'schema':'nsjt-p35r-stage-overlap/1','coverage':coverage,'raw_bounds_candidate_pairs':raw,
             'sky_triangle_bounds_discharged':discharged,'remaining_candidate_pairs':remaining,'examples':examples,
             'status':'Unknown conservative bounds contacts' if remaining else 'Verified conservative stage separation under both admitted Forest conventions',
             'forest_native_rotation':'Unknown; two-hypothesis envelope is not native orientation verification',
             'stage_bounds_m':{s:[np.min([r['bounds'][0] for r in group],axis=0).tolist(),np.max([r['bounds'][1] for r in group],axis=0).tolist()] for s,group in groups.items()}}
    save(out/'stage_overlap.json',overlap)
    manifest=load(DATA/'p35/planar01/manifest.json');equiv=load(DATA/'p35/planar01/geometry_equivalence.json');planes=[]
    for stage in STAGES:
        scene=next(s for s in manifest['scenes'] if s['name']=='p35_'+stage+'_terrain_planar_v1')
        name=scene['shapeName'].lstrip('/');path=DATA/'p35/planar01'/manifest['files'][name]['relative_file']
        r,t=stage_matrix(placements[stage])
        d=parse_dae(path.read_bytes());tri=[]
        for inst in d['instances']:
            m=np.asarray(inst['matrix'])
            for primitive in d['geometries'][inst['geometry_id']]['primitives']:
                points=primitive['triangles']
                if len(points):tri.append((points@m[:3,:3].T+m[:3,3])*np.asarray(scene['scale'])@r.T+scene['position'])
        triangles=np.concatenate(tri);actual=np.unique(triangles.reshape(-1,3),axis=0)
        expected=np.asarray(equiv[stage]['corners_world_m']);error=max(min(np.linalg.norm(v-p) for p in actual) for v in expected)
        n=np.cross(triangles[0,1]-triangles[0,0],triangles[0,2]-triangles[0,0]);n/=np.linalg.norm(n)
        nominees=[row for row in rows if np.all(row['bounds'][1]>=bounds(actual)[0]) and np.all(row['bounds'][0]<=bounds(actual)[1])]
        obs=obstacles(nominees,[bounds(actual)],placements,{}) if nominees else []
        surface_check=kernels.check_generated_triangles(triangles.reshape(-1,3),np.arange(triangles.size//3).reshape(-1,3),obs)
        generated_checks={}
        for label,gpath in [('road',CANDIDATE/'geometry.npz'),('landscape',DATA/'p33/landscape03/terrain_geometry.npz')]:
            with np.load(gpath) as data:gv,gf=data['vertices'],data['triangles']
            gt=gv[gf];hit=np.all(gt.max(1)>=bounds(actual)[0],axis=1)&np.all(gt.min(1)<=bounds(actual)[1],axis=1)
            generated_checks[label]={'actual_triangle_aabb_nominations':int(hit.sum()),'geometry_sha256':digest(gpath)}
            if np.any(hit):raise ValueError('Planar/generated corridor triangle bounds require explicit intersection refinement')
        record={'stage':stage,'shape_sha256':digest(path),'triangles':len(triangles),'unique_vertices':len(actual),'actual_corners_world_m':actual.tolist(),
                'max_expected_corner_residual_m':float(error),'unit_normal':n.tolist(),'bounds_source_candidates':len(nominees),
                'candidate_kinds':{kind:sum(row['kind']==kind for row in nominees) for kind in ('source_forest','source_collision','source_scenery')},
                'source_surface_refinement':surface_check,'generated_corridor_separation':generated_checks,
                'native_contact':'Unknown; finite open two-triangle surface unchanged; no slab added'}
        if error>1e-7 or len(actual)!=4 or n[2]<.999999:raise ValueError('Actual serialized plane geometry does not preserve approved intended surface')
        planes.append(record)
    save(out/'planar_payload_geometry.json',{'schema':'nsjt-p35r-independent-planar-geometry/1','planes':planes})
    return {'stage_overlap':overlap['status'],'remaining_bounds_pairs':remaining,'planes':len(planes)}

def qualify(output,raw_directory):
    """Re-localize every actual corrected-source surface contact; no old waiver."""
    out=Path(output)
    if out.exists():raise ValueError('Fresh output directory required')
    out.mkdir(parents=True);raw_directory=Path(raw_directory)
    placements=load(CANDIDATE/'placements.json');rows,coverage=index_sources(placements)
    candidate=load(CANDIDATE/'candidate.json');frames=candidate['frames']
    source_ends={j['end']:j['obstacle_id'] for j in candidate['junctions']};results={}
    for label,path in [('road',CANDIDATE/'geometry.npz'),('landscape',DATA/'p33/landscape03/terrain_geometry.npz')]:
        raw=load(raw_directory/(label+'_surface_raw.json'));ids={x['id'] for x in raw['intersections']}
        nominated=[x for x in rows if x['id'] in ids]
        if len(nominated)!=len(ids):raise ValueError('Corrected contact source identity unresolved')
        q=[bounds(np.concatenate([x['bounds'] for x in nominated]))]
        obs=obstacles(nominated,q,placements,{})
        with np.load(path) as d:v,f=d['vertices'],d['triangles']
        result=kernels.qualify_deck_surface(v,f,obs,raw,frames,source_ends)
        result.update(raw_report_sha256=digest(raw_directory/(label+'_surface_raw.json')),geometry_sha256=digest(path),
                      source_endpoints=source_ends,source_transform_evidence='Recomputed from original column triplets, not earlier instance cache')
        save(out/(label+'_surface_qualified.json'),result)
        results[label]={'status':result['status'],'unqualified':len(result['unqualified_intersections']),
                        'boundary_objects':len(result['anticipated_junction_contacts'])}
    save(out/'summary.json',results);return results

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--supplement',action='store_true');p.add_argument('--qualify',type=Path);p.add_argument('--parking-details',action='store_true');args=p.parse_args()
    print(json.dumps(parking_details(args.output) if args.parking_details else qualify(args.output,args.qualify) if args.qualify else (supplement if args.supplement else run)(args.output)))
