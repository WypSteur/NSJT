import json,sys,hashlib,collections
from pathlib import Path
import numpy as np
ROOT=Path(r'C:/Users/WypSteur/Desktop/Not so Japan Toge/beamng-japan-codex-starter');sys.path.insert(0,str(ROOT/'tools'))
from p40r_clearance import TerrainIndex,classify_contact
BASE=Path(r'D:/NotSoJapanToge_Geodata/p40r2');OUT=Path(r'D:/NotSoJapanToge_Geodata/p40r3/independent_layers01')
a=np.load(BASE/'layered_ownership03/unified_geometry.npz');v,t,role=a['vertices'],a['triangles'],a['roles'];parent=a['parent_triangle'];junction=json.loads((BASE/'layered_ownership03/layer_junctions.json').read_text());ri=np.flatnonzero(role==0);ci=np.flatnonzero(role==1)
rows=[]
for j,row in enumerate(junction):
 e=np.asarray(row['edge']);p,q=v[e];axis=(q-p)/np.linalg.norm(q-p);third=[]
 for f in row['facets']:
  r=v[next(int(z)for z in t[f] if z not in e)];d=r-(p+q)*.5;perp=d-axis*(d@axis);third.append({'face':int(f),'role':int(role[f]),'parent':int(parent[f]),'perpendicular':perp})
 c=[r for r in third if r['role']==1];r=[r for r in third if r['role']==0];opposite=float(c[0]['perpendicular']@c[1]['perpendicular']/np.linalg.norm(c[0]['perpendicular'])/np.linalg.norm(c[1]['perpendicular']))
 angles=[float(np.degrees(np.arccos(np.clip(abs(z['perpendicular']@c[0]['perpendicular'])/np.linalg.norm(z['perpendicular'])/np.linalg.norm(c[0]['perpendicular']),-1,1))))for z in r]
 rows.append({'index':j,'edge':e.tolist(),'edge_length_m':float(np.linalg.norm(q-p)),'collar_side_cosine':opposite,'regional_to_collar_acute_angle_degrees':angles,'same_collar_parent':len(set(x['parent']for x in c))==1,'same_regional_parent':len(set(x['parent']for x in r))==1,'face_altitudes_m':[float(np.linalg.norm(x['perpendicular']))for x in third],'facets':row['facets'],'midpoint_xyz':((p+q)*.5).tolist()})
def bary(p,tri):
 n=np.cross(tri[1]-tri[0],tri[2]-tri[0]);drop=int(np.argmax(abs(n)));keep=[k for k in range(3)if k!=drop];u,vv=(tri[1]-tri[0])[keep],(tri[2]-tri[0])[keep];d=(p-tri[0])[keep];det=u[0]*vv[1]-u[1]*vv[0];return np.array([(d[0]*vv[1]-d[1]*vv[0])/det,(u[0]*d[1]-u[1]*d[0])/det])
def robust_points(a,b):
 origin=a[0].copy();a=(a-origin).astype(np.longdouble);b=(b-origin).astype(np.longdouble);points=[]
 for e,tr in ((a,b),(b,a)):
  n=np.cross(tr[1]-tr[0],tr[2]-tr[0]);n/=np.sqrt(n@n)
  for p,q in zip(e,np.roll(e,-1,axis=0)):
   d0=(p-tr[0])@n;d1=(q-tr[0])@n
   if d0*d1>0 and min(abs(d0),abs(d1))>1e-8:continue
   candidates=[p,q]if abs(d0-d1)<1e-20 else[p+(q-p)*np.clip(d0/(d0-d1),0,1)]
   for h in candidates:
    xy=bary(h,tr)
    if xy.min()>=-1e-8 and xy.sum()<=1+1e-8 and abs((h-tr[0])@n)<=1e-8:points.append(np.array(h+origin,float))
 return np.asarray(points).reshape(-1,3)
idx=TerrainIndex(v,t[ri]);hits=idx.compare_triangles(v[t[ci]],burial_screen=False,include_all_pairs=True);unstable=[]
for i,j in hits['all_contact_pairs']:
 A=v[t[ci[i]]];B=v[t[ri[j]]];old=classify_contact(A,B)
 if old['classification']!='SAT contact without stable point witness':continue
 shared=set(t[ci[i]])&set(t[ri[j]]);pts=robust_points(A,B)
 def edged(p,tr):
  edge=np.roll(tr,-1,axis=0)-tr;d=p-tr;u=np.clip(np.sum(d*edge,axis=1)/np.sum(edge*edge,axis=1),0,1);return float(np.min(np.linalg.norm(d-u[:,None]*edge,axis=1)))
 md=[min(edged(p,A)for p in pts),min(edged(p,B)for p in pts)]if len(pts)else[]
 unstable.append({'collar_face':int(ci[i]),'regional_face':int(ri[j]),'collar_parent':int(parent[ci[i]]),'regional_parent':int(parent[ri[j]]),'shared_vertex_ids':list(map(int,shared)),'robust_witness_count':len(pts),'robust_edge_distances_m':md,'robust_points':pts.tolist(),'minimum_face_altitude_m':float(min(np.linalg.norm(np.cross(T[1]-T[0],T[2]-T[0]))/max(np.linalg.norm(np.roll(T,-1,axis=0)-T,axis=1))for T in(A,B)))})
report={'schema':'p40r3-independent-layer-topology/1','input_sha256':hashlib.sha256((BASE/'layered_ownership03/unified_geometry.npz').read_bytes()).hexdigest(),'junction_count':len(rows),'three_face_count':sum(len(x['facets'])==3 for x in rows),'four_face_count':sum(len(x['facets'])==4 for x in rows),'all_collar_halves_opposite_and_same_parent':all(x['collar_side_cosine']<-1+1e-8 and x['same_collar_parent']for x in rows),'edge_length_min_max_m':[min(x['edge_length_m']for x in rows),max(x['edge_length_m']for x in rows)],'acute_dihedral_min_max_degrees':[min(q for x in rows for q in x['regional_to_collar_acute_angle_degrees']),max(q for x in rows for q in x['regional_to_collar_acute_angle_degrees'])],'unstable_count':len(unstable),'unstable_with_shared_vertex':sum(bool(x['shared_vertex_ids'])for x in unstable),'unstable_with_robust_witnesses':sum(bool(x['robust_witness_count'])for x in unstable),'interpretation':'All indexed junctions exact 3D shared-edge contacts, but local topological branch continuity does not alone establish source ownership, accessible support, vehicle clearance or final visual acceptance. No blanket T-junction waiver.','junctions':rows,'unstable':unstable}
(OUT/'review.json').write_text(json.dumps(report,indent=2,default=float)+'\n');print(json.dumps({k:v for k,v in report.items()if k not in('junctions','unstable')},default=float));print('unstable_by_shared_and_witness',collections.Counter((bool(x['shared_vertex_ids']),bool(x['robust_witness_count']))for x in unstable))

