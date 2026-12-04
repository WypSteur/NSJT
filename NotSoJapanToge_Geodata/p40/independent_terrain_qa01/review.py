import sys,json,hashlib,zipfile,time
from pathlib import Path
import numpy as np
import shapely
from shapely.geometry import shape,Polygon,LineString
sys.path.insert(0,str(Path(r'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools')))
from p40_terrain import TerrainSampler
ROOT=Path(r'D:\NotSoJapanToge_Geodata\p40');OUT=ROOT/'independent_terrain_qa01'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text())
c=load(ROOT/'context01/context.json');m=load(ROOT/'terrain01/manifest.json')
a=np.load(ROOT/'terrain01/regional_geometry.npz');v=a['vertices'];t=a['triangles'];edges=a['boundary_edges']
geo=load(ROOT/'context01/protected.geojson');roles={f['properties']['role']:shape(f['geometry']) for f in geo['features']}
domain=shape(load(ROOT/'terrain01/domain.geojson'));exclusions=shape(load(ROOT/'terrain01/exclusions.geojson'))
polys=shapely.polygons(v[t,:2]);areas=shapely.area(polys);union=shapely.union_all(polys)
report={'schema':'nsjt-p40-independent-terrain-review/1','inputs':{str(p):sha(p) for p in [ROOT/'context01/context.json',ROOT/'context01/boundaries.npz',ROOT/'terrain01/manifest.json',ROOT/'terrain01/regional_geometry.npz']},'finite':bool(np.isfinite(v).all()),'positive_xy_triangles':bool(np.all(areas>0)), 'vertices':len(v),'triangles':len(t),'serialized_triangle_area_m2':float(areas.sum()),'triangle_union_area_m2':float(union.area),'domain_area_m2':float(domain.area),'missing_domain_area_m2':float(domain.difference(union).area),'outside_domain_area_m2':float(union.difference(domain).area),'triangle_overlap_area_m2':float(areas.sum()-union.area),'road_lane_overlap_area_m2':float(union.intersection(roles['road_lane']).area),'frozen_landscape_overlap_area_m2':float(union.intersection(roles['frozen_landscape03']).area),'source_ground_overlap_area_m2':float(union.intersection(roles['source_ground']).area)}
mid=v[edges,:2].mean(axis=1);distance=shapely.distance(shapely.points(mid),domain.boundary)
bad=np.where(distance>1e-5)[0];report['open_edges_away_from_intended_domain_boundary']=len(bad);report['maximum_open_edge_distance_from_boundary_m']=float(distance.max());report['bad_open_edge_examples']=[{'edge':v[edges[i]].tolist(),'distance_m':float(distance[i])} for i in bad[:12]]
# Check exact segment/cross-section vertices independently from serialized geometry.
b=np.load(ROOT/'context01/boundaries.npz');seg=b['boundary_world_xyz'];keep=shapely.distance(shapely.points(seg[:,:,:2].mean(axis=1)),roles['source_ground'].boundary)<.2;source=seg[keep]
nearest_tree=shapely.STRtree(shapely.linestrings(source[:,:,:2]))
near_source=np.where(shapely.distance(shapely.points(v[:,:2]),roles['source_ground'].boundary)<.081)[0]
if len(near_source):
 pairs,d=nearest_tree.query_nearest(shapely.points(v[near_source,:2]),return_distance=True,all_matches=False)
 ids=near_source[pairs[0]];ss=source[pairs[1]];ab=ss[:,1]-ss[:,0];u=np.clip(np.sum((v[ids,:2]-ss[:,0,:2])*ab[:,:2],axis=1)/np.maximum(np.sum(ab[:,:2]**2,axis=1),1e-20),0,1);z=ss[:,0,2]+u*ab[:,2];error=v[ids,2]-z
 report['source_boundary_samples']={'count':len(ids),'maximum_abs_height_residual_m':float(abs(error).max()),'p95_abs_height_residual_m':float(np.percentile(abs(error),95)),'above_1cm':int((abs(error)>.01).sum()),'above_10cm':int((abs(error)>.1).sum()),'examples':[{'point':v[ids[k]].tolist(),'source_boundary_z':float(z[k]),'residual_m':float(error[k]),'xy_gap_m':float(d[k])} for k in np.argsort(abs(error))[-8:][::-1]]}
# New terrain is not permitted to move original forest. Inspect actual retained roots.
sampler=TerrainSampler(ROOT/'terrain01');rows=[]
with zipfile.ZipFile(c['baseline_zip']) as z:
 for member in z.namelist():
  if member.endswith('.forest4.json'):
   for line in z.read(member).splitlines():
    if line.strip():rows.append(json.loads(line))
forest=np.asarray([x['pos'] for x in rows]);s=sampler.sample(forest[:,:2]);valid=s['valid'];dz=s['z'][valid]-forest[valid,2]
report['original_forest_vs_new_terrain']={'source_count':len(rows),'inside_new_generated_terrain':int(valid.sum()),'new_ground_above_original_root_over_10cm':int((dz>.1).sum()),'new_ground_below_root_over_10cm':int((dz<-.1).sum()),'height_delta_range_m':[] if not len(dz) else [float(dz.min()),float(dz.max())],'examples':[{'source_position':forest[np.where(valid)[0][k]].tolist(),'generated_z':float(s['z'][np.where(valid)[0][k]]),'delta_m':float(dz[k])} for k in np.argsort(abs(dz))[-8:][::-1]]}
# Independently check positive Jacobian for every serialized regional mapping cell.
q=np.load(ROOT/'terrain01/mapping.npz');ww=q['world'][q['simplices']];rr=q['source'][q['simplices']];wa=np.stack([ww[:,1]-ww[:,0],ww[:,2]-ww[:,0]],axis=2);ra=np.stack([rr[:,1]-rr[:,0],rr[:,2]-rr[:,0]],axis=2);det=np.linalg.det(ra@np.linalg.inv(wa));report['mapping']={'cells':len(det),'minimum_jacobian':float(det.min()),'all_positive':bool(np.all(det>0)),'anchor_residual_source_metres_max':m['mapping']['anchor_residual_source_metres_max'],'interpretation':'Continuous fold-free geographic reference adaptation; up to recorded residual, not exact route feature attribution.'}
report['known_limitations']=['No native rendering/contact check.','Triangle area/extent does not prove horizon or driver-view coverage.','Protected ground/road projection is a conservative selected-source subset; other scenery needs separate verification.','Boundary fit compares nearest actual exposed source segment; overlapping source LOD boundaries can remain ambiguous.']
OUT.joinpath('result.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps(report))
