"""Independent audit of completed P35RR20-query native comparison; read-only."""
import sys,pathlib,json,hashlib,collections,zipfile
import numpy as np
REPO=pathlib.Path(r'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter')
sys.path.insert(0,str(REPO/'tools'))
import p35r_geometry as geometry
OUT=pathlib.Path(__file__).resolve().parent
SESSION=pathlib.Path(r'D:\NotSoJapanToge_RuntimeEvidence\p35rr_rays01\session_observation01')
CONTRACT=pathlib.Path(r'D:\NotSoJapanToge_Geodata\p35r\ray_comparison01\contract.json')
PACKAGE=pathlib.Path(r'D:\NotSoJapanToge_Geodata\p35r\integrated01\not_so_japan_toge.zip')
FINITE=pathlib.Path(r'D:\NotSoJapanToge_Geodata\p35r\integrated_stop_geometry02')
EXPECTED_PACKAGE='73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d'
EXPECTED_CONTRACT='f3e0e349140821cdd095756f7a352aeccfd503bf290514af0a915865581590f5'
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(pathlib.Path(p).read_text(encoding='utf-8-sig'))
def save(name,value):
    p=OUT/name
    if p.exists():raise ValueError('Fresh review evidence required')
    p.write_text(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n')
def snapshot(p):return {str(x.relative_to(p)):sha(x) for x in p.rglob('*') if x.is_file()}
def downward_finite_distance(a,b,triangles):
    a,b=np.asarray(a,float),np.asarray(b,float);length=float(np.linalg.norm(b-a));direction=(b-a)/length
    t=np.asarray(triangles);e1=t[:,1]-t[:,0];e2=t[:,2]-t[:,0];h=np.cross(direction,e2);det=np.sum(e1*h,axis=1)
    ok=np.abs(det)>1e-12;inv=np.divide(1.,det,out=np.zeros_like(det),where=ok);s=a-t[:,0]
    u=inv*np.sum(s*h,axis=1);q=np.cross(s,e1);v=inv*(q@direction);d=inv*np.sum(e2*q,axis=1)
    hit=ok&(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)&(d>=0)&(d<length)
    return float(min(d[hit])) if np.any(hit) else length

def analyze():
    frozen=snapshot(SESSION);save('frozen_session_before.json',frozen)
    if sha(PACKAGE)!=EXPECTED_PACKAGE or sha(CONTRACT)!=EXPECTED_CONTRACT:raise ValueError('Frozen scope pin mismatch')
    contract=read(CONTRACT);comparison=read(SESSION/'ray_comparison.local.json');log=SESSION/'runtime/beamng.log'
    raw=[];markers=collections.Counter()
    for line in log.read_text(encoding='utf-8').splitlines():
        if 'P35RR_OBSERVATION|' in line:raw.append(json.loads(line.split('P35RR_OBSERVATION|',1)[1]))
        for marker in ('P35RR_BEGIN|','P35RR_CAPTURE_COMPLETE|','P35RR_STOP|'):
            if marker in line:markers[marker]+=1
    if raw!=comparison['observations']:raise ValueError('Collector rows differ from raw native log')
    if markers['P35RR_BEGIN|']!=1 or markers['P35RR_CAPTURE_COMPLETE|']!=1 or markers['P35RR_STOP|']!=0:raise ValueError('Invalid bounded capture protocol')
    if read(SESSION/'exit.local.json')['ExitCode']!=0 or comparison['failures']:raise ValueError('Native capture did not finish cleanly')
    rays=[r for r in raw if r.get('kind')=='ray'];by={(r['id'],r['method']):r for r in rays}
    if len(rays)!=60 or len(by)!=60 or any(r['status']!='Observed' for r in rays):raise ValueError('Exactly60successful unique readouts required')
    if {(q['id'],m) for q in contract['queries'] for m in ('physics','game_collision','game_render')}!=set(by):raise ValueError('Query/method identity mismatch')
    for q in contract['queries']:
        for method in ('physics','game_collision','game_render'):
            r=by[q['id'],method]
            if not np.allclose(r['start_m'],q['start_m'],rtol=0,atol=1e-8) or not np.allclose(r['end_m'],q['end_m'],rtol=0,atol=1e-8):raise ValueError('Actual query changed')
    objects={r['id']:r for r in raw if r.get('kind')=='object'};context=next(r for r in raw if r.get('kind')=='context')
    if context['ground_planes'] or context['terrain_blocks'] or context['forest_managers']!=1:raise ValueError('Unexpected context')
    with zipfile.ZipFile(PACKAGE) as z:
        finite=[];geometry_rows=[];cache={}
        for name,row in objects.items():
            local=geometry.triangle_payload(z,row['shapeName'].lstrip('/'),cache)
            tri=local*np.asarray(row['scale'])@np.asarray(row['columns'])+row['position_m'];finite.append(tri)
            b=geometry.bounds(tri);native=np.array([row['bounds']['min'],row['bounds']['max']])
            geometry_rows.append({'id':name,'shape_sha256':hashlib.sha256(z.read(row['shapeName'].lstrip('/'))).hexdigest(),
                                 'triangle_count':len(tri),'actual_geometry_bounds_m':b.tolist(),'native_bbox_max_component_difference_m':float(np.max(np.abs(b-native)))})
        finite=np.concatenate(finite)
    isolation=read(FINITE/'query_clearance.json');isolated={r['id']:r for r in isolation}
    if read(FINITE/'result.json')['contract_sha256']!=EXPECTED_CONTRACT:raise ValueError('Finite-isolation report bound to another contract')
    rows=[];game_matches=collections.Counter();model_matches=0;original_mismatch=[];scalar_fields=collections.Counter()
    for i,q in enumerate(contract['queries']):
        a,b=np.asarray(q['start_m']),np.asarray(q['end_m']);length=float(np.linalg.norm(b-a));fd=downward_finite_distance(a,b,finite);hit=fd<length-1e-4
        if bool(isolated[q['id']]['known_finite_colliding_mesh_hits'])!=hit:raise ValueError('Finite native geometry/isolation mismatch')
        prediction=fd
        if b[2]<a[2] and b[2]<0<a[2]:prediction=min(prediction,float(a[2]))
        physics=by[q['id'],'physics'];game=[]
        for method in ('game_collision','game_render'):
            r=by[q['id'],method];matches=r['hit']==hit;point_error=None
            if hit:
                expected=a+(b-a)*fd/length
                point_error=float(np.linalg.norm(np.asarray(r['point_m'])-expected));matches=matches and point_error<.002
            if not matches:raise ValueError('Gameengine finite geometry disagreement: '+q['id']+' '+method)
            game_matches[method]+=1
            scalar_fields.update(r.get('native_scalar_fields',{})) if False else None
            for key in r.get('native_scalar_fields',{}):scalar_fields[key]+=1
            game.append({'method':method,'hit':r['hit'],'point_error_m':point_error,'native_scalar_fields':r.get('native_scalar_fields')})
        if abs(prediction-physics['distance_m'])>.002:raise ValueError('Bounded directional-zero model mismatch: '+q['id'])
        model_matches+=1
        if abs(fd-physics['distance_m'])>.002:original_mismatch.append(q['id'])
        rows.append({'id':q['id'],'start_m':q['start_m'],'end_m':q['end_m'],'finite_distance_m':fd,'finite_hit':hit,
                     'physics_distance_m':physics['distance_m'],'empirical_finite_plus_downward_zero_distance_m':prediction,
                     'gameengine':game,'finite_native_difference':abs(fd-physics['distance_m'])>.002,
                     'native_hit_identity':'Unknown; only dist observed as additional scalar field'})
    if snapshot(SESSION)!=frozen:raise ValueError('Frozen native session changed')
    save('query_comparison.json',rows);save('native_geometry.json',geometry_rows)
    result={'schema':'nsjt-p35rr-independent-native-ray-review/1','status':'Verified bounded read-only native comparison',
       'native_exit':0,'raw_native_rows_equal_collected_rows':True,'native_context':context,'native_readouts':60,
       'gameengine_finite_geometry_matches':dict(game_matches),'empirical_directional_zero_model_matches_of20':model_matches,
       'finite_physics_difference_queries':original_mismatch,'additional_native_scalar_fields':dict(scalar_fields),
       'conclusion':'Observed downward z=0-crossing physics-query hits at two isolated far XY positions and Akina, absent from both gameengine methods; not an Akina-only finite geometry explanation',
       'implementation_cause':'Unknown; bounded query behavior, not proof of global physical collision floor or vehicle contact',
       'native_vehicle_contact':'Not tested','frozen_session_files_verified_unchanged':len(frozen),
       'input_hashes':{str(p):sha(p) for p in [PACKAGE,CONTRACT,log,SESSION/'ray_comparison.local.json',SESSION/'exit.local.json',FINITE/'result.json',FINITE/'query_clearance.json',REPO/'tools/nsjtP35RRays.lua',pathlib.Path(__file__)]},
       'new_native_launch_or_mutation':False}
    save('result.json',result);print(json.dumps(result))

if __name__=='__main__':analyze()
