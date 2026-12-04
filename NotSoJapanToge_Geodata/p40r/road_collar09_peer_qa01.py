import sys,collections,zipfile
from pathlib import Path
import numpy as np
sys.path.insert(0,'tools');import p40r_clearance as c
D=c.DATA;out=D/'p40r/independent_road_collars09_01';out.mkdir();parts=[];faces=[];owners=[]
for folder in sorted((D/'p40r/boundary_road_collars09').iterdir()):
 if not folder.is_dir() or not (folder/'geometry.npz').is_file():continue
 a=np.load(folder/'geometry.npz');offset=sum(len(v)for v in parts);parts.append(a['vertices']);faces.append(a['triangles']+offset);owners.extend([folder.name]*len(a['triangles']))
v=np.concatenate(parts);t=np.concatenate(faces);np.savez_compressed(out/'geometry.npz',vertices=v,triangles=t);summary=c.audit(out/'geometry.npz',out/'full_original_scope');contacts=c.load(out/'full_original_scope/contacts.json');index=c.TerrainIndex(v,t);pairs=[]
with zipfile.ZipFile(c.BASE)as z:
 scene={r['id']:r for r in c.source_obstacles(z)};defs=c.json.loads(z.read(c.PREFIX+'art/forest/managedItemData.json'))
 for row in contacts:
  if row['kind']=='original_forest':
   member,ordinal=row['id'].rsplit(':',1);r=c.lines(z.read(member))[int(ordinal)-1];local,_=c.payload_triangles(z.read(defs[r['type']]['shapeFile'].lstrip('/')));source=local@np.asarray(r['rotationMatrix']).reshape(3,3)*r['scale']+r['pos']
  elif row['kind']=='frozen_road':
   a=np.load(D/'p33/engineering03/haruna_akagi_3_7500_3301/geometry.npz');source=a['vertices'][a['triangles']]
  else:
   r=scene[row['id']]['record'];local,_=c.payload_triangles(z.read(r['shapeName'].lstrip('/')));source=c.actual_points(local.reshape(-1,3),r).reshape(-1,3,3)
  found=index.compare_triangles(source,burial_screen=False,include_all_pairs=True)
  for si,gi in found['all_contact_pairs']:pairs.append({'source':row['id'],'kind':row['kind'],'source_facet':si,'generated_face':gi,'collar':owners[gi],**c.classify_contact(source[si],index.tri[gi])})
result={'schema':'nsjt-p40r-independent-road-collars/1','prototype_manifest_sha256':c.sha(D/'p40r/boundary_road_collars09/manifest.json'),'geometry_sha256':c.sha(out/'geometry.npz'),'triangles':len(t),'source_scope':summary['scope'],'contact_consumers':summary['contact_consumers'],'contact_classifications_by_kind':{k:dict(collections.Counter(r['classification']for r in pairs if r['kind']==k))for k in sorted({r['kind']for r in pairs})},'above_root_consumers':summary['above_root_consumers'],'unknown_consumers':summary['unknown_consumers'],'native_visual_collision':'Unknown','interpretation':'Actualfacepenetrations are distinguished from intended road/source edgecontact. XY overlap is broad-phase only, never solid occupancy.'};c.save(out/'source_contact_pairs.json',pairs);c.save(out/'review.json',result);print(c.json.dumps(result))

