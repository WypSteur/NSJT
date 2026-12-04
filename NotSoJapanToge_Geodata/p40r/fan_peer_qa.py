import sys,json,collections,zipfile
from pathlib import Path
import numpy as np
sys.path.insert(0,'tools');import p40r_clearance as c
D=c.DATA;out=D/'p40r/independent_fans02';out.mkdir();a=np.load(D/'p40r/boundary_repair02/generated_geometry.npz');b=np.load(D/'p40r/terrain_seed03/regional_geometry.npz');changed=np.flatnonzero(np.any(a['triangles'][:len(b['triangles'])]!=b['triangles'],axis=1));added=np.arange(len(b['triangles']),len(a['triangles']));ids=np.r_[changed,added];tri=a['vertices'][a['triangles'][ids]];np.savez_compressed(out/'modified_fans.npz',vertices=tri.reshape(-1,3),triangles=np.arange(len(tri)*3).reshape(-1,3));summary=c.audit(out/'modified_fans.npz',out/'full_original_scope');contacts=c.load(out/'full_original_scope/contacts.json');index=c.TerrainIndex(tri.reshape(-1,3),np.arange(len(tri)*3).reshape(-1,3));pairs=[]
with zipfile.ZipFile(c.BASE)as z:
 scene={r['id']:r for r in c.source_obstacles(z)};defs=json.loads(z.read(c.PREFIX+'art/forest/managedItemData.json'))
 for row in contacts:
  if row['kind']=='original_forest':
   member,ordinal=row['id'].rsplit(':',1);r=c.lines(z.read(member))[int(ordinal)-1];local,_=c.payload_triangles(z.read(defs[r['type']]['shapeFile'].lstrip('/')));source=local@np.asarray(r['rotationMatrix']).reshape(3,3)*r['scale']+r['pos']
  else:
   r=scene[row['id']]['record'];local,_=c.payload_triangles(z.read(r['shapeName'].lstrip('/')));source=c.actual_points(local.reshape(-1,3),r).reshape(-1,3,3)
  found=index.compare_triangles(source,burial_screen=False,include_all_pairs=True)
  for si,gi in found['all_contact_pairs']:pairs.append({'source':row['id'],'kind':row['kind'],'source_facet':si,'generated_face':int(ids[gi]),**c.classify_contact(source[si],tri[gi])})
result={'schema':'nsjt-p40r-independent-modified-fans/1','original_generated_vertices_unchanged':bool(np.array_equal(a['vertices'][:len(b['vertices'])],b['vertices'])),'changed_face_indices':changed.tolist(),'added_face_indices':added.tolist(),'actual_face_scope':len(ids),'source_scope':summary['scope'],'contact_consumers':summary['contact_consumers'],'contact_classifications':dict(collections.Counter(r['classification']for r in pairs)),'unknown_consumers':summary['unknown_consumers'],'input_repair_sha256':c.sha(D/'p40r/boundary_repair02/generated_geometry.npz'),'input_seed_sha256':c.sha(D/'p40r/terrain_seed03/regional_geometry.npz'),'native_visual_collision':'Unknown','interpretation':'All modified fans, not only the4newcliffjoiningfaces. Triangularsurfaceintersection classification, not a closedsolidmountain assumption.'};c.save(out/'source_contact_pairs.json',pairs);c.save(out/'review.json',result);print(json.dumps(result))
