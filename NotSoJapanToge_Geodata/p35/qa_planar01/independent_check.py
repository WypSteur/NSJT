from pathlib import Path
import hashlib,json,math,struct,subprocess,sys,zipfile,xml.etree.ElementTree as ET
from collections import Counter
import numpy as np
repo=Path.cwd();root=Path(r'D:\NotSoJapanToge_Geodata\p35\planar01');qa=Path(r'D:\NotSoJapanToge_Geodata\p35\qa_planar01')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
m=load(root/'manifest.json');poses=load(r'D:\NotSoJapanToge_Geodata\p33\engineering03\haruna_akagi_3_7500_3301\placements.json')
inputs={p:sha(p) for p in m['inputs']};assert inputs==m['inputs']
before={str(p):sha(p) for p in root.rglob('*') if p.is_file()}
checks=[];ns={'c':'http://www.collada.org/2005/11/COLLADASchema'}
for stage,row in m['stages'].items():
 with zipfile.ZipFile(row['source_terrain']['archive']) as z:
  source=[]
  for n in z.namelist():
   if n.endswith('items.level.json'):
    for line in z.read(n).decode('utf-8-sig').splitlines():
     if line.strip():
      record=json.loads(line)
      if record.get('class')=='TerrainBlock':source.append(record)
  assert len(source)==1
  source=source[0];raw=z.read(source['terrainFile'].lstrip('/'))
  assert hashlib.sha256(raw).hexdigest()==row['source_terrain']['sha256']
  assert raw[0]==9;size=struct.unpack_from('<I',raw,1)[0];assert size==256
  heights=np.frombuffer(raw,dtype='<u2',count=size*size,offset=5);assert heights.min()==heights.max()==16384
  assert set(raw[5+2*size*size:5+3*size*size])=={0};assert source['maxHeight']==0
 basis=np.array(source['rotationMatrix'],float).reshape(3,3);origin=np.array(source['position'],float)
 assert not np.array_equal(basis,np.eye(3))
 local=np.array([[0,0,0],[size*source['squareSize'],0,0],[size*source['squareSize'],size*source['squareSize'],0],[0,size*source['squareSize'],0]],float)@basis.T
 pose=poses[stage];a=math.radians(pose['yaw_degrees']);R=np.array([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1]])
 anchor=np.r_[pose['source_anchor_xy_m'],0.];translation=np.array(pose['translation_xyz_m']);expected=(local+origin-anchor)@R.T+anchor+translation
 record=row['scene'];xml=ET.fromstring((root/m['files'][record['shapeName'].lstrip('/')]['relative_file']).read_bytes())
 arrays={e.attrib['id']:np.fromstring(e.text,sep=' ') for e in xml.findall('.//c:source/c:float_array',ns)}
 vertices=arrays[record['name']+'-positions-array'].reshape(-1,3);normals=arrays[record['name']+'-normals-array'].reshape(-1,3);uv=arrays[record['name']+'-uv-array'].reshape(-1,2)
 assert np.array_equal(vertices,local);assert np.array_equal(uv,[[0,0],[1,0],[1,1],[0,1]])
 sr=np.array(record['rotationMatrix']).reshape(3,3);world=vertices@sr.T+record['position'];deviation=np.linalg.norm(world-expected,axis=1).max();assert deviation<1e-9
 tris=xml.find('.//c:triangles',ns);indices=np.fromstring(tris.find('c:p',ns).text,sep=' ',dtype=int).reshape(2,3,3);faces=indices[:,:,0]
 assert np.array_equal(faces,[[0,1,2],[0,2,3]])
 edges=Counter(tuple(sorted((int(f[i]),int(f[(i+1)%3])))) for f in faces for i in range(3));assert len(edges)==5 and sum(v==1 for v in edges.values())==4 and sum(v==2 for v in edges.values())==1
 cross=np.cross(world[faces[:,1]]-world[faces[:,0]],world[faces[:,2]]-world[faces[:,0]]);area=float(np.linalg.norm(cross,axis=1).sum()/2);expected_area=float((size*source['squareSize'])**2*abs(np.linalg.det(basis[:2,:2])))
 assert abs(area-expected_area)<1e-7;assert np.all(cross[:,2]>0);assert np.array_equal(normals,[[0,0,1],[0,0,1]])
 assert np.ptp(world[:,2])==0;assert abs(world[0,2]-(origin[2]+translation[2]))<1e-12
 assert record['scale']==[1,1,1] and record['collisionType']=='Visible Mesh Final'
 assert xml.find('.//c:node[@id="'+record['name']+'_surface1000"]',ns) is not None
 assert len({x.get('id') for x in xml.iter() if x.get('id')})==len([x for x in xml.iter() if x.get('id')])
 ids={x.get('id') for x in xml.iter() if x.get('id')}
 for el in xml.iter():
  for k in ('url','source','target'):
   if el.get(k,'').startswith('#'):assert el.get(k)[1:] in ids
 mapping=row['material_mapping'];material=mapping['candidate_definition'];assert material['groundType']=='ASPHALT' and material['Stages'][0]['baseColorMap']==mapping['source_definition']['diffuseMap'];assert mapping['tiling_equivalence']=='Unknown'
 checks.append({'stage':stage,'independent_corner_deviation_m':float(deviation),'area_m2':area,'source_altitude_m':float(origin[2]),'world_altitude_m':float(world[0,2]),'source_grid_samples':size,'bounds_derived_intervals':size,'source_basis_exact':basis.tolist(),'serialized_triangle_count':len(faces),'boundary_edges':4,'upward_normals':True,'unverified':['Native rendered/collision domain','Terrain shader/projection/tiling','Contact/groundmodel equivalence','Terrain query API equivalence']})
for p,r in m['files'].items():assert sha(root/r['relative_file'])==r['sha256']
base=load(r'D:\NotSoJapanToge_Geodata\p33\resources_landscape01\registry.json');registry=load(root/'registry.json')
for field,key in [('resources','canonical_id'),('sources','source_id')]:
 new={r[key]:r for r in registry[field]};assert all(new[r[key]]==r for r in base[field])
assert len(registry['resources'])-len(base['resources'])==4
assert not m['active_adoption_approved'] and not m['native_ready'] and not m['source_binaries_modified']
assert inputs=={p:sha(p) for p in inputs};assert before=={str(p):sha(p) for p in root.rglob('*') if p.is_file()}
result={'schema':'nsjt-p35-independent-planar-qa/1','geometry_verdict':'Passed within bounds-derived offline finite-plane scope','active_adoption':'Blocked pending approval and native behavior evidence','checks':checks,'input_pins_verified':len(inputs),'candidate_files_unchanged':len(before),'registry_prior_resources_unchanged':len(base['resources']),'native_run':False,'new_source_or_profile_changes':False,'limits':['Native getWorldBox establishes extent bounds, not the actual rendered or collision finite-domain footprint','Two open surface triangles are not proven native TerrainBlock collision behavior','Role audit findings do not authorize omission or substitution']}
(qa/'actual_artifact_review.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'geometry_verdict':result['geometry_verdict'],'pins':len(inputs),'candidate_files':len(before),'stages':checks}))
