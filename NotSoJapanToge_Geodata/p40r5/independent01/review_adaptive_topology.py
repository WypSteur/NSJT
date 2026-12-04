import json,sys
from pathlib import Path
import numpy as np,shapely
sys.path.insert(0,str(Path.cwd()/'tools'))
from p40r5_adaptive import edge_index,frontier
D=Path('D:/NotSoJapanToge_Geodata');name=sys.argv[1];a=np.load(D/'p40r5'/name/'geometry.npz');old=np.load(D/'p40r3/coverage_composition03/geometry.npz');sel=set(np.load(D/'p40r5'/name/'selected_original_faces.npy'));r=json.loads((D/f'p40r5/independent01/{name}_independent_replay.json').read_text());o,_,_=frontier(old['vertices'],old['triangles'],sel,edge_index(old['triangles']),np.isin(old['roles'],(0,1)));segs=np.array([v['world_xyz']for v in o]);tree=shapely.STRtree(shapely.linestrings(segs[:,:,:2]));rows=[]
for e in r['unmatched_new_edges_with_nearby_actual_retained_finite_triangles']:
 q=np.array(e['world_xyz']);mid=q.mean(0);c=[]
 for j in tree.query(shapely.Point(mid[:2]),predicate='dwithin',distance=2e-7):
  p=segs[j];d=p[1]-p[0];u=np.clip((mid-p[0])@d/(d@d),0,1);gap=np.linalg.norm(mid-p[0]-u*d)
  if gap<2e-7:c.append([int(j),float(gap),o[j]['vertex_ids'],o[j]['outside_faces']])
 if c:rows.append(dict(e,actual_original_indexed_frontier=c))
res={'unmatched_new_edges_on_actual_retained_interface':len(rows),'rows':rows};(D/f'p40r5/independent01/{name}_frontier_gaps.json').write_text(json.dumps(res,indent=2));print('FRONTIERGAPS',len(rows))
v=a['vertices'];nt=a['triangles'][a['input_triangle']<0];ed,ct=np.unique(np.sort(np.r_[nt[:,[0,1]],nt[:,[1,2]],nt[:,[2,0]]],axis=1),axis=0,return_counts=True);free=ed[ct==1];domain=shapely.union_all(shapely.polygons(old['vertices'][old['triangles'][sorted(sel)],:2]));mid=v[free].mean(1);dist=shapely.distance(shapely.points(mid[:,:2]),domain.boundary);inside=shapely.contains(domain,shapely.points(mid[:,:2]));internal=inside&(dist>2e-7);rows=[{'edge':e.tolist(),'midpoint':m.tolist(),'distance_to_patch_outer_m':float(d)}for e,m,d in zip(free[internal],mid[internal],dist[internal])];union=shapely.union_all(shapely.polygons(v[nt,:2]));overlap_area=float(shapely.area(shapely.polygons(v[nt,:2])).sum()-union.area);r={'patch_new_free_edges':len(free),'new_free_edges_strictly_inside_domain_beyond_2e_7_m':len(rows),'nonmanifold_new_edges_gt2':int((ct>2).sum()),'examples':rows,'projected_new_facets_sum_minus_union_m2':overlap_area,'selected_domain_union_new_union_symdiff_m2':float(domain.symmetric_difference(union).area),'normalization_perimeter_band_m2':float(domain.length*1e-7)};(D/f'p40r5/independent01/{name}_local_topology.json').write_text(json.dumps(r,indent=2));print(json.dumps({k:v for k,v in r.items()if k!='examples'},indent=2))
