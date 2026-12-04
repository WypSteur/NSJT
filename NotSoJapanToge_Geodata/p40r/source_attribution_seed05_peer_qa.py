import sys,collections,zipfile,numpy as np
from pathlib import Path
sys.path.insert(0,'tools');import p40r_clearance as c
D=c.DATA;out=D/'p40r/clearance_seed05_attribution01';out.mkdir();terrain=c.TerrainIndex.from_npz(D/'p40r/terrain_seed05/regional_geometry.npz');contacts=c.load(D/'p40r/clearance_seed05_01/contacts.json');pairs=[];consumers=[]
with zipfile.ZipFile(c.BASE)as z:
 scene={r['id']:r for r in c.source_obstacles(z)};defs=c.json.loads(z.read(c.PREFIX+'art/forest/managedItemData.json'));registry=c.load(c.BASE.parent/'registry.json');res={r['output_path']:r['canonical_id']for r in registry['resources']};aliases={}
 for r in registry['sources']:aliases.setdefault(r['canonical_id'],[]).append(r.get('original_name',r['virtual_path']))
 for row in contacts:
  if row['kind'] not in ['original_scene','original_forest']:continue
  frame=None
  if row['kind']=='original_forest':
   member,ordinal=row['id'].rsplit(':',1);r=c.lines(z.read(member))[int(ordinal)-1];path=defs[r['type']]['shapeFile'];local,meta=c.payload_triangles(z.read(path.lstrip('/')));rot=np.asarray(r['rotationMatrix']).reshape(3,3);source=local@rot*r['scale']+r['pos'];frame=(np.asarray(r['pos']),np.linalg.inv(rot));source_names=row['source_names']
  else:
   r=scene[row['id']]['record'];path=r['shapeName'];local,meta=c.payload_triangles(z.read(path.lstrip('/')));source=c.actual_points(local.reshape(-1,3),r).reshape(-1,3,3);source_names=aliases.get(res.get(path.removeprefix('/'+c.PREFIX)),[])
  found=terrain.compare_triangles(source,burial_screen=False,include_all_pairs=True);local_results=[]
  for si,gi in found['all_contact_pairs']:
   info=c.classify_contact(source[si],terrain.tri[gi]);part=next((x for x in meta['geometry_parts']if x['first_triangle']<=si<x['first_triangle']+x['count']),None)
   rec={'source':row['id'],'kind':row['kind'],'source_facet':si,'generated_face':gi,'source_names':source_names,'part':part,**info}
   if frame is not None and info.get('witnesses'):rec['maximum_contact_height_along_original_local_up_m']=float(((np.asarray(info['witnesses'])-frame[0])@frame[1])[:,2].max())
   pairs.append(rec);local_results.append(rec)
  consumers.append({'id':row['id'],'kind':row['kind'],'source_names':source_names,'contact_classifications':dict(collections.Counter(x['classification']for x in local_results)),'source_burial_sample_depth_max_m':row['max_burial_sample_depth_m'],'interpretation':'Closedsetcontactisnotautomaticallydefect. Root/stemembedding, intendedsourceboundaries andoriginalLODvariantsneedexplicitdisposition; noopenmeshprojectedvolumeassumption.'})
result={'schema':'nsjt-p40r-source-attribution/1','terrain_sha256':c.sha(D/'p40r/terrain_seed05/regional_geometry.npz'),'input_clearance_sha256':c.sha(D/'p40r/clearance_seed05_01/contacts.json'),'contact_pairs':len(pairs),'classification_counts':dict(collections.Counter(x['classification']for x in pairs)),'original_source_changed':False,'native_active_lod':'Unknown','consumers':consumers};c.save(out/'pairs.json',pairs);c.save(out/'result.json',result);print(c.json.dumps({k:v for k,v in result.items()if k!='consumers'}))
