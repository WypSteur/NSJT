import sys,json,hashlib
from pathlib import Path
import numpy as np
import shapely
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path.cwd()/'tools'))
from p40r3_composition import finite_distance
D=Path('D:/NotSoJapanToge_Geodata');out=D/'p40r5/independent01';a=np.load(D/'p40r5/adaptive12/geometry.npz');local=np.load(D/'p40r5/adaptive12/local_construction.npz');old=np.load(D/'p40r3/coverage_composition03/geometry.npz');selected=np.load(D/'p40r5/adaptive12/selected_original_faces.npy');r4=np.load(D/'p40r4/inset03/geometry.npz');frozen=np.load(D/'p33/landscape03/terrain_geometry.npz');report=json.loads((D/'p40r5/adaptive12/report.json').read_text());v=a['vertices'];t=a['triangles'];new=a['input_triangle']<0;q=v[t[new]];n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);gradient=np.linalg.norm(n[:,:2],axis=1)/abs(n[:,2]);lz=local['z'];lq=np.c_[local['xy'],lz][local['triangles']];ln=np.cross(lq[:,1]-lq[:,0],lq[:,2]-lq[:,0]);lg=np.linalg.norm(ln[:,:2],axis=1)/abs(ln[:,2]);fi=local['fixed_indices'];fv=local['fixed_values'];parents=a['parent_triangle'][new&(a['roles']==6)];pieces=v[t[new&(a['roles']==6)]];dist=finite_distance(pieces.reshape(-1,3),np.repeat(frozen['vertices'][frozen['triangles'][parents]],3,axis=0));sd=[]
for p in np.unique(parents):
 ng=shapely.union_all(shapely.polygons(pieces[parents==p,:,:2]));oq=r4['vertices'][r4['triangles'][(r4['roles']==6)&(r4['parent_triangle']==p)]];og=shapely.union_all(shapely.polygons(oq[:,:,:2]));sd.append([int(p),float(ng.symmetric_difference(og).area),float(og.length*1e-7)])
# Actual indexed new/old interfaces: every patch boundary in the interior of old domain must have opposite retained facet.
all_edges=np.sort(np.r_[t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]],axis=1);source=np.tile(np.arange(len(t)),3);edges,inv,counts=np.unique(all_edges,axis=0,return_inverse=True,return_counts=True);nc=np.bincount(inv,weights=new[source],minlength=len(edges));oc=counts-nc;nf=np.flatnonzero(nc==1);unmatched=nf[oc[nf]==0];oldq=old['vertices'][old['triangles']];oldselected=shapely.union_all(shapely.polygons(oldq[selected,:,:2]));oldremain=shapely.STRtree(shapely.polygons(oldq[:,:,:2]));details=[]
for j in unmatched:
 e=v[edges[j]];mid=e.mean(0);poly=shapely.LineString(e[:,:2]);parent=[]
 for k in oldremain.query(poly,predicate='dwithin',distance=2e-7):
  if k in selected:continue
  tri=oldq[k]
  # compare midpoint to actual finite 3D retained triangle
  dd=float(finite_distance(mid[None],tri[None])[0])
  if dd<2e-7:parent.append([int(k),dd])
 if parent:details.append({'edge':edges[j].tolist(),'world_xyz':e.tolist(),'near_retained_finite_faces':parent})
lineage=a['input_triangle'];keep=lineage>=0;oldtri=old['triangles'][lineage[keep]];exact=np.all(t[keep]==oldtri,axis=1);retri=np.flatnonzero(keep)[~exact];maxold=0.
for idx in retri:
 maxold=max(maxold,float(finite_distance(v[t[idx]],np.repeat(oldq[lineage[idx]][None],3,axis=0)).max()))
flags={int(c['owner']):c['collisionType']!='None' for c in json.loads((D/'p40r3/coverage_composition03/manifest.json').read_text())['chunks']};expected=np.array([flags[int(i)]for i in old['owners'][lineage[keep]]]);rr={'geometry_sha256':hashlib.sha256((D/'p40r5/adaptive12/geometry.npz').read_bytes()).hexdigest(),'actual_new_facets':int(new.sum()),'local_gradient_max':float(lg.max()),'local_gradient_violations_1e_7':int((lg>1+1e-7).sum()),'composed_gradient_max':float(gradient.max()),'composed_gradient_violations_1e_7':int((gradient>1+1e-7).sum()),'fixed_z_error_m':float(abs(lz[fi]-fv).max()),'P33_finite_parent_vertex_distance_max_m':float(dist.max()),'P33_per_parent_area_symdiff_sum_m2':sum(row[1] for row in sd),'P33_area_outside_declared_numerical_band':sum(row[1]>row[2]+1e-12 for row in sd),'old_vertices_exact':bool(np.array_equal(v[:len(old['vertices'])],old['vertices'])),'retained_output_facets':int(keep.sum()),'retained_retriangulated_faces':len(retri),'retained_retriangulation_finite_parent_max_m':maxold,'retained_collision_flags_exact':bool(np.array_equal(a['collision_enabled'][keep],expected)),'new_collision_all_enabled':bool(a['collision_enabled'][new].all()),'new_boundary_edges':len(nf),'new_boundary_edges_without_indexed_old_mate':len(unmatched),'unmatched_new_edges_with_nearby_actual_retained_finite_triangles':details,'maximum_declared_pool_snap_m':report['fronts'][-1]['composition']['maximum_coordinate_snap_m'],'whole_gate':'Unknown pending finite boundary/clearance classification'}
(out/'adaptive12_independent_replay.json').write_text(json.dumps(rr,indent=2));print(json.dumps({k:v for k,v in rr.items()if k!='unmatched_new_edges_with_nearby_actual_retained_finite_triangles'},indent=2));print('NEAR_UNMATCHED',len(details))

