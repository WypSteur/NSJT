import sys,numpy as np,shapely
from pathlib import Path
sys.path.insert(0,'tools');import p40r_clearance as c
D=c.DATA;out=D/'p40r/independent_road_source_layers01';out.mkdir();rows=c.load(D/'p40r/boundary_road_crossings01.json')['crossings'];source=np.load(D/'p40/context01/boundaries.npz')['source_triangles'];index=c.TerrainIndex(source.reshape(-1,3),np.arange(len(source)*3).reshape(-1,3));normal=np.cross(source[:,1]-source[:,0],source[:,2]-source[:,0]);length=np.linalg.norm(normal,axis=1);vertical=np.abs(normal[:,2])<length*1e-6;vt=source[vertical];vids=np.flatnonzero(vertical);tree=shapely.STRtree(shapely.convex_hull(shapely.multipoints(vt[:,:,:2])));answer=[]
for ordinal,r in enumerate(rows):
 p=np.array(r['world_xy']);road_z=r['protected_road_edge_z_m'];hits=index.sample([p])[0];below=[(i,z)for i,z in hits if z<=road_z+1e-5];above=[(i,z)for i,z in hits if z>road_z+1e-5];vertical_hits=[]
 for vi in tree.query(shapely.Point(p),predicate='dwithin',distance=1e-5):
  tri=vt[vi];zs=[]
  for a,b in zip(tri,np.roll(tri,-1,axis=0)):
   d=b-a;den=d[:2]@d[:2]
   if den<1e-15:
    if np.linalg.norm(p-a[:2])<1e-5:zs.extend([a[2],b[2]])
   else:
    u=np.clip((p-a[:2])@d[:2]/den,0,1);q=a+u*d
    if np.linalg.norm(q[:2]-p)<1e-5:zs.append(q[2])
  if len(zs)>1:vertical_hits.append({'source_facet':int(vids[vi]),'z_interval_m':[float(min(zs)),float(max(zs))],'spans_road_edge_height':bool(min(zs)-.025<=road_z<=max(zs)+.025)})
 answer.append({'ordinal':ordinal,'world_xy':p.tolist(),'road_edge_z_m':road_z,'original_crossing_source_z_m':r['source_z_m'],'original_source_road_z_gap_m':abs(r['height_difference_m']),'actual_nonvertical_source_heights_m':sorted(set(round(z,6)for _,z in hits)),'nearest_actual_below_source':max(below,key=lambda x:x[1])if below else None,'nearest_actual_above_source':min(above,key=lambda x:x[1])if above else None,'actual_vertical_facet_intervals':vertical_hits,'source_consumer':r['source_provenance']['source_consumer']['id'],'source_mesh_names':r['source_provenance']['source_consumer']['source_names'],'interpretation':'XYedgecrossingaloneisnot3Dcontactornativecollision. Distinctlower/upperopenfacetsremainindependent; originalstagehasnotbeeninterpretedasclosedsolid.'})
result={'schema':'nsjt-p40r-independent-road-source-layer-review/1','source_crossing_report_sha256':c.sha(D/'p40r/boundary_road_crossings01.json'),'source_geometry_sha256':c.sha(D/'p40/context01/boundaries.npz'),'crossings':answer,'count':len(answer),'different_z_direct_edge_pairs':sum(x['original_source_road_z_gap_m']>.1for x in answer),'vertical_source_intervals_spanning_road':sum(y['spans_road_edge_height']for x in answer for y in x['actual_vertical_facet_intervals']),'runtime_driving':'PreserveboundedpriorP35R2evidence;no newnativeclaim'};c.save(out/'review.json',result);print(c.json.dumps({k:v for k,v in result.items()if k!='crossings'}));print([(x['ordinal'],x['actual_nonvertical_source_heights_m'],x['actual_vertical_facet_intervals'])for x in answer])
