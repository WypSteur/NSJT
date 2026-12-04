"""Post-Forest-witness independent source/packaged-geometry QA for P3.5R.

Reads original source column vectors directly. No compiler transform imports,
no former row-major instance cache, and no game or profile writes.
"""
import argparse, collections, hashlib, json, math, zipfile
from pathlib import Path
import numpy as np
from shapely.geometry import Point, MultiPoint
from p1_geometry import load_scene_records
import p35r_geometry as numerical

ROOT=Path(__file__).resolve().parents[1]
DATA=numerical.DATA
BASE=ROOT/'build/p31_lod_fix/release01/not_so_japan_toge.zip'
WITNESS=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p35r_forest02\session_witness01')

def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def jd(path,value):Path(path).write_text(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n')
def lines(payload):return [json.loads(x) for x in payload.splitlines() if x.strip()]

def verify_contract_binding(package,contract):
    """Reject stale or unrelated geometry/diagnostic pairing before output."""
    package=Path(package);actual=sha(package)
    if contract.get('source_package_sha256')!=actual:raise ValueError('Diagnostic contract does not bind the exact package SHA-256')
    manifest=package.parent/'manifest.json'
    if contract.get('source_package_manifest_sha256')!=sha(manifest):raise ValueError('Diagnostic contract does not bind the exact package manifest SHA-256')
    if read(manifest).get('package_sha256')!=actual:raise ValueError('Actual package does not match its release manifest')
    return actual

def basis(serialized):
    a=np.asarray(serialized,float)
    if a.shape!=(9,) or not np.isfinite(a).all():raise ValueError('Nine native column coefficients required')
    return np.column_stack((a[:3],a[3:6],a[6:]))

def yaw(p):
    if p['scale']!=1 or p.get('source_anchor_xy_m')!=[0,0]:raise ValueError('Current origin-anchor rigid contract required')
    a=math.radians(p['yaw_degrees']);c,s=math.cos(a),math.sin(a)
    return np.array([[c,-s,0],[s,c,0],[0,0,1.]]),np.asarray(p['translation_xyz_m'])

def actual_points(v,scene):
    return np.asarray(v)*scene.get('scale',[1,1,1])@basis(scene.get('rotationMatrix',np.eye(3).ravel())).T+scene.get('position',[0,0,0])

def verify_forest_row(source,actual,canonical,p):
    r,t=yaw(p);expected_pos=np.asarray(source['pos'])@r.T+t
    expected_basis=r@basis(source['rotationMatrix'])
    position_error=float(np.max(np.abs(expected_pos-actual['pos'])))
    basis_error=float(np.max(np.abs(expected_basis-basis(actual['rotationMatrix']))))
    if position_error>1e-10 or basis_error>1e-13:raise ValueError('Packaged forest rigid transform mismatch')
    for field in set(source)|set(actual)|set(canonical):
        if field in ('pos','rotationMatrix','type'):continue
        if actual.get(field)!=source.get(field) or (field in actual)!=(field in source):raise ValueError('Forest original metadata changed: '+field)
    if actual['type']!=canonical['type']:raise ValueError('Canonical forest type changed')
    return position_error,basis_error

def boundary_segments(triangles):
    tri=np.asarray(triangles);coordinates={};counter=collections.Counter()
    for a,b,c in tri:
        for p,q in ((a,b),(b,c),(c,a)):
            pk=tuple(np.round(p,8));qk=tuple(np.round(q,8));key=tuple(sorted((pk,qk)))
            counter[key]+=1;coordinates[key]=(p,q)
    return np.array([coordinates[key] for key,n in counter.items() if n==1])

def boundary_residual(points,segments):
    if not len(segments):raise ValueError('No source boundary edges')
    segments=np.asarray(segments,float)
    a,b=segments[:,0],segments[:,1];v=b-a;length=np.sum(v*v,axis=1);answer=[]
    for p in np.asarray(points):
        ratio=np.divide(np.sum((p-a)*v,axis=1),length,out=np.zeros_like(length),where=length>1e-20)
        near=a+np.clip(ratio,0,1)[:,None]*v;answer.append(float(np.min(np.linalg.norm(near-p,axis=1))))
    return answer

def inspect(package,contract_path,output):
    package=Path(package);contract_path=Path(contract_path);output=Path(output)
    if output.exists():raise ValueError('Fresh independent QA output required')
    contract=read(contract_path);package_sha=verify_contract_binding(package,contract)
    output.mkdir(parents=True);p=numerical.load(numerical.CANDIDATE/'placements.json')
    witness=read(WITNESS/'forest_result.local.json')
    if witness.get('status')!='Passed' or witness.get('convention')!='column' or len(witness['comparisons'])!=6:
        raise ValueError('Measured native column Forest witness required')
    if any(not row['correct_candidate_passed'] or not row['wrong_candidate_rejected'] for row in witness['comparisons']):
        raise ValueError('Forest witness must reject wrong candidates')
    modes=set.intersection(*(set(row['scale_modes_matching']) for row in witness['comparisons']))
    if modes!={'unscaled'} or read(WITNESS/'exit.local.json').get('ExitCode')!=0:
        raise ValueError('Native Forest unscaled basis/normal exit evidence required')
    report={'schema':'nsjt-p35ri-independent-geometric-qa/2','package':str(package),'package_sha256':package_sha,
            'contract_sha256':sha(contract_path),'forest_native_witness_sha256':sha(WITNESS/'forest_result.local.json'),
            'forest_native_exit_sha256':sha(WITNESS/'exit.local.json'),
            'contract_package_and_release_manifest_exact_hash_binding_verified':True,
            'game_launched':False,'original_source_transform_cache_used':False}
    catalog=read(ROOT/'reports/p1/pilot_geometry_catalog.json');old_forest=read(DATA/'p35i/release01/forest_manifest.json')
    source_rows={};geometry_rows=[];worldbounds=[];labels=[];forest_total=0;errors=[0.,0.];forestfiles=[]
    with zipfile.ZipFile(package) as pack,zipfile.ZipFile(BASE) as baseline:
        forest_definitions='levels/not_so_japan_toge/art/forest/managedItemData.json'
        if pack.read(forest_definitions)!=baseline.read(forest_definitions):raise ValueError('Accepted forest type-to-mesh/physical/wind definition changed')
        canonical_forest_files={row['canonical_member'] for row in old_forest}
        if {name for name in pack.namelist() if name.endswith('.forest4.json')}!=canonical_forest_files:
            raise ValueError('Unexpected or missing packaged Forest placement file')
        scene=[row for n in pack.namelist() if n.endswith('/items.level.json') for row in lines(pack.read(n))]
        actual={row['name']:row for row in scene};shape_cache={}
        if len(actual)!=len(scene):raise ValueError('Duplicate scene identity')
        for stage,sid in numerical.STAGES.items():
            archive=numerical.SOURCES/(sid+'.zip')
            if sha(archive)!=numerical.PINS[stage]:raise ValueError('Original source archive changed')
            cat=next(s for s in catalog['stages'] if s['stage_id']==sid);assets={a['member'].lower():a for a in cat['assets']}
            mapping=read(ROOT/('build/p24r_akina/release03/manifests/scene.json' if stage=='akina' else 'build/p25_combined/release03/manifests/akagi_scene.json'))
            names={row['source']:row['generated_name'] for row in mapping['objects']}
            r,t=yaw(p[stage])
            with zipfile.ZipFile(archive) as sourcezip:
                if {n for n in sourcezip.namelist() if n.endswith('.forest4.json')}!={row['source'] for row in old_forest if row['stage']==stage}:
                    raise ValueError('Original Forest source file not accounted for')
                srcrows=load_scene_records(sourcezip);source_rows[stage]={row['_member']+':'+str(row['_line']):row for row in srcrows}
                for ref,src in source_rows[stage].items():
                    if src['class']!='TSStatic':continue
                    name=names[ref]
                    if name not in actual:continue # approved shells accounted by release disposition QA
                    generated=actual[name];b0=basis(src.get('rotationMatrix',np.eye(3).ravel()));expected=r@b0
                    if not np.allclose(expected,basis(generated['rotationMatrix']),rtol=0,atol=1e-13):raise ValueError('Source TSStatic native basis mismatch: '+name)
                    if generated.get('scale')!=src.get('scale'):raise ValueError('Authored source scale/omission changed')
                    position=np.asarray(src.get('position',[0,0,0]))@r.T+t
                    if not np.allclose(generated['position'],position,rtol=0,atol=1e-10):raise ValueError('Source TSStatic position mismatch')
                    if generated.get('collisionType')!=src.get('collisionType') or ('collisionType' in generated)!=('collisionType' in src):raise ValueError('Collision field/omission changed')
                    shape=src['shapeName'].lstrip('/').lower();local=assets[shape]['local_instantiated_bounds'];corners=numerical.corners([local['min_xyz'],local['max_xyz']])
                    bounds_=numerical.bounds(actual_points(corners,generated))
                    if src.get('collisionType')!='None':
                        worldbounds.append(bounds_);labels.append(name)
                    geometry_rows.append({'id':name,'stage':stage,'source':ref,'kind':'TSStatic','shape':generated['shapeName'],
                                          'bounds_m':bounds_.tolist(),'source_collisionType':src.get('collisionType','<omitted>')})
                for file in old_forest:
                    if file['stage']!=stage:continue
                    originals=lines(sourcezip.read(file['source']));out=lines(pack.read(file['canonical_member']));canon=lines(baseline.read(file['canonical_member']))
                    if len(originals)!=len(out) or len(out)!=file['count'] or len(canon)!=len(out):raise ValueError('Forest file coverage mismatch')
                    # Map canonical type to original shape through actual source ForestItemData.
                    definition_member=next(n for n in sourcezip.namelist() if n.lower()=='levels/'+sid+'/art/forest/manageditemdata.json')
                    definitions=json.loads(sourcezip.read(definition_member))
                    for i,(a,b,c) in enumerate(zip(originals,out,canon),1):
                        ep,eb=verify_forest_row(a,b,c,p[stage]);errors[0]=max(errors[0],ep);errors[1]=max(errors[1],eb)
                        shape=definitions[a['type']]['shapeFile'].lstrip('/').lower();lb=assets[shape]['local_instantiated_bounds'];corners=numerical.corners([lb['min_xyz'],lb['max_xyz']])
                        points=corners*b['scale']@basis(b['rotationMatrix']).T+b['pos'];worldbounds.append(numerical.bounds(points));labels.append(stage+':'+file['source']+':'+str(i));forest_total+=1
                    forestfiles.append({'stage':stage,'source':file['source'],'canonical':file['canonical_member'],'count':len(out),
                                        'source_sha256':hashlib.sha256(sourcezip.read(file['source'])).hexdigest(),
                                        'packaged_sha256':hashlib.sha256(pack.read(file['canonical_member'])).hexdigest()})
        if forest_total!=69337 or len(geometry_rows)!=2354:raise ValueError('Complete stage coverage changed')
        jd(output/'source_scene_geometry.json',{'records':geometry_rows,'source_TSStatic_retained':len(geometry_rows),
             'expected_source_native_basis':'R_stage @ columns(original_source_rotationMatrix)',
             'authored_scales_and_collision_omissions_preserved':True})
        jd(output/'forest_source_comparison.json',{'count':forest_total,'files':forestfiles,'max_position_error_m':errors[0],'max_basis_component_error':errors[1],
             'native_basis_convention':'Column triplets; measured source reference/correct/wrong witness','all_original_scale_ctxid_and_other_metadata_preserved':True,
             'canonical_type_relationships_unchanged':True,'accepted_forest_definition_payload_unchanged':True,
             'all_original_forest_files_accounted_for':True,'no_extra_packaged_forest_files':True})
        # Actual plane payloads and actual scene bases; do not use compiler corner predictions.
        planes=[]
        for stage in numerical.STAGES:
            row=actual['p35_'+stage+'_terrain_planar_v1'];tris=numerical.triangle_payload(pack,row['shapeName'].lstrip('/'),shape_cache)
            world=actual_points(tris,row);corners=np.unique(world.reshape(-1,3),axis=0)
            expected=np.asarray(read(DATA/'p35/planar01/geometry_equivalence.json')[stage]['corners_world_m'])
            residual=max(min(np.linalg.norm(a-b) for b in corners) for a in expected)
            normal=np.cross(world[0,1]-world[0,0],world[0,2]-world[0,0]);normal/=np.linalg.norm(normal)
            if residual>1e-7 or len(corners)!=4 or normal[2]<.999999:raise ValueError('Actual native-decoded plane geometry wrong')
            planes.append({'stage':stage,'id':row['name'],'corners_m':corners.tolist(),'unit_normal':normal.tolist(),'corner_residual_m':residual,
                           'shape_sha256':hashlib.sha256(pack.read(row['shapeName'].lstrip('/'))).hexdigest()})
        jd(output/'actual_plane_geometry.json',planes)
        # Recompute original source boundary seams from actual original and canonical DAE vertices.
        candidate=read(numerical.CANDIDATE/'candidate.json');seams=[]
        for end,index in [('start',0),('end',-1)]:
            port=candidate['source_ports'][end];consumer=port['source_consumer'];stage=port['stage_id'];generated=actual[consumer['canonical_name']]
            with zipfile.ZipFile(numerical.SOURCES/(numerical.STAGES[stage]+'.zip')) as z:
                local=numerical.triangle_payload(z,consumer['shape_member'],{})
            ref=consumer['scene_member']+':'+str(consumer['scene_line']);src=source_rows[stage][ref]
            original_world=numerical.world_points(local,src,p[stage]);canonical=numerical.triangle_payload(pack,generated['shapeName'].lstrip('/'),shape_cache)
            actual_world=actual_points(canonical,generated)
            if actual_world.shape!=original_world.shape:raise ValueError('Original/canonical road triangle topology mismatch')
            error=float(np.max(np.abs(actual_world-original_world)));points=np.asarray(candidate['frames'][index]['cross_section'])
            distances=boundary_residual(points,boundary_segments(actual_world))
            if error>1e-7 or max(distances)>1e-6:raise ValueError('Original/canonical connector source seam mismatch')
            seams.append({'end':end,'source_consumer':consumer['canonical_name'],'source_shape_sha256':consumer['shape_sha256'],
                          'actual_shape_sha256':hashlib.sha256(pack.read(generated['shapeName'].lstrip('/'))).hexdigest(),
                          'maximum_actual_vs_source_vertex_component_error_m':error,'cross_section_to_actual_original_boundary_distances_m':distances,
                          'maximum_boundary_distance_m':max(distances),'native_tire_contact':'Unknown'})
        jd(output/'actual_original_road_seams.json',seams)
        # Corrected all-source/Forest bounds, unchanged generated meshes, exact finite planes.
        allbounds=np.asarray(worldbounds);probes=contract['probes'];results=[]
        generated_bounds=[]
        for name in scene:
            if name['class']!='TSStatic' or name['name'] in {r['id'] for r in geometry_rows}|{row['id'] for row in planes}:continue
            if name.get('collisionType')=='None':continue
            tri=numerical.triangle_payload(pack,name['shapeName'].lstrip('/'),shape_cache)
            generated_bounds.append((name['name'],numerical.bounds(actual_points(tri,name))))
        for probe in probes:
            a=np.asarray(probe['start_m']);b=a-[0,0,probe['length_m']];lo=np.minimum(a,b)-.02;hi=np.maximum(a,b)+.02
            mask=np.all(allbounds[:,1]>=lo,axis=1)&np.all(allbounds[:,0]<=hi,axis=1)
            possible=[labels[i] for i in np.flatnonzero(mask)]
            possible.extend(name for name,bounds_ in generated_bounds if np.all(bounds_[1]>=lo) and np.all(bounds_[0]<=hi))
            for plane in planes:
                verts=np.asarray(plane['corners_m']);z=verts[0,2]
                if b[2]-.02<=z<=a[2]+.02 and MultiPoint(verts[:,:2]).convex_hull.buffer(.02).covers(Point(a[:2])):possible.append(plane['id'])
            expected=[probe['target']] if probe['expected_hit'] else []
            if possible!=expected:raise ValueError('Corrected ray target isolation failed: '+probe['id']+' '+str(possible))
            results.append({'id':probe['id'],'static_candidate_consumers':possible,'expected_hit':probe['expected_hit'],
                            'native_target_attribution':'Unknown; static exclusion only','margin_m':.02})
        if len(results)!=12:raise ValueError('Exactly12 short-ray controls required')
        jd(output/'corrected_short_ray_clearance.json',{'probes':results,'source_scene_bounds':701,'native_column_forest_bounds':forest_total,
             'generated_collision_bounds':len(generated_bounds),'native_target_attribution':'Unknown; castRay distance does not identify consumer'})
    report.update(status='Passed bounded independent geometry QA',scene_TSStatic=2354,forest_placements=forest_total,
                  forest_native_convention='Measured column',original_seams=2,actual_planar_consumers=2,short_ray_controls=12,
                  inherited_clearance='Existing geometry03/qualification01/supplement02 explicitly covered both Forest hypotheses, so measuredcolumn is a tested subset, not a reused row-major acceptance',
                  native_integrated_driving='Unknown; fresh candidate not launched')
    jd(output/'result.json',report);return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--package',type=Path,required=True);p.add_argument('--contract',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();print(json.dumps(inspect(a.package,a.contract,a.output)))
