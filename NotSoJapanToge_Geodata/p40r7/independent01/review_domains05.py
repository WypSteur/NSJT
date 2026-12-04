"""Finite read-only semantic nomination/branch replay, no elevation approval."""
import json,sys,hashlib,collections
from pathlib import Path
import numpy as np,shapely
from shapely.geometry import shape
D=Path(r'D:\NotSoJapanToge_Geodata');O=D/'p40r7/independent01';N=D/'p40r7/domains03';B=D/'p40r7/domains05'
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
s=np.load(D/'p40/context01/boundaries.npz')['source_triangles'];branches=load(N/'reference_3d_branches.json')
# Exact XYZ vertex and edge identities; no projection, rounding or welding.
points,inv=np.unique(s.reshape(-1,3),axis=0,return_inverse=True);t=inv.reshape(-1,3);parent=np.arange(len(t));edges={}
def find(i):
 while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
 return int(i)
for i,face in enumerate(t):
 for k in range(3):
  edge=tuple(sorted((int(face[k]),int(face[(k+1)%3]))))
  if edge in edges:
   a,b=find(i),find(edges[edge]);parent[max(a,b)]=min(a,b)
  else:edges[edge]=i
roots=np.array([find(i)for i in range(len(t))]);branchchecks=[]
for branch in branches:
 ids=np.flatnonzero(roots==roots[branch['references'][0]])
 branchchecks.append({'references':branch['references'],'exact_xyz_component_facets':len(ids),'source_facets_exact':bool(np.array_equal(ids,branch['source_facets'])),'all_reference_membership':all(roots[i]==roots[ids[0]]for i in branch['references'])})
nom=shape(load(N/'authored_omitted_nomination.geojson'));scope=shape(load(N/'authored_scope.geojson'));whole=shape(load(N/'omitted_component.geojson'));sample=shapely.union_all(shapely.polygons(s[[43757,44741,44742],:,:2]));expected=shapely.union_all([p for p in shapely.get_parts(whole.intersection(scope))if p.geom_type=='Polygon'and p.intersection(sample).area>1e-8])
a=np.load(D/'p40r3/coverage_composition03/geometry.npz');g=a['vertices'][a['triangles']];f=np.load(D/'p33/engineering03/haruna_akagi_3_7500_3301/geometry.npz');road=f['vertices'][f['triangles']]
layers={'active_original_ground_or_road':s,'generated_neighbor':g,'frozen_road_top':road};doc=load(B/'boundary.json');errors=[];maxheight=0.;count=0
def iv(seg,q,tol=1e-7):
 matrix=(q[1:,:2]-q[0,:2]).T;det=abs(np.linalg.det(matrix))
 if det<=1e-12:return None
 uv=np.linalg.solve(matrix,(seg-q[0,:2]).T).T;w=np.c_[1-uv.sum(1),uv];lo=0.;hi=1.
 for k in range(3):
  eps=tol*np.linalg.norm(q[(k+2)%3,:2]-q[(k+1)%3,:2])/det;d=w[1,k]-w[0,k]
  if abs(d)<1e-20:
   if w[0,k]<-eps:return None
  elif d>0:lo=max(lo,(-eps-w[0,k])/d)
  else:hi=min(hi,(-eps-w[0,k])/d)
 return [max(0.,lo),min(1.,hi)]if lo<hi else None
for i,row in enumerate(doc['rows']):
 seg=np.array(row['xy_m'])
 for group in row['branches']:
  for support in group['supports']:
   q=layers[support['kind']][support['identity']];count+=1
   uv=np.linalg.solve((q[1:,:2]-q[0,:2]).T,(seg-q[0,:2]).T).T;z=q[0,2]+uv@(q[1:,2]-q[0,2]);maxheight=max(maxheight,float(np.max(abs(z-support['height_endpoints_m']))))
   coverage=iv(seg,q)
   # Independent endpoint reconstruction can differ at roundoff on tiny subedges.
   if not coverage or coverage[0]*row['length_m']>1e-9 or (1-coverage[1])*row['length_m']>1e-9:errors.append({'row':i,'support':support,'coverage':coverage})
unsupported=[r for r in doc['rows']if r['ownership']=='Unsupported finite boundary'];tests=[]
sem=load(N/'source_semantics.json');take=np.concatenate([np.arange(*r['global_facet_range'])for r in sem if r['physical_authority']]);normal=np.cross(road[:,1]-road[:,0],road[:,2]-road[:,0]);up=road[normal[:,2]>.9*np.linalg.norm(normal,axis=1)]
indices=[(kind,q,shapely.STRtree(shapely.polygons(q[:,:,:2])))for kind,q in [('physical',s[take]),('road',up),('generated',g)]]
for row in unsupported:
 seg=np.array(row['xy_m']);hits=[]
 for kind,q,tree in indices:
  for j in tree.query(shapely.LineString(seg),predicate='dwithin',distance=1e-7):
   interval=iv(seg,q[j])
   if interval:hits.append({'kind':kind,'facet':int(j),'interval':interval})
 tests.append({'length_m':row['length_m'],'independent_positive_support_intervals':hits})
result={'schema':'nsjt-p40r7-independent-domain-boundary-review/1','review_script_sha256':sha(__file__),'nomination_sha256':sha(N/'authored_omitted_nomination.geojson'),'boundary_sha256':sha(B/'boundary.json'),'exact_xyz_components':branchchecks,'whole_authored_scope_selection_symmetric_difference_m2':float(nom.symmetric_difference(expected).area),'authored_nomination_area_m2':nom.area,'authored_nomination_components':len(list(shapely.get_parts(nom))),'finite_boundary_rows':len(doc['rows']),'listed_finite_supports_checked':count,'maximum_listed_height_reconstruction_error_m':maxheight,'listed_finite_support_errors':errors,'five_unsupported_rows_independent_requery':tests,'boundary_ownership_counts':dict(collections.Counter(r['ownership']for r in doc['rows'])),'qualified':False,'scope':'Finite projection nomination and typed boundary heights only. Missing upper branches can overlap lower projections; no final reconstruction domain, elevations, clearance or native candidate is qualified.'}
(O/'domains_replay01.json').write_text(json.dumps(result,indent=2)+'\n');print({k:v for k,v in result.items()if k not in('listed_finite_support_errors','five_unsupported_rows_independent_requery')});print('finite support errors',len(errors),'unsupported requery hits',sum(len(r['independent_positive_support_intervals'])for r in tests))
