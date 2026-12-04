import json, numpy as np
from pathlib import Path
D=Path(r'D:/NotSoJapanToge_Geodata');O=D/'p40r3/independent_layers01';q=json.loads((D/'p40r2/historical_samples01/before_after.json').read_text());tri=np.load(D/'p40/context01/boundaries.npz')['source_triangles'];ledger=json.loads((D/'p40/context01/source_boundary_ledger.json').read_text());ranges=[];off=0
for x in ledger:ranges.append((off,off+x['triangles'],x));off+=x['triangles']
def closest(p,tr):
 n=np.cross(tr[1]-tr[0],tr[2]-tr[0]);n/=np.linalg.norm(n);h=p-((p-tr[0])@n)*n;drop=int(np.argmax(abs(n)));k=[i for i in range(3)if i!=drop];u,v=(tr[1]-tr[0])[k],(tr[2]-tr[0])[k];d=(h-tr[0])[k];den=u[0]*v[1]-u[1]*v[0];uv=np.array([(d[0]*v[1]-d[1]*v[0])/den,(u[0]*d[1]-u[1]*d[0])/den]);pts=[]
 if uv.min()>=-1e-10 and uv.sum()<=1+1e-10:pts.append(h)
 for a,b in zip(tr,np.roll(tr,-1,axis=0)):
  e=b-a;pts.append(a+np.clip((p-a)@e/(e@e),0,1)*e)
 j=np.argmin([np.linalg.norm(p-h)for h in pts]);return float(np.linalg.norm(p-pts[j])),pts[j]
rows=[]
for s in q['samples']:
 if s['sample_id']not in('p40r_boundary_sample_15','p40r_boundary_sample_3','p40r_boundary_sample_1822'):continue
 ids=[45851,45852,45853,45854]if s['sample_id']!='p40r_boundary_sample_1822'else[44439,44440]
 for c in s['successor']['actual_triangle_candidates']:
  p=np.array(c['nearest_world_xyz']);distances=[closest(p,tri[i])for i in ids];j=int(np.argmin([x[0]for x in distances]));i=ids[j];dist,foot=distances[j];src=next(x for lo,hi,x in ranges if lo<=i<hi);rows.append({'sample':s['sample_id'],'generated_point':p.tolist(),'generated_face':c['triangle_index'],'historical_scalar_height_residual_m':c['residual_to_original_facet_z_m'],'nearest_actual_original_wall_facet':i,'finite_3d_distance_m':dist,'closest_actual_wall_point':foot.tolist(),'source_consumer':src,'wall_triangle':tri[i].tolist(),'projected_xy_area_m2':float(abs(np.linalg.det(np.array([tri[i,1,:2]-tri[i,0,:2],tri[i,2,:2]-tri[i,0,:2]])))/2),'source_z_min_max_m':[float(tri[i,:,2].min()),float(tri[i,:,2].max())]})
report={'schema':'p40r3-independent-original-wall-distance/1','interpretation':'Historical scalar mismatches are not evidence of empty vertical gaps: immutable soko sheets connect the upper/lower source boundaries. Generated sample points lie approx80mm outside source footprint by original sampling convention; actual generated boundary closure still separately required. No source geometry changed.','samples':rows};(O/'source_wall_review.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))

