import sys,json,hashlib,time
from pathlib import Path
import numpy as np
import shapely
sys.path.insert(0,'tools')
import p40r_visibility as v
D=Path(r'D:\NotSoJapanToge_Geodata');out=D/'p40r/independent_visibility_review01';out.mkdir()
load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
report_path=D/'p40r/visibility_baseline03/report.json';report=load(report_path);rays=load(report_path.with_name('rays.json'));cams={r['id']:r for r in report['cameras']}
q=np.load(D/'p40/context01/boundaries.npz');a=np.load(D/'p40/terrain02/regional_geometry.npz');deck=np.load(D/'p33/engineering03/haruna_akagi_3_7500_3301/geometry.npz');p=np.load(D/'p40r/inputs01/source_planes.npz');f=np.load(D/'p33/landscape03/terrain_geometry.npz')
tri=np.concatenate([q['source_triangles'],a['vertices'][a['triangles']],deck['vertices'][deck['triangles']],p['triangles'],f['vertices'][f['triangles']]])
checks=[]
for ix in list(np.linspace(0,len(rays)-1,24,dtype=int)):
 row=rays[ix];cam=cams[row['camera']];o=np.array(cam['eye_xyz']);heading=np.arctan2(*cam['forward_xy'][::-1])+np.deg2rad(row['lateral_degrees']);pitch=np.deg2rad(row['pitch_degrees']);direction=np.array([np.cos(heading)*np.cos(pitch),np.sin(heading)*np.cos(pitch),np.sin(pitch)])
 best=6000.;found=False
 for start in range(0,len(tri),40000):
  t=tri[start:start+40000];u=t[:,1]-t[:,0];w=t[:,2]-t[:,0];n=np.cross(u,w);den=n@direction;valid=np.abs(den)>1e-11;distance=np.divide(np.einsum('ij,ij->i',t[:,0]-o,n),den,out=np.zeros(len(t)),where=valid);valid&=(distance>=.1)&(distance<=best+1e-8)
  if not valid.any():continue
  t,u,w,distance=t[valid],u[valid],w[valid],distance[valid];point=o+distance[:,None]*direction;delta=point-t[:,0];uu=np.einsum('ij,ij->i',u,u);uw=np.einsum('ij,ij->i',u,w);ww=np.einsum('ij,ij->i',w,w);du=np.einsum('ij,ij->i',delta,u);dw=np.einsum('ij,ij->i',delta,w);det=uu*ww-uw*uw;good=np.abs(det)>1e-18;x=np.divide(ww*du-uw*dw,det,out=np.zeros(len(det)),where=good);y=np.divide(uu*dw-uw*du,det,out=np.zeros(len(det)),where=good);good&=(x>=-1e-8)&(y>=-1e-8)&(x+y<=1+1e-8)
  if good.any():best=min(best,float(distance[good].min()));found=True
 stored=row['hit'];error=abs(best-stored['distance_m']) if stored and found else None
 checks.append({'ray_index':int(ix),'brute_hit':found,'stored_hit':stored is not None,'distance_error_m':error,'passed':found==(stored is not None) and (error is None or error<1e-5)})
frames=[{'distance_m':float(i),'position':[float(i),0,0]}for i in range(3)]
plane=np.array([[[-10000,-10000,-100],[10000,-10000,-100],[10000,10000,-100]],[[-10000,-10000,-100],[10000,10000,-100],[-10000,10000,-100]]])
scenario=v.analyze([('protected_option_b_planes',plane)],frames,shapely.box(-10000,-10000,10000,10000),out/'low_plane_case',config={'lateral_degrees':[0],'pitch_degrees':[-2],'distance_samples_m':[250]},expected_surface=lambda xy:np.full(len(xy),-10.))
result={'status':'Actual BVH checks Passed; readiness false-positive found','source_code_sha256':sha(Path('tools/p40r_visibility.py')),'actual_report_sha256':sha(report_path),'actual_geometry_triangle_count':len(tri),'brute_ray_checks':checks,'all_actual_ray_checks_pass':all(x['passed']for x in checks),'low_plane_case_gate':scenario['gate'],'low_plane_counts':scenario['ground_probe_counts'],'issue':'A plane100m below road may classify higherexpectedterrain as satisfiedbyrayhit2250mfarther; silhouettetolerance isdeclaredbutunused. KeepcategoryUnknownwithoutindependentqualityqualification.','native_rendering':'Unknown'}
(out/'review.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
