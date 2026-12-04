"""Independent indexed-cut reconstruction and finite support replay; no new candidate."""
import sys, json, hashlib, collections
from pathlib import Path
import numpy as np
import shapely
from shapely.geometry import shape
sys.path.insert(0,str(Path.cwd()/'tools'))
from p40r_clearance import TerrainIndex
D=Path(r'D:\NotSoJapanToge_Geodata'); O=D/'p40r7/independent01'; F=D/'p40r7/fallback_scoped01'
def load(p): return json.loads(p.read_text())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def interval(seg, tri, tol=1e-7):
 n=np.cross(tri[1]-tri[0],tri[2]-tri[0]); area=np.linalg.norm(n)
 if area<=1e-12:return None
 n/=area
 if np.max(abs((seg-tri[0])@n))>tol:return None
 keep=[i for i in range(3)if i!=np.argmax(abs(n))]
 uv=np.linalg.solve((tri[1:,keep]-tri[0,keep]).T,(seg[:,keep]-tri[0,keep]).T).T
 w=np.c_[1-uv.sum(1),uv];lo=0.;hi=1.
 for k in range(3):
  eps=tol*np.linalg.norm(tri[(k+2)%3]-tri[(k+1)%3])/area;delta=w[1,k]-w[0,k]
  if abs(delta)<1e-20:
   if w[0,k]<-eps:return None
  elif delta>0:lo=max(lo,(-eps-w[0,k])/delta)
  else:hi=min(hi,(-eps-w[0,k])/delta)
 return [max(0.,lo),min(1.,hi)]if lo<hi else None
def union(rows):
 out=[]
 for a,b in sorted(rows):
  if b<=a:continue
  if out and a<=out[-1][1]+1e-12:out[-1][1]=max(out[-1][1],b)
  else:out.append([a,b])
 return out
report=load(F/'report.json'); pins={p:sha(Path(p))==h for p,h in report['inputs'].items()}
a=np.load(D/'p40r3/coverage_composition03/geometry.npz');v,t=a['vertices'],a['triangles']
isolation=shape(load(F/'isolation.geojson')['geometry']);chosen=shapely.intersects(shapely.polygons(v[t,:2]),isolation)
# A distinct adjacency construction, not the producer's weighted bincount.
adj=collections.defaultdict(list)
for i,face in enumerate(t):
 for j in range(3):adj[tuple(sorted((int(face[j]),int(face[(j+1)%3]))))].append(i)
front=np.array(sorted(e for e,faces in adj.items()if any(chosen[faces])and not all(chosen[faces])),int)
selected=np.load(F/'selected_generated_faces.npy');original=load(D/'p40r3/coverage_composition03/manifest.json')
flags={int(c['owner']):c['collisionType']!='None'for c in original['chunks']}
physical_count=sum(chosen[i]and flags[int(owner)]for i,owner in enumerate(a['owners']))
f=np.load(D/'p33/landscape03/terrain_geometry.npz');layers=[('frozen_P35R_landscape',f['vertices'][f['triangles']])]
source=np.load(D/'p40/context01/boundaries.npz')['source_triangles'];ledger=load(D/'p40/context01/source_boundary_ledger.json');bounds={r['id']:r for r in load(D/'p40/context01/source_scene_bounds.json')};offset=0;q=[];consumers=[]
for row in ledger:
 count=row['triangles'];record=bounds[row['id']]
 if record.get('collisionType')=='Visible Mesh Final'and record.get('hidden')is not True:q.append(source[offset:offset+count]);consumers.append(row['id'])
 offset+=count
assert offset==len(source)
layers += [('catalog_physical_ground_road',np.concatenate(q)),('OptionB_distinct_sheets',np.load(D/'p40r/inputs01/source_planes.npz')['triangles'])]
indices=[(label,TerrainIndex(q.reshape(-1,3),np.arange(q.size//3).reshape(-1,3)))for label,q in layers]
def replay(segments):
 rows=[]
 for seg in segments:
  ivs=[];candidates=0
  box=np.array([seg.min(0)-1e-7,seg.max(0)+1e-7])
  for label,index in indices:
   ids=index.bounds_candidates(box);candidates+=len(ids)
   for j in ids:
    iv=interval(seg,index.tri[j])
    if iv:ivs.append(iv)
  rows.append({'coverage':union(ivs),'candidate_facets':candidates})
 return rows
frontrows=replay(v[front]);reported=load(F/'frontier.json')
oldrows=load(D/'p40r6/interfaces_audit01/boundary.json')['rows'];required=[r for r in oldrows if r['disposition']in('Introduced unsupported boundary; closure required','Reheighted inherited exterior; closure required')]
seamrows=replay(np.array([r['segment_m']for r in required]))
contour=load(F/'root_fallback_contour.json');points=np.array([r['segment_m']for r in contour['contacts']]);pts,inv=np.unique(points.reshape(-1,3),axis=0,return_inverse=True);edge=set(tuple(sorted(e))for e in inv.reshape(-1,2));degree=collections.Counter(i for e in edge for i in e);ends=pts[[i for i,d in degree.items()if d!=2]]
result={'schema':'nsjt-p40r7-independent-fallback-review/1','review_script_sha256':sha(Path(__file__)),'input_hashes_exact':pins,'selected_faces_exact':bool(np.array_equal(np.flatnonzero(chosen),selected)),'selected_faces':int(chosen.sum()),'selected_physical_faces':int(physical_count),'actual_indexed_frontier_edges':len(front),'reported_frontier_edges_exact':bool(np.array_equal(front,np.array([r['edge']for r in reported]))),'frontier_total_length_m':float(np.linalg.norm(v[front[:,1]]-v[front[:,0]],axis=1).sum()),'supported_frontier_edges':sum(r['coverage']==[[0.,1.]]for r in frontrows),'frontier_any_finite_coverage':sum(bool(r['coverage'])for r in frontrows),'changed_seam_edges':len(seamrows),'supported_changed_seam_edges':sum(r['coverage']==[[0.,1.]]for r in seamrows),'physical_catalog_consumers_exact':consumers==report['physical_catalog_consumers'],'root_report_contact_graph':{'segments':len(edge),'vertices':len(pts),'non_degree_two_vertices':{str(i):d for i,d in degree.items()if d!=2},'open_endpoints_m':ends.tolist(),'endpoint_gap_m':float(np.linalg.norm(ends[1]-ends[0]))if len(ends)==2 else None,'scope':'Independent exact graph of actual reported contacts, not an independent full triangle/triangle contact search'},'frontier_rows':frontrows,'changed_seam_rows':seamrows,'decision':'Reject this exact-height indexed cut fallback: the replacement layers do not connect its actual frontier. This does not exclude other mixed reconstructions. No visibility/native/composition approval.','qualified':False}
(O/'fallback_scoped_replay01.json').write_text(json.dumps(result,indent=2)+'\n')
print({k:v for k,v in result.items()if k not in('frontier_rows','changed_seam_rows','input_hashes_exact')})
