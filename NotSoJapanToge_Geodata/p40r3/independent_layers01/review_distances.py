import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(r'C:/Users/WypSteur/Desktop/Not so Japan Toge/beamng-japan-codex-starter');sys.path.insert(0,str(ROOT/'tools'))
from p40r_clearance import triangle_contacts
D=Path(r'D:/NotSoJapanToge_Geodata/p40r3/independent_layers01');r=json.loads((D/'review.json').read_text());a=np.load(r'D:/NotSoJapanToge_Geodata/p40r2/layered_ownership03/unified_geometry.npz');V,T=a['vertices'],a['triangles']
def point_seg(p,a,b):
 u=b-a;return a+u*np.clip((p-a)@u/(u@u),0,1)
def bary2(p,tr):
 n=np.cross(tr[1]-tr[0],tr[2]-tr[0]);drop=int(np.argmax(abs(n)));k=[i for i in range(3)if i!=drop];u,v=(tr[1]-tr[0])[k],(tr[2]-tr[0])[k];d=(p-tr[0])[k];den=u[0]*v[1]-u[1]*v[0];return np.array([(d[0]*v[1]-d[1]*v[0])/den,(u[0]*d[1]-u[1]*d[0])/den])
def closest(a,b):
 candidates=[]
 for X,Y,flip in((a,b,False),(b,a,True)):
  n=np.cross(Y[1]-Y[0],Y[2]-Y[0]);n/=np.linalg.norm(n)
  for p in X:
   q=p-((p-Y[0])@n)*n;uv=bary2(q,Y)
   if uv.min()>=0 and uv.sum()<=1:candidates.append((p,q)if not flip else(q,p))
   for s,t in zip(Y,np.roll(Y,-1,axis=0)):
    q=point_seg(p,s,t);candidates.append((p,q)if not flip else(q,p))
 for p,q in zip(a,np.roll(a,-1,axis=0)):
  u=q-p;uu=u@u
  for s,t in zip(b,np.roll(b,-1,axis=0)):
   v=t-s;w=p-s;vv=v@v;uv=u@v;uw=u@w;vw=v@w;den=uu*vv-uv*uv
   if den>1e-14*uu*vv:
    x=(uv*vw-vv*uw)/den;y=(uu*vw-uv*uw)/den
    if 0<=x<=1 and 0<=y<=1:candidates.append((p+x*u,s+y*v))
 distances=[np.linalg.norm(x-y)for x,y in candidates];j=int(np.argmin(distances));return float(distances[j]),np.array(candidates[j]).tolist()
for row in r['unstable']:
 A=V[T[row['collar_face']]];B=V[T[row['regional_face']]];row['sat_with_zero_tolerance']=bool(triangle_contacts(A[None],B[None],tolerance=0)[0]);row['minimum_triangle_distance_m'],row['closest_points']=closest(A,B)
 if row['robust_witness_count']:row['disposition']='Finite boundary witness; confirm boundary distances, not an interior penetration'
 elif not row['sat_with_zero_tolerance'] and row['minimum_triangle_distance_m']<=1e-7:row['disposition']='Disjoint finite surfaces inside bounded numerical contact band; no weld/height move authorized'
 else:row['disposition']='Unresolved; no numerical waiver'
summary={'unstable_count':len(r['unstable']),'zero_tolerance_sat_contacts':sum(x['sat_with_zero_tolerance']for x in r['unstable']),'minimum_distance_range_m':[min(x['minimum_triangle_distance_m']for x in r['unstable']),max(x['minimum_triangle_distance_m']for x in r['unstable'])],'dispositions':{k:sum(x['disposition']==k for x in r['unstable'])for k in sorted(set(x['disposition']for x in r['unstable']))},'robust_witness_examples':[x for x in r['unstable']if x['robust_witness_count']]};r['numerical_qualification']=summary;(D/'review_distances.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(summary,indent=2))
