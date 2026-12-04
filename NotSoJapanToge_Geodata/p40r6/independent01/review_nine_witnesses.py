"""Conservative replay of the nine frozen land witnesses on actual generated mesh.

No uncertain source render/collision proxy is an occluder. The finite target
soil and ray evidence are reported separately from native visual acceptance.
"""
import argparse,sys,json,hashlib
from pathlib import Path
import numpy as np
ROOT=Path(r'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter')
sys.path.insert(0,str(ROOT/'tools'))
from p40_context import DATA,load,save,sha
from p40r_clearance import TerrainIndex
from p40r_visibility import TriangleScene,declared_cameras

def run(geometry,output):
 geometry=Path(geometry);output=Path(output)
 if output.exists():raise ValueError('Fresh witness replay output required')
 wp=DATA/'p40r2/coverage01/missing_witnesses.json';cp=DATA/'p33/engineering03/haruna_akagi_3_7500_3301/candidate.json';rp=cp.with_name('geometry.npz');pp=DATA/'p40r/inputs01/source_planes.npz'
 witness=load(wp)
 if len(witness)!=9:raise ValueError('Frozen nine-witness scope changed')
 a=np.load(geometry);q=a['vertices'][a['triangles']];n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);up=np.flatnonzero(n[:,2]>1e-12)
 soil=TerrainIndex(q[up].reshape(-1,3),np.arange(len(up)*3).reshape(-1,3));road=np.load(rp);planes=np.load(pp)['triangles']
 scene=TriangleScene([('actual_generated',q),('frozen_road',road['vertices'][road['triangles']]),('protected_option_b_planes',planes)])
 cameras={r['id']:r for r in declared_cameras(load(cp)['frames'])};rows=[]
 values=soil.sample(np.array([r['expected_xyz']for r in witness]))
 for w,hits in zip(witness,values):
  p=np.array(w['expected_xyz']);valid=bool(hits);h=max((z for _,z in hits),default=None);delta=None if h is None else float(h-p[2]);actual=None if h is None else np.r_[p[:2],h];height_pass=valid and abs(delta)<=w['declared_height_tolerance_m'];ray=None;dist=None
  camera=cameras[w['camera']];origin=np.asarray(camera['eye_xyz'])
  if actual is not None:
   direction=actual-origin;dist=float(np.linalg.norm(direction));ray=scene.ray(origin,direction,dist+1e-5)
  row={'frozen_witness':w,'camera':camera,'actual_upward_generated_surfaces':[{'face':int(up[i]),'z':float(z)}for i,z in hits],'selected_actual_xyz':None if actual is None else actual.tolist(),'actual_height_minus_expected_m':delta,'height_passed':bool(height_pass),'finite_first_ray_hit':ray,'target_range_3d_m':dist,'finite_ray_hit_at_or_before_actual_target':bool(ray is not None and ray['distance_m']<=dist+1e-5),'qualified_finite_land_witness':bool(height_pass and ray is not None and ray['distance_m']<=dist+1e-5)};rows.append(row)
 result={'schema':'nsjt-p40r6-independent-nine-witness-replay/1','geometry_sha256':sha(geometry),'input_hashes':{str(p):sha(p)for p in(geometry,wp,cp,rp,pp,Path(__file__))},'rows':rows,'all_nine_have_finite_land_and_ray_hit':all(r['qualified_finite_land_witness']for r in rows),'scene_policy':'Actual generated complete mesh, frozen road, accepted finite OptionB planes; omit uncertain source occluders and superseded foundation','scope':'Nine frozen sampled expected-land witnesses; not complete regional/camera coverage, native rendering or artistic acceptance','native_acceptance':'Unknown'}
 output.mkdir(parents=True);save(output/'report.json',result)
 return {k:v for k,v in result.items()if k not in('rows','input_hashes')}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--geometry',required=True);p.add_argument('--output',required=True);a=p.parse_args();print(json.dumps(run(a.geometry,a.output)))

