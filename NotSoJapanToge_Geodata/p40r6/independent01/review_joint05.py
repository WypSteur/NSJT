"""Independent actual finite caps, shared rim, and joined root replay for joint05."""
import sys,json,collections,itertools
from pathlib import Path
import numpy as np,shapely
from scipy.spatial import cKDTree
ROOT=Path(r'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter');sys.path.insert(0,str(ROOT/'tools'))
from p40_context import DATA,load,save,sha
from p40r2_scenery import SourceCache
from p40r3_contacts import collision_facet_ids
from p40r_clearance import TerrainIndex,contact_points

def plane_z(tri,xy):
 n=np.cross(tri[1]-tri[0],tri[2]-tri[0]);return tri[0,2]-(np.asarray(xy)-tri[0,:2])@n[:2]/n[2]
def interval(seg,tri,tol=1e-7):
 n=np.cross(tri[1]-tri[0],tri[2]-tri[0]);norm=np.linalg.norm(n)
 if norm<=1e-12:return None
 n/=norm
 if max(abs((seg-tri[0])@n))>tol:return None
 axis=int(np.argmax(abs(n)));keep=[j for j in range(3)if j!=axis];m=(tri[1:,keep]-tri[0,keep]).T
 uv=np.linalg.solve(m,(seg[:,keep]-tri[0,keep]).T).T;ww=np.c_[1-uv.sum(1),uv];lo=0.;hi=1.
 # Barycentric tolerance is converted using each actual altitude.
 for k in range(3):
  edge=tri[(k+2)%3]-tri[(k+1)%3];alt=norm/np.linalg.norm(edge);eps=tol/alt;d=ww[1,k]-ww[0,k]
  if abs(d)<1e-20:
   if ww[0,k]<-eps:return None
  elif d>0:lo=max(lo,(-eps-ww[0,k])/d)
  else:hi=min(hi,(-eps-ww[0,k])/d)
 return [max(0.,lo),min(1.,hi)]if lo<=hi else None

def contour(node,soil,tol=1e-5):
 ix=TerrainIndex(soil.reshape(-1,3),np.arange(len(soil)*3).reshape(-1,3));hits=ix.compare_triangles(node,include_all_pairs=True,burial_screen=False)['all_contact_pairs'];segments=[]
 for ni,si in hits:
  pp=contact_points(node[ni],soil[si])
  if len(pp)<2:continue
  a,b=max(itertools.combinations(pp,2),key=lambda ab:np.linalg.norm(ab[1]-ab[0]))
  if np.linalg.norm(b-a)>tol:segments.append([a,b])
 pts=np.array(segments).reshape(-1,3);parent=np.arange(len(pts))
 def find(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=int(parent[i])
  return int(i)
 for i,j in cKDTree(pts).query_pairs(tol):
  a,b=find(i),find(j);parent[max(a,b)]=min(a,b)
 edges=set(tuple(sorted([find(i),find(i+1)]))for i in range(0,len(pts),2));graph=collections.defaultdict(set)
 for a,b in edges:
  if a!=b:graph[a].add(b);graph[b].add(a)
 visited=set();components=0
 for seed in graph:
  if seed in visited:continue
  components+=1;todo=[seed]
  while todo:
   i=todo.pop()
   if i in visited:continue
   visited.add(i);todo.extend(graph[i]-visited)
 groups=collections.defaultdict(list)
 for i,p in enumerate(pts):groups[find(i)].append(p)
 weld=max((np.linalg.norm(np.array(g)[:,None]-np.array(g)[None,:],axis=2).max()for g in groups.values()),default=0)
 return {'segments':np.array(segments).tolist(),'connected_components':components,'non_degree_two_nodes':{str(k):len(v)for k,v in graph.items()if len(v)!=2},'maximum_endpoint_weld_m':float(weld),'maximum_contact_z_m':float(pts[:,2].max())if len(pts)else None,'closed_single_contour':bool(graph and components==1 and all(len(v)==2 for v in graph.values())and weld<=tol)}

name=sys.argv[1]if len(sys.argv)>1 else'joint05';p=DATA/'p40r6'/name;out=DATA/'p40r6/independent01'/(name+'_finite_replay03.json');a=dict(np.load(p/'geometry.npz'));v,t=a['vertices'],a['triangles'];q=v[t];normal=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);rr=load(p/'report.json');rimids=np.array(load(p/'rim.json')['final_new_face_indices']);cache=SourceCache();caps=[];provenance=[]
try:
 for consumer,ids in rr['source_cap_facets'].items():
  s=cache.get(consumer)
  for i in ids:caps.append(s['triangles'][i]);provenance.append({'consumer':consumer,'source_face':i,'collisionType':s['record'].get('collisionType')})
 root=next(r for r in load(DATA/'p40r4/roots07/root_catalog.json')['regions']if r['consumer'].endswith(':141'));obj=cache.get(root['consumer']);node=obj['triangles'][collision_facet_ids(obj)];source=np.load(DATA/'p40/context01/boundaries.npz')['source_triangles'][root['source_soil_facet_ids']];support=np.concatenate([cache.get(r['source_consumer'])['triangles']for r in root['source_soil_ownership']]);other_support=np.concatenate([cache.get(c)['triangles']for c in sorted(set(rr['source_cap_facets'])|set(r['source_consumer']for r in root['source_soil_ownership']))]);source_policy=[{'consumer':r['source_consumer'],'collisionType':cache.get(r['source_consumer'])['record'].get('collisionType')}for r in root['source_soil_ownership']]
finally:cache.close()
supporttree=shapely.STRtree(shapely.polygons(other_support[:,:,:2]));polys=shapely.polygons(q[:,:,:2]);tree=shapely.STRtree(polys);caps_report=[]
for src,prov in zip(caps,provenance):
 poly=shapely.Polygon(src[:,:2]);checks=[]
 for j in tree.query(poly,predicate='intersects'):
  if not a['collision_enabled'][j] or j in set(rimids) or abs(normal[j,2])<=1e-12:continue
  g=poly.intersection(polys[j]);xy=shapely.get_coordinates(g)
  if g.area<=1e-12 or not len(xy):continue
  dz=plane_z(q[j],xy)-plane_z(src,xy);checks.append({'generated_face':int(j),'maximum_soil_minus_cap_m':float(dz.max()),'minimum_soil_minus_cap_m':float(dz.min()),'area_m2':float(g.area)})
 caps_report.append({**prov,'maximum_soil_minus_cap_m':max((r['maximum_soil_minus_cap_m']for r in checks),default=None),'finite_overlap_count':len(checks),'worst':sorted(checks,key=lambda r:-r['maximum_soil_minus_cap_m'])[:3]})
# Global indexed incidence: every new free edge needs full finite source support.
edges=np.sort(np.r_[t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]],axis=1);ee,cc=np.unique(edges,axis=0,return_counts=True);free={tuple(e)for e in ee[cc==1]};newedges=set(tuple(sorted(e))for f in t[rimids]for e in zip(f,np.roll(f,-1)));rims=[]
for e in sorted(newedges&free):
 seg=v[list(e)];near=supporttree.query(shapely.LineString(seg[:,:2]),predicate='dwithin',distance=1e-7);intervals=[r for tri in other_support[near]if(r:=interval(seg,tri))];cursor=0.
 for lo,hi in sorted(intervals):
  if lo>cursor+1e-8:break
  cursor=max(cursor,hi)
 rims.append({'edge':[int(x)for x in e],'segment':seg.tolist(),'length_m':float(np.linalg.norm(seg[1]-seg[0])),'supported_parameter_extent':cursor,'fully_finite_supported':cursor>=1-1e-8})
foot=shapely.union_all(shapely.polygons(node[:,:,:2]));ids=np.flatnonzero(shapely.intersects(polys,foot)&a['collision_enabled']);soilids=np.setdiff1d(ids,rimids);soil=q[soilids];base=contour(node,np.r_[source,soil]);joined=contour(node,np.r_[source,soil,q[rimids]]);native=contour(node,source);si=TerrainIndex(np.r_[source,soil].reshape(-1,3),np.arange((len(source)+len(soil))*3).reshape(-1,3));nodes=np.unique(node.reshape(-1,3),axis=0);bounds=[]
for name,points in [('bottom',nodes[abs(nodes[:,2]-nodes[:,2].min())<=1e-5]),('top',nodes[abs(nodes[:,2]-nodes[:,2].max())<=1e-5])]:
 heights=si.sample(points);depth=[p[2]-z for p,rows in zip(points,heights)for _,z in rows];bounds.append({'kind':name,'all_finite_support':all(rows for rows in heights),'minimum_node_minus_soil_m':float(min(depth)),'maximum_node_minus_soil_m':float(max(depth))})
sd=shapely.union_all(shapely.polygons(source[:,:,:2]));gd=shapely.union_all(shapely.polygons(soil[:,:,:2]));overlap=sd.intersection(gd);outside=overlap.difference(sd.boundary.buffer(1e-7)).union(overlap.difference(gd.boundary.buffer(1e-7)));old=np.load(DATA/'p40r3/source_collision_owner01/geometry.npz');rootv=np.unique(old['triangles'][root['generated_soil_facet_ids']]);changes=np.linalg.norm(v[rootv]-old['vertices'][rootv],axis=1)
global_incidence={tuple(e):int(c)for e,c in zip(ee,cc)};rawpath=p/'unconformed_geometry.npz';prefix_review={}
if rawpath.exists():
 raw=np.load(rawpath);prefix_review={'actual_anchor_prefix_count':len(old['vertices']),'final_anchor_prefix_matches_raw_fitted_prefix':bool(np.array_equal(v[:len(old['vertices'])],raw['vertices'][:len(old['vertices'])])),'final_original_generated_prefix_xy_exact':bool(np.array_equal(v[:len(old['vertices']),:2],old['vertices'][:,:2])),'original_face_indices_exact':bool(np.array_equal(t[:len(old['triangles'])],old['triangles'])),'retained_collision_flags_exact':bool(np.array_equal(a['collision_enabled'][:len(old['triangles'])],old['collision_enabled']))}
r={'schema':'nsjt-p40r6-independent-joint05-finite-replay/1','geometry_sha256':sha(p/'geometry.npz'),'code_sha256':sha(Path(__file__)),'actual_source_caps':caps_report,'maximum_soil_minus_finite_cap_m':max(r['maximum_soil_minus_cap_m']for r in caps_report if r['maximum_soil_minus_cap_m']is not None),'caps_with_no_positive_area_collision_overlap':sum(r['maximum_soil_minus_cap_m']is None for r in caps_report),'prefix_review':prefix_review,'new_rim_edges_overincident':[list(map(int,e))for e in newedges if global_incidence[e]>2],'new_rim_facet_count':len(rimids),'new_rim_minimum_twice_area_m2':float(np.linalg.norm(normal[rimids],axis=1).min()),'new_free_rim_edges':rims,'all_new_free_rim_edges_have_finite_source_support':bool(rims and all(r['fully_finite_supported']for r in rims)),'source_soil_policies':source_policy,'scalar_without_rim_contour':base,'joined_actual_contour':joined,'original_source_contour':native,'joined_contact_above_original_collar_m':joined['maximum_contact_z_m']-native['maximum_contact_z_m'],'node_bottom_top_bounds':bounds,'source_generated_overlap_outside_both_1e_7_rims_m2':float(outside.area),'actual_released_root_vertices':int((changes>1e-9).sum()),'maximum_released_root_vertex_change_m':float(changes.max()),'scope':'Actual joint05 construction local finite replay only; no completed candidate or general curtain criterion approval','native_acceptance':'Unknown'}
save(out,r);print(json.dumps({k:v for k,v in r.items()if k not in('actual_source_caps','new_free_rim_edges','scalar_without_rim_contour','joined_actual_contour','original_source_contour')},indent=2))

