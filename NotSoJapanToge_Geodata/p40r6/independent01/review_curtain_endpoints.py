import sys,json,pathlib,numpy as np,collections
from scipy.spatial import cKDTree
D=pathlib.Path(r'D:\NotSoJapanToge_Geodata'); rows=json.loads((D/'p40r6/joint05/contacts.json').read_text())['pairs']; comps=json.loads((D/'p40r4/infrastructure03/components.json').read_text()); proofs=json.loads((D/'p40r6/joint05_curtain_review03/components.json').read_text());out=[]
for proof in proofs:
 c=next(c for c in comps if c['id']==proof['component']); pairs=[r for r in rows if r['consumer']==c['consumer'] and r['source_facet']in c['source_facets'] and r['generated_collision_enabled']and r['attribution']=='Unresolved new contact extent'];segs=[]
 for r in pairs:
  pp=np.array(r['contact']['witnesses']);segs.append(np.array([pp[0],pp[-1]]))
 pts=np.array(segs).reshape(-1,3);parent=np.arange(len(pts))
 def find(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=int(parent[i])
  return int(i)
 for i,j in cKDTree(pts).query_pairs(1e-6):
  a,b=find(i),find(j);parent[max(a,b)]=min(a,b)
 edges=set(tuple(sorted([find(i),find(i+1)]))for i in range(0,len(pts),2));graph=collections.defaultdict(set)
 for a,b in edges:
  if a!=b:graph[a].add(b);graph[b].add(a)
 for ex in proof['section_checks']:
  if not ex.get('finite_section_extremum_endpoint'):continue
  dist=np.linalg.norm(pts-np.array(ex['point']),axis=1); i=int(dist.argmin());k=find(i); out.append({'component':c['id'],'source_facet':ex['source_facet'],'point':ex['point'],'nearest_contact_endpoint_m':float(dist[i]),'aggregate_unique_segment_degree':len(graph[k]),'neighbors':[pts[j].tolist()for j in graph[k]],'boundary_distance_m':ex['boundary_distance_m']})
print(json.dumps(out,indent=2));(D/'p40r6/independent01/curtain_extrema_endpoint_graph01.json').write_text(json.dumps(out,indent=2)+'\n')
