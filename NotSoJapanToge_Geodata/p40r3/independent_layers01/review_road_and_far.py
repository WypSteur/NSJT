import json,numpy as np,shapely
from pathlib import Path
D=Path(r'D:/NotSoJapanToge_Geodata');O=D/'p40r3/independent_layers01';l=json.loads((D/'p40/context01/source_boundary_ledger.json').read_text());T=np.load(D/'p40/context01/boundaries.npz')['source_triangles'];parts=[];off=0
for x in l:
 n=x['triangles']
 if any('_road_'in n.lower()for n in x['source_names']):parts.append(T[off:off+n])
 off+=n
P=shapely.polygons(np.concatenate(parts)[:,:,:2]);P=P[shapely.area(P)>1e-10];tree=shapely.STRtree(P);r=json.loads((O/'forest_semantics01.json').read_text());frames=json.loads((D/'p33/engineering03/haruna_akagi_3_7500_3301/candidate.json').read_text())['frames'];lane=shapely.Polygon([x['cross_section'][0][:2]for x in frames]+[x['cross_section'][-1][:2]for x in frames[::-1]])
for x in r:
 p=shapely.Point(x['record']['pos'][:2]);j=tree.nearest(p);x['root_to_original_road_projection_m']=float(p.distance(P[j]));x['root_to_frozen_connector_lane_m']=float(p.distance(lane));print(x['consumer'].split(':')[-1],x['root_to_original_road_projection_m'],x['root_to_frozen_connector_lane_m'])
(O/'forest_semantics02.json').write_text(json.dumps(r,indent=2)+'\n')
# Actual inherited owner metadata and slope decisions, before and after bounded refine.
a=np.load(D/'p40r2/layered_ownership03/unified_geometry.npz');b=np.load(D/'p40r3/local_ordinary02/geometry.npz');old=a['vertices'][a['triangles']];new=b['vertices'][b['triangles']];origin=b['input_triangle']
def slopes(q):
 n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);return np.degrees(np.arctan2(np.linalg.norm(n[:,:2],axis=1),abs(n[:,2])))
s0=slopes(old);s1=slopes(new);bad=np.flatnonzero((s1>45)&(s1>s0[origin]+1e-7));m=json.loads((D/'p40r/terrain_seed05/manifest.json').read_text());rows=[]
for i in bad:
 owner=int(b['owners'][i]);chunk=m['chunks'][owner];foot=shapely.Polygon(new[i,:,:2]);road_distance=float(foot.distance(lane));nearestsource=float(foot.distance(shapely.union_all(P[tree.query(foot.buffer(500))])))if len(tree.query(foot.buffer(500)))else None;rows.append({'face':int(i),'original_input_face':int(origin[i]),'parent_original_slope_degrees':float(s0[origin[i]]),'new_slope_degrees':float(s1[i]),'source_owner':owner,'preexisting_chunk_policy':chunk,'actual_facet_min_connector_distance_m':road_distance,'actual_facet_min_source_road_projection_m':nearestsource,'vertices':new[i].tolist()})
report={'schema':'p40r3-independent-inherited-far-domain/1','changed_steep_faces':rows,'qualification':'Inherited render-only owner policy is real and predates refinement. This supports distant visual role for entire owner chunks, not relabeling individual failures. Do not claim physical support or waive source/vehicle geometry clearance. Ordinary colliding soil remains subject to45degree screen.'};(O/'far_domain_review.json').write_text(json.dumps(report,indent=2)+'\n');print('farowners',sorted(set(x['source_owner']for x in rows)),len(rows));print('actualminroad',min(x['actual_facet_min_connector_distance_m']for x in rows));print('policy',[{k:x['preexisting_chunk_policy'].get(k)for k in('id','collisionType','distance_from_road_m')}for x in rows[:1]+rows[-1:]])
