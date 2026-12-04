"""Independent actual finite root/soil intersections; no source geometry edits."""
import json,sys,hashlib,collections
from pathlib import Path
import numpy as np,shapely
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path.cwd()/'tools'))
from p40r2_scenery import SourceCache
from p40r3_contacts import collision_facet_ids
D=Path(r'D:\NotSoJapanToge_Geodata');O=D/'p40r7/independent01';J=D/'p40r7/joint04'
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def contact(a,b):
 # Centered plane-line solution and exact finite halfplanes, computed directly
 # from both actual triangles rather than reported contact labels/endpoints.
 origin=a[0];aa=a-origin;bb=b-origin;n=np.cross(aa[1],aa[2]);m=np.cross(bb[1]-bb[0],bb[2]-bb[0]);n/=np.linalg.norm(n);m/=np.linalg.norm(m);d=np.cross(n,m);length=np.linalg.norm(d)
 if length<1e-12:return None
 d/=length;p=np.linalg.solve(np.array([n,m,d]),np.array([0.,m@bb[0],0.]));lo=-np.inf;hi=np.inf
 for tri,normal in [(aa,n),(bb,m)]:
  for u,w in zip(tri,np.roll(tri,-1,axis=0)):
   inward=np.cross(normal,w-u);constant=float((p-u)@inward);slope=float(d@inward)
   if abs(slope)<1e-15:
    if constant<-1e-12:return None
   elif slope>0:lo=max(lo,-constant/slope)
   else:hi=min(hi,-constant/slope)
 if not np.isfinite(lo+hi)or hi-lo<=1e-5:return None
 return np.array([origin+p+lo*d,origin+p+hi*d])
a=np.load(J/'geometry.npz');root=next(r for r in load(D/'p40r4/roots07/root_catalog.json')['regions']if r['consumer'].endswith(':141'));cache=SourceCache()
try:
 source=cache.get(root['consumer']);node=source['triangles'][collision_facet_ids(source)]
finally:cache.close()
native=np.load(D/'p40/context01/boundaries.npz')['source_triangles'][root['source_soil_facet_ids']];foot=shapely.union_all(shapely.polygons(node[:,:,:2]));allq=a['vertices'][a['triangles']];ids=np.flatnonzero(shapely.intersects(shapely.polygons(allq[:,:,:2]),foot)&a['collision_enabled']);soil=np.r_[native,allq[ids]];segments=[]
for i,tri in enumerate(node):
 for j,q in enumerate(soil):
  if np.any(q.min(0)>tri.max(0)+1e-10)or np.any(q.max(0)<tri.min(0)-1e-10):continue
  seg=contact(tri,q)
  if seg is not None:segments.append({'node_facet':i,'soil_facet':j,'segment_m':seg.tolist()})
points=np.array([r['segment_m']for r in segments]).reshape(-1,3);pool=[];groups=[];mapping=[]
# Complete-link endpoint identity at the retained root contract's 1e-5 m.
for point in points:
 ident=next((i for i,group in enumerate(groups)if all(np.linalg.norm(point-p)<=1e-5 for p in group)),None)
 if ident is None:ident=len(groups);groups.append([]);pool.append(point)
 groups[ident].append(point);mapping.append(ident)
edges=set(tuple(sorted(e))for e in np.array(mapping).reshape(-1,2)if e[0]!=e[1]);adj=collections.defaultdict(set)
for u,v in edges:adj[u].add(v);adj[v].add(u)
seen=set();components=0
for i in adj:
 if i in seen:continue
 components+=1;todo=[i]
 while todo:
  k=todo.pop()
  if k in seen:continue
  seen.add(k);todo.extend(adj[k]-seen)
bad={str(i):len(rows)for i,rows in adj.items()if len(rows)!=2};maxweld=max((np.linalg.norm(np.array(g)[:,None]-np.array(g)[None,:],axis=2).max()for g in groups),default=0)
result={'schema':'nsjt-p40r7-independent-actual-root-contour/1','review_script_sha256':sha(__file__),'geometry_sha256':sha(J/'geometry.npz'),'actual_soil_facets_in_footprint':len(soil),'actual_finite_intersection_segments':len(segments),'unique_contact_edges':len(edges),'contact_vertices':len(adj),'contact_components':components,'non_degree_two_vertices':bad,'maximum_complete_link_endpoint_weld_m':float(maxweld),'closed_contour':components==1 and not bad,'segments':segments,'scope':'Actual finite contact contour only. Existing accepted original collar/access/bottom/top rules are not reopened; whole rim end closure and final candidate remain separate gates.'}
(O/'joint04_root_contour01.json').write_text(json.dumps(result,indent=2)+'\n');print({k:v for k,v in result.items()if k!='segments'})
