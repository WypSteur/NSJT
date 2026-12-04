import sys,json,collections,zipfile
from pathlib import Path
import numpy as np,shapely
sys.path.insert(0,'tools');import p40r_clearance as c
D=c.DATA;out=D/'p40r/independent_collars02';out.mkdir()
a=np.load(D/'p40r/boundary_repair02/generated_geometry.npz');reports=c.load(D/'p40r/boundary_repair02/reports.json');accepted=[r for r in reports if r['status']=='Generated3DCollar'];collars=np.array([a['vertices'][r['generated_transition_face']]for r in accepted]);np.savez_compressed(out/'collars.npz',vertices=collars.reshape(-1,3),triangles=np.arange(len(collars)*3).reshape(-1,3))
c.audit(out/'collars.npz',out/'full_original_scope')
index=c.TerrainIndex(collars.reshape(-1,3),np.arange(len(collars)*3).reshape(-1,3));contacts=c.load(out/'full_original_scope/contacts.json');pairs=[]
with zipfile.ZipFile(c.BASE) as z:
 scene={r['id']:r for r in c.source_obstacles(z)};defs=json.loads(z.read(c.PREFIX+'art/forest/managedItemData.json'))
 for row in contacts:
  if row['kind']=='original_forest':
   member,ordinal=row['id'].rsplit(':',1);r=c.lines(z.read(member))[int(ordinal)-1];tri,_=c.payload_triangles(z.read(defs[r['type']]['shapeFile'].lstrip('/')));source=tri@np.asarray(r['rotationMatrix']).reshape(3,3)*r['scale']+r['pos']
  else:
   r=scene[row['id']]['record'];tri,_=c.payload_triangles(z.read(r['shapeName'].lstrip('/')));source=c.actual_points(tri.reshape(-1,3),r).reshape(-1,3,3)
  found=index.compare_triangles(source,burial_screen=False,include_all_pairs=True)
  for si,ci in found['all_contact_pairs']:
   classification=c.classify_contact(source[si],collars[ci]);pairs.append({'source':row['id'],'kind':row['kind'],'source_facet':si,'collar_index':ci,**classification})
road=np.load(D/'p33/engineering03/haruna_akagi_3_7500_3301/geometry.npz');road_index=c.TerrainIndex(road['vertices'],road['triangles']);road_contacts=index.compare_triangles(road_index.tri,burial_screen=False)
candidate=c.load(c.CANDIDATE) if hasattr(c,'CANDIDATE') else c.load(D/'p33/engineering03/haruna_akagi_3_7500_3301/candidate.json')
frames=candidate['frames'];lane=shapely.Polygon([r['cross_section'][0][:2]for r in frames]+[r['cross_section'][-1][:2]for r in frames[::-1]])
per=[];source=np.load(D/'p40/context01/boundaries.npz')['source_triangles'];ledger=c.load(D/'p40/context01/source_boundary_ledger.json');offset=0;facet_id={}
for r in ledger:
 for i in range(offset,offset+r['triangles']):facet_id[i]={'id':r['id'],'local_facet':i-offset,'source_names':r['source_names']}
 offset+=r['triangles']
for i,r in enumerate(accepted):
 footprint=shapely.MultiPoint(collars[i,:,:2]).convex_hull
 points=np.concatenate((collars[i],collars[i].mean(0)[None]));height_samples=road_index.sample(points);envelope=[{'point':point.tolist(),'height_above_road_m':float(point[2]-height)}for point,values in zip(points,height_samples)for _,height in values if -.05<=point[2]-height<=3]
 per.append({'collar_index':i,'road_xy_distance_m':float(footprint.distance(lane)),'intersects_road_xy':bool(footprint.intersects(lane)),'vehicle_envelope_samples':envelope,'source_vertical_evidence':[{'global_facet':j,'owner':facet_id[j],'triangle':source[j].tolist()}for j in r['source_vertical_facet_evidence']], 'continued_source_cliff_height_m':r['continued_authored_cliff_height_m'],'generated_collar_width_m':r['collar_reach_m'],'actual_generated_triangle':collars[i].tolist()})
result={'schema':'nsjt-p40r-independent-collar-qa/1','input_repair_sha256':c.sha(D/'p40r/boundary_repair02/generated_geometry.npz'),'input_seed_sha256':c.sha(D/'p40r/terrain_seed03/regional_geometry.npz'),'collars':per,'contact_classifications':dict(collections.Counter(r['classification']for r in pairs)),'actual_source_contact_pairs':len(pairs),'road_surface_contact_pairs':road_contacts['surface_contact_pairs'],'road_vehicle_envelope_sample_hits':sum(len(r['vehicle_envelope_samples'])for r in per),'source_or_road_changed':False,'native_visual_collision':'Unknown','interpretation':'Actual surfaces checked, not projected solids. Source edge contact and deliberate original-cliff continuation are distinct from positive-area coplanar overlap or transverse interior penetration. All original geometry details retained; active native LOD unknown.'}
c.save(out/'source_contact_pairs.json',pairs);c.save(out/'review.json',result);print(json.dumps(result))
