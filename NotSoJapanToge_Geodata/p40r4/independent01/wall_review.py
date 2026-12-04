import sys,json,hashlib
from pathlib import Path
import numpy as np
ROOT=Path(r"C:/Users/WypSteur/Desktop/Not so Japan Toge/beamng-japan-codex-starter");sys.path.insert(0,str(ROOT/'tools'))
from p40r4_junction import segment_triangle_interval,interval_union
from p40r3_composition import finite_distance
D=Path(r"D:/NotSoJapanToge_Geodata");O=D/'p40r4/independent01';SP=D/'p40/context01/boundaries.npz';GP=D/'p40r3/coverage_composition03/geometry.npz'
S=np.load(SP)['source_triangles'];a=np.load(GP);v=a['vertices'];t=a['triangles'];raw=np.sort(np.r_[t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]],axis=1);edges,n=np.unique(raw,axis=0,return_counts=True);free=edges[n==1];E=v[free]
wallids=[44439,44440,45851,45852,45853,45854];walls=S[wallids];source_rows=[]
for i in wallids:
 tri=S[i]
 for k in range(3):
  edge=tri[[k,(k+1)%3]];length=float(np.linalg.norm(edge[1]-edge[0]));lo=edge.min(0)-1e-7;hi=edge.max(0)+1e-7
  cand=np.flatnonzero((S.max(1)>=lo).all(1)&(S.min(1)<=hi).all(1));hits=[]
  for j in cand:
   if j==i:continue
   iv=segment_triangle_interval(edge,S[j])
   if iv:hits.append({'facet':int(j),'interval':iv,'original_wall':int(j)in wallids})
  union=interval_union([r['interval']for r in hits]);coverage=sum(y-x for x,y in union)
  source_rows.append({'wall':i,'edge_local':k,'edge_xyz':edge.tolist(),'length_m':length,'neighbor_intervals':hits,'union':union,'uncovered_length_m':max(0.,1-coverage)*length})
rows=[]
for label,ids in [('lowercliff',[45851,45852,45853,45854]),('sample1822',[44439,44440])]:
 W=S[ids];lo=W.min((0,1))-.01;hi=W.max((0,1))+.01;cand=np.flatnonzero((E.max(1)>=lo).all(1)&(E.min(1)<=hi).all(1))
 for k in cand:
  e=E[k];hits=[]
  for i in ids:
   iv=segment_triangle_interval(e,S[i])
   if iv:hits.append({'facet':i,'interval':iv})
  union=interval_union([x['interval']for x in hits]);length=float(np.linalg.norm(e[1]-e[0]));cover=sum(y-x for x,y in union)*length
  distance=np.min(np.stack([finite_distance(e,np.repeat(S[i][None],2,axis=0)) for i in ids]),axis=0)
  rows.append({'region':label,'free_edge_vertex_ids':free[k].tolist(),'edge_xyz':e.tolist(),'length_m':length,'finite_wall_endpoint_distances_m':distance.tolist(),'covered_intervals':hits,'covered_length_m':cover,'uncovered_length_m':length-cover})
report={'schema':'nsjt-p40r4-original-wall-finite-coverage/1','source_sha256':hashlib.sha256(SP.read_bytes()).hexdigest(),'generated_sha256':hashlib.sha256(GP.read_bytes()).hexdigest(),'metric_tolerance_m':1e-7,'source_wall_edge_coverage':source_rows,'generated_free_edges_in_finite_wall_bounds':rows,'interpretation':['Walls are actual original finite25m sheets, never replacementcliffs.','A full-wall rim is required only where a generated/source region attaches; world-level manifoldness across unrelated sheets is not required.','Uncovered finite boundary segments at differing heights are not automatically25m holes: exact source ownership and exposed interface remain explicit.'],'native_ready':False}
(O/'wall_finite_coverage.json').write_text(json.dumps(report,indent=2)+'\n')
print('sourceedges',len(source_rows),'generatededges',len(rows))
for r in source_rows:print('wall-edge',r['wall'],r['edge_local'],'uncovered',r['uncovered_length_m'],'neighbors',[(x['facet'],x['interval'])for x in r['neighbor_intervals']])
for label in ['lowercliff','sample1822']:
 rr=[r for r in rows if r['region']==label];print(label,'edges',len(rr),'coveredlength',sum(x['covered_length_m']for x in rr),'alllength',sum(x['length_m']for x in rr),'full',sum(x['uncovered_length_m']<1e-6 for x in rr))
