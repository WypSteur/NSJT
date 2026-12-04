"""Independent actual sample1822 boundary classification and focused prop replay."""
import sys,json,collections
from pathlib import Path
import numpy as np,shapely
sys.path.insert(0,str(Path.cwd()/'tools'))
from p40_context import DATA,load,save,sha,BASE,BASE_SHA
from p40r2_scenery import SourceCache
from p40r_clearance import TerrainIndex,classify_contact
# Standalone metric clipping: complete finite 3D segment/triangle ownership.
def tr_interval(seg,tri,tol=1e-7):
 n=np.cross(tri[1]-tri[0],tri[2]-tri[0]);norm=np.linalg.norm(n)
 if norm<=1e-12:return None
 n/=norm
 if max(abs((seg-tri[0])@n))>tol:return None
 keep=[j for j in range(3)if j!=int(np.argmax(abs(n)))];uv=np.linalg.solve((tri[1:,keep]-tri[0,keep]).T,(seg[:,keep]-tri[0,keep]).T).T;ww=np.c_[1-uv.sum(1),uv];lo=0.;hi=1.
 for k in range(3):
  edge=tri[(k+2)%3]-tri[(k+1)%3];eps=tol/(norm/np.linalg.norm(edge));delta=ww[1,k]-ww[0,k]
  if abs(delta)<1e-20:
   if ww[0,k]<-eps:return None
  elif delta>0:lo=max(lo,(-eps-ww[0,k])/delta)
  else:hi=min(hi,(-eps-ww[0,k])/delta)
 return [max(0.,lo),min(1.,hi)]if lo<hi else None

def union(ivs):
 out=[]
 for lo,hi in sorted(ivs):
  if hi<=lo:continue
  if out and lo<=out[-1][1]+1e-12:out[-1][1]=max(out[-1][1],hi)
  else:out.append([lo,hi])
 return out

def linecoverage(p,segments,tol=1e-7):
 d=p[1]-p[0];den=d@d;length=np.sqrt(den);ivs=[]
 for seg in segments:
  e=seg[1]-seg[0];ee=e@e
  if ee<=1e-30:continue
  parameters=(seg-p[0])@d/den;lo=max(0.,float(parameters.min()));hi=min(1.,float(parameters.max()))
  if hi<=lo:continue
  points=p[0]+np.array([lo,hi])[:,None]*d;station=np.clip((points-seg[0])@e/ee,0,1)
  if np.linalg.norm(points-seg[0]-station[:,None]*e,axis=1).max()<=tol:ivs.append([lo,hi])
 answer=union(ivs)
 if len(answer)==1:
  if answer[0][0]*length<=tol:answer[0][0]=0.
  if (1-answer[0][1])*length<=tol:answer[0][1]=1.
 return answer

p=DATA/'p40r6/interfaces12';a=np.load(p/'geometry.npz');oldpath=DATA/'p40r3/coverage_composition03/geometry.npz';old=np.load(oldpath);v,t=a['vertices'],a['triangles'];newids=np.flatnonzero(a['input_triangle']<0);edge=np.sort(np.r_[t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]],axis=1);ee,cc=np.unique(edge,axis=0,return_counts=True);newedges=set(tuple(sorted(e))for f in t[newids]for e in zip(f,np.roll(f,-1)));free=np.array([e for e in ee[cc==1]if tuple(e)in newedges]);ot=old['triangles'];oe,oc=np.unique(np.sort(np.r_[ot[:,[0,1]],ot[:,[1,2]],ot[:,[2,0]]],axis=1),axis=0,return_counts=True);oldsegments=old['vertices'][oe[oc==1]];otree=shapely.STRtree(shapely.linestrings(oldsegments[:,:,:2]));retained=np.flatnonzero((a['input_triangle']>=0)&a['collision_enabled']);ri=TerrainIndex(v,t[retained]);cache=SourceCache();sources=[];props=[]
try:
 for key in load(p/'report.json')['active_consumers']:sources.extend(cache.get(key)['triangles'])
 frozenpath=DATA/'p33/engineering03/haruna_akagi_3_7500_3301/geometry.npz';frozen=np.load(frozenpath);sources.extend(frozen['vertices'][frozen['triangles']]);source=np.array(sources);si=TerrainIndex(source.reshape(-1,3),np.arange(len(source)*3).reshape(-1,3));rows=[]
 for e in free:
  segment=v[e];bounds=np.array([segment.min(0)-1e-7,segment.max(0)+1e-7]);ac=union([iv for j in si.bounds_candidates(bounds)if(iv:=tr_interval(segment,si.tri[j]))]);rc=union([iv for j in ri.bounds_candidates(bounds)if(iv:=tr_interval(segment,ri.tri[j]))]);near=otree.query(shapely.LineString(segment[:,:2]),predicate='dwithin',distance=1e-7);xyz=linecoverage(segment,oldsegments[near]);xy=linecoverage(segment[:,:2],oldsegments[near,:,:2]);state='active'if ac==[[0.,1.]]else'unchanged_old_exterior'if xyz==[[0.,1.]]else'retained_T_joint'if rc==[[0.,1.]]else'reheighted_old_exterior'if xy==[[0.,1.]]else'introduced_unsupported';rows.append({'edge':[int(x)for x in e],'xyz':segment.tolist(),'length_m':float(np.linalg.norm(segment[1]-segment[0])),'disposition':state,'active_intervals':ac,'retained_intervals':rc,'old_xyz':xyz,'old_xy':xy})
 ni=TerrainIndex(v,t[newids])
 for key in ['p24_akina_aa091da4d89f144b1394','p24_akina_c8d2f238ef8527474d13']:
  src=cache.get(key);hits=ni.compare_triangles(src['triangles'],include_all_pairs=True,burial_screen=False)['all_contact_pairs']
  for sf,nf in hits:
   detail=classify_contact(src['triangles'][sf],ni.tri[nf])
   if detail['classification']=='transverse interior/interior crossing':props.append({'consumer':key,'source_face':int(sf),'generated_face':int(newids[nf]),'detail':detail})
finally:cache.close()
q=v[t[newids]];normal=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);counts=dict(collections.Counter(r['disposition']for r in rows));lengths={k:sum(r['length_m']for r in rows if r['disposition']==k)for k in counts};reported=load(DATA/'p40r6/interfaces_audit01/boundary.json')['rows'];mapping={'Finite active support':'active','Exact inherited exterior':'unchanged_old_exterior','Retained support; conformance required':'retained_T_joint','Reheighted inherited exterior; closure required':'reheighted_old_exterior','Introduced unsupported boundary; closure required':'introduced_unsupported'};lookup={tuple(r['edge']):r for r in reported};differences=[{'actual':r,'reported':lookup.get(tuple(r['edge']))}for r in rows if tuple(r['edge'])not in lookup or mapping[lookup[tuple(r['edge'])]['disposition']]!=r['disposition']]
result={'schema':'nsjt-p40r6-independent-actual-sample1822-replay/1','geometry_sha256':sha(p/'geometry.npz'),'input_geometry_sha256':sha(oldpath),'code_sha256':sha(Path(__file__)),'actual_new_facets':len(newids),'actual_new_boundary_edges':len(free),'boundary_counts':counts,'boundary_lengths_m':lengths,'classification_differences_from_branch_audit':differences,'source_prop_interior_crossings':props,'source_prop_crossing_count':len(props),'source_prop_counts':dict(collections.Counter(r['consumer']for r in props)),'actual_new_minimum_twice_area_m2':float(np.linalg.norm(normal,axis=1).min()),'actual_new_maximum_gradient':float(np.linalg.norm(normal[:,:2]/normal[:,2,None],axis=1).max()),'original_generated_vertex_prefix_exact':bool(np.array_equal(v[:len(old['vertices'])],old['vertices'])),'source_world_pin_exact':sha(BASE)==BASE_SHA,'frozen_road_geometry_sha256':sha(frozenpath),'rows':rows,'qualified':False,'scope':'Finite actual interfaces12 construction has unsupported/reheighted boundaries and new prop crossings; no claim that all possible finite source-aware construction is impossible','native_ready':False};save(DATA/'p40r6/independent01/interfaces12_replay01.json',result)
print({k:v for k,v in result.items()if k not in('rows','source_prop_interior_crossings','classification_differences_from_branch_audit')});print('classification differences',len(differences))
