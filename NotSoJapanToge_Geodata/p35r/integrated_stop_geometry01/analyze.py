"""Read-only analysis of frozen P35RI_STOP; writes this fresh ignored review only."""
import sys, pathlib, json, hashlib, zipfile, math, collections
import numpy as np
from shapely.geometry import MultiPoint,Point
REPO=pathlib.Path(r'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter')
sys.path.insert(0,str(REPO/'tools'))
import p35r_geometry as geometry
OUT=pathlib.Path(__file__).resolve().parent
SESSION=pathlib.Path(r'D:\NotSoJapanToge_RuntimeEvidence\p35ri_runtime01\session_integrated01')
PACKAGE=pathlib.Path(r'D:\NotSoJapanToge_Geodata\p35r\integrated01\not_so_japan_toge.zip')
CONTRACT=PACKAGE.parent/'diagnostic_contract.json'
ENGINE=pathlib.Path(r'D:\SteamLibrary\steamapps\common\BeamNG.drive')

def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(pathlib.Path(p).read_text(encoding='utf-8-sig'))
def save(name,r):
    p=OUT/name
    if p.exists():raise ValueError('Fresh review output required')
    p.write_text(json.dumps(r,indent=2,sort_keys=True,allow_nan=False)+'\n')
def snapshot(directory):return {str(p.relative_to(directory)):sha(p) for p in directory.rglob('*') if p.is_file()}

def intersections(origin,triangles,max_length):
    """Two-sided finite triangle/ray, independent of polygon broadphase."""
    origin=np.asarray(origin,float);direction=np.array([0.,0.,-1.]);tri=np.asarray(triangles,float)
    e1,e2=tri[:,1]-tri[:,0],tri[:,2]-tri[:,0];h=np.cross(direction,e2);a=np.einsum('ij,ij->i',e1,h)
    valid=np.abs(a)>1e-12;f=np.divide(1.,a,out=np.zeros_like(a),where=valid);s=origin-tri[:,0]
    u=f*np.einsum('ij,ij->i',s,h);q=np.cross(s,e1);v=f*np.einsum('j,ij->i',direction,q);t=f*np.einsum('ij,ij->i',e2,q)
    mask=valid&(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)&(t>=0)&(t<max_length)
    return float(np.min(t[mask])) if np.any(mask) else float(max_length)

def analyze():
    before=snapshot(SESSION);save('frozen_session_before.json',before)
    contract=read(CONTRACT);collection=read(SESSION/'diagnostic_collection/result.json');obs=collection['observations']
    objects={o['id']:o for o in obs if o.get('kind')=='object'};actual={o['id']:o for o in obs if o.get('kind')=='probe'}
    captures=SESSION/'runtime/beamng.log';inputs={str(p):sha(p) for p in [PACKAGE,CONTRACT,captures,SESSION/'exit.local.json',SESSION/'diagnostic_collection/result.json',REPO/'tools/nsjtP35RIntegrated.lua',pathlib.Path(__file__)]}
    sources=[ENGINE/'lua/ge/ge_utils.lua',ENGINE/'lua/ge/extensions/editor/rayCastTest.lua',ENGINE/'lua/ge/extensions/mcp/tools/scene.lua',ENGINE/'lua/ge/extensions/core/terrain.lua',ENGINE/'lua/ge/extensions/flowgraph/nodes/scene/raycast.lua']
    inputs.update({str(p):sha(p) for p in sources})
    models={};plane_data=[];cache={}
    with zipfile.ZipFile(PACKAGE) as z:
        scene=[r for n in z.namelist() if n.endswith('/items.level.json') for r in geometry.ndjson(z.read(n))];classes=collections.Counter(r['class'] for r in scene)
        for stage in ('akina','akagi'):
            name='p35_'+stage+'_terrain_planar_v1';native=objects[name];tr=native['transform'];s=next(r for r in scene if r['name']==name)
            local=geometry.triangle_payload(z,s['shapeName'].lstrip('/'),cache)*tr['scale'];basis=np.asarray(tr['columns'][:3]).T;pos=np.asarray(tr['position'])
            finite=local@basis.T+pos;opposite=local@basis+pos;identity=local+pos
            models[name]={'native_finite':finite,'opposite_basis':opposite,'identity_basis':identity,'native':native}
            corners=np.unique(finite.reshape(-1,3),axis=0);expected=read(pathlib.Path(r'D:\NotSoJapanToge_Geodata\p35r\integrated_geometry_qa02\actual_plane_geometry.json'))
            ec=np.array(next(e for e in expected if e['stage']==stage)['corners_m'])
            delta=max(min(np.linalg.norm(a-b) for b in corners) for a in ec)
            plane_data.append({'id':name,'shape':s['shapeName'],'shape_sha256':hashlib.sha256(z.read(s['shapeName'].lstrip('/'))).hexdigest(),
              'local_triangle_count':len(local),'native_basis':basis.tolist(),'position':pos.tolist(),'native_corners_m':corners.tolist(),
              'native_vs_offline_corner_max_distance_m':float(delta),'native_bounds':native['bounds'],'scene_collisionType':s['collisionType'],
              'local_z_values':np.unique(local[:,:,2]).tolist()})
        # Only actual physical non-plane generated collider in the reviewed ray area is isolated control.
        control=objects['p35i_positive_control'];ct=control['transform'];cs=next(r for r in scene if r['name']==control['id'])
        ctrl=geometry.triangle_payload(z,cs['shapeName'].lstrip('/'),cache)*ct['scale']@np.array(ct['columns'][:3])+ct['position']
        probes=[];agreements=collections.Counter()
        for p in contract['probes']:
            origin=p['start_m'];length=p['length_m'];native_distance=actual[p['id']]['distance_m'];pred={}
            for mode in ('native_finite','opposite_basis','identity_basis'):
                pred[mode]=min([intersections(origin,v[mode],length) for v in models.values()]+[intersections(origin,ctrl,length)])
            zero=float(origin[2]) if 0<=origin[2]<length else float(length)
            pred['native_finite_plus_infinite_z0']=min(pred['native_finite'],zero)
            boxdist=[]
            for v in models.values():
                b=v['native']['bounds'];a=np.array(origin);lo=np.array(b['min']);hi=np.array(b['max'])
                if lo[0]<=a[0]<=hi[0] and lo[1]<=a[1]<=hi[1] and a[2]-length<=lo[2]<=a[2]:boxdist.append(float(a[2]-lo[2]))
            pred['planes_bounds_only']=min(boxdist+[intersections(origin,ctrl,length)])
            for mode,dist in pred.items():agreements[mode]+=abs(dist-native_distance)<.001
            related=[]
            for name,v in models.items():
                polygon=MultiPoint(v['native_finite'][:,:,:2].reshape(-1,2)).convex_hull;point=Point(origin[:2]);b=v['native']['bounds']
                related.append({'plane':name,'xy_inside_exact_native_polygon':polygon.covers(point),'distance_outside_polygon_m':polygon.distance(point),
                                'distance_to_polygon_edge_m':polygon.boundary.distance(point),'xy_inside_native_AABB':b['min'][0]<=origin[0]<=b['max'][0] and b['min'][1]<=origin[1]<=b['max'][1]})
            native_aabb=[]
            a=np.asarray(origin);b=a-[0,0,length]
            for o in objects.values():
                if o.get('class')!='TSStatic' or o.get('collisionType')=='None' or 'min' not in o.get('bounds',{}):continue
                lo=np.asarray(o['bounds']['min']);hi=np.asarray(o['bounds']['max'])
                if np.all(hi>=np.minimum(a,b)) and np.all(lo<=np.maximum(a,b)):native_aabb.append(o['id'])
            probes.append({'id':p['id'],'origin_m':origin,'native_distance_m':native_distance,'native_implied_hit_z_m':origin[2]-native_distance if native_distance<length else None,
              'expected_hit':p['expected_hit'],'predicted_distance_by_model_m':pred,'plane_geometry_relationships':related,'captured_native_TSStatic_collision_AABB_candidates':native_aabb})
    after=snapshot(SESSION)
    if before!=after:raise ValueError('Frozen session changed during read-only review')
    save('plane_geometry_and_native_bounds.json',plane_data);save('probe_model_comparison.json',probes)
    result={'schema':'nsjt-p35ri-stop-geometric-investigation/1','native_exit':read(SESSION/'exit.local.json')['ExitCode'],
      'scene_class_counts':dict(classes),'observed_probes':len(probes),'model_matches_of_12':dict(agreements),
      'frozen_session_files_verified_unchanged':len(before),'input_hashes':inputs,
      'diagnosis':'Finite authored/native-transformed geometry and physical castRayStatic disagree for two Akina outside probes. Native basis/positions are correct within captured precision. Distance-only hits cannot identify the source.',
      'root_cause_status':'Unknown; infinite-zero-plane and Akina-specific expanded physics footprint are not distinguished by existing samples',
      'no_staging_launch_or_frozen_mutation':True}
    save('result.json',result);print(json.dumps(result))

if __name__=='__main__':analyze()
