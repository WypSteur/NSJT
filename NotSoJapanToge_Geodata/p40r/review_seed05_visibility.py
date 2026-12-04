from pathlib import Path
import sys,json,hashlib,time
import numpy as np
ROOT=Path(r'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter')
sys.path.insert(0,str(ROOT/'tools'))
from p40r_visibility import TriangleScene,reconstructed_field,load,sha,declared_cameras,jb
OUT=Path(r'D:\NotSoJapanToge_Geodata\p40r\visibility_review_seed05_01')
OUT.mkdir(exist_ok=False)
context=load(r'D:\NotSoJapanToge_Geodata\p40\context01\context.json')
terrain=Path(r'D:\NotSoJapanToge_Geodata\p40r\terrain_seed05')
a=np.load(terrain/'regional_geometry.npz');source=np.load(context['boundary_npz'])['source_triangles'];deck=np.load(Path(context['candidate_path']).with_name('geometry.npz'));plane=np.load(r'D:\NotSoJapanToge_Geodata\p40r\inputs01\source_planes.npz')['triangles']
layers=[('source_all_selected_LODs',source),('generated_regional',a['vertices'][a['triangles']]),('protected_road',deck['vertices'][deck['triangles']]),('protected_option_b_planes',plane)]
scene=TriangleScene(layers)
frames=load(context['candidate_path'])['frames'];cams=declared_cameras(frames)
tri=scene.triangles;p=tri[:,0];ab=tri[:,1]-p;ac=tri[:,2]-p;n=np.cross(ab,ac)
aa=np.einsum('ij,ij->i',ab,ab);bb=np.einsum('ij,ij->i',ab,ac);cc=np.einsum('ij,ij->i',ac,ac);denom=aa*cc-bb*bb
rows=[]
# Independent unaccelerated plane intersection + Gram barycentric solve.
for j in range(24):
 c=cams[(j*7)%len(cams)];o=np.asarray(c['eye_xyz']);f=np.asarray(c['forward_xy']);az=np.arctan2(f[1],f[0])+np.deg2rad([-90,-30,0,60][j%4]);el=np.deg2rad([-12,-2,3][j%3]);d=np.array([np.cos(az)*np.cos(el),np.sin(az)*np.cos(el),np.sin(el)])
 nd=n@d;good=(abs(nd)>1e-11)&(abs(denom)>1e-18);t=np.full(len(p),np.inf);t[good]=np.einsum('ij,ij->i',n[good],o-p[good])/-nd[good]
 valid=good&(t>=.1)&(t<=6000)
 ix=np.flatnonzero(valid);q=o+t[ix,None]*d-p[ix];qa=np.einsum('ij,ij->i',q,ab[ix]);qc=np.einsum('ij,ij->i',q,ac[ix]);u=(cc[ix]*qa-bb[ix]*qc)/denom[ix];v=(aa[ix]*qc-bb[ix]*qa)/denom[ix];inside=(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8);hit=float(t[ix[inside]].min())if inside.any()else None
 bvh=scene.ray(o,d);actual=bvh['distance_m']if bvh else None
 error=abs(hit-actual)if hit is not None and actual is not None else (0 if hit is None and actual is None else None)
 rows.append({'camera':c['id'],'origin':o.tolist(),'direction':d.tolist(),'brute_distance':hit,'bvh_distance':actual,'absolute_error_m':error,'passed':error is not None and error<1e-6})
field,dem,mapping=reconstructed_field(context,frames,terrain,r'D:\NotSoJapanToge_Geodata\p40r\seed05_code_receipt_during_build.json')
try:
 ix=np.linspace(0,len(a['vertices'])-1,1024).astype(int);v=a['vertices'][ix];heights=field(v[:,:2])['z'];field_error=np.abs(heights-v[:,2])
finally:dem.close()
report={'schema':'nsjt-p40r-independent-seed05-visibility-review/1','actual_triangles':len(tri),'actual_mesh_sha256':sha(terrain/'regional_geometry.npz'),'code_sha256':sha(ROOT/'tools/p40r_visibility.py'),'method':'Brute plane intersection and Gram barycentric coordinates, no BVH; 24 declared finite camera rays; saved analytic field replay at1024actualvertices','rays':rows,'all_ray_comparisons_passed':all(r['passed']for r in rows),'maximum_ray_distance_error_m':max(r['absolute_error_m']or 0 for r in rows),'field_replay_vertices':len(v),'maximum_replayed_vertex_error_m':float(field_error.max()),'matched_mapping':mapping,'limitations':['Finite offline geometric model; no nativeLOD/materialalpha/camera verification','Saved during-build receipt is not a pre-build snapshot','Analytic replay atvertices does not certify triangle interpolation betweenvertices orboundarycompatibility']}
(OUT/'review.json').write_bytes(jb(report));print(json.dumps({k:v for k,v in report.items()if k not in('rays','matched_mapping')}))
