"""Independent actual-prototype preservation/closure QA, stdlib only.

Reads source ZIPs and generated ZIP directly. No importer/converter/registry
imports, no staging or launching. Writes only an ignored local QA JSON report.
"""
import argparse
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile

SHA=lambda b:hashlib.sha256(b).hexdigest()
Q='{http://www.collada.org/2005/11/COLLADASchema}'
SLOT='MI_Comn_car_A_00'
LEAF='sm_comn_carg_00_47539089_31c6f84c.dae'
ROOT=Path(__file__).resolve().parents[2]
PINS={
 'akina':('gameproject_akina_day_dry','77c4c49f70443f873c80d9c72af1a91ca44df4eca89817fd18d6e6d4d27d4b4e'),
 'akagi':('gameproject_akagi','8573b3f93ac05dd3aab333a59218518917544c6f3f0ec4fbcf1661bd207ff63f')}

def json_unique(data):
 def pairs(items):
  d={}
  for k,v in items:
   assert k not in d,('duplicate JSON key',k)
   d[k]=v
  return d
 return json.loads(data,object_pairs_hook=pairs)

def compare_xml(a,b,old,new,path='/COLLADA'):
 assert a.tag==b.tag and len(a)==len(b),('hierarchy',path)
 assert a.text==b.text and a.tail==b.tail,('protected text',path)
 assert set(a.attrib)==set(b.attrib),('attributes',path)
 tag=a.tag.rsplit('}',1)[-1]
 changes=0
 changes_allowed={
  ('material','name',old):new,
  ('material','id',old+'-material'):new+'-material',
  ('effect','id',old+'-effect'):new+'-effect',
  ('instance_effect','url','#'+old+'-effect'):'#'+new+'-effect',
  ('triangles','material',old+'-material'):new+'-material',
  ('instance_material','symbol',old+'-material'):new+'-material',
  ('instance_material','target','#'+old+'-material'):'#'+new+'-material'}
 for k,v in a.attrib.items():
  expected=changes_allowed.get((tag,k,v),v)
  assert b.attrib[k]==expected,('unauthorized attribute change',path,k,v,b.attrib[k])
  changes+=expected!=v
 for i,(x,y) in enumerate(zip(a,b)):
  changes+=compare_xml(x,y,old,new,path+'/'+x.tag.rsplit('}',1)[-1]+'['+str(i)+']')
 return changes

def verify(output,repeat=None):
 output=Path(output)
 raw=(output/'japan_p22_canonical.zip').read_bytes()
 with zipfile.ZipFile(output/'japan_p22_canonical.zip') as z:
  members=z.namelist()
  assert len(members)==len(set(members))==len({n.casefold() for n in members})
  assert all(n.startswith('levels/japan_p22_canonical/') and '..' not in n.split('/') and '\\' not in n for n in members)
  files={n:z.read(n) for n in members}
  assert all(z.getinfo(n).date_time==(2020,1,1,0,0,0) for n in members)
 tree={p.relative_to(output).as_posix():p.read_bytes() for p in (output/'levels').rglob('*') if p.is_file()}
 assert tree==files,'ZIP/tree mismatch'
 objects=[json_unique(line) for n,b in files.items() if n.endswith('items.level.json') for line in b.decode().splitlines() if line.strip()]
 assert len({o['name'] for o in objects})==len(objects)
 assert len({o['persistentId'] for o in objects})==len(objects)
 names={o['name']:o for o in objects}
 assert all(o.get('__parent') in names for o in objects if o.get('__parent'))
 props=[o for o in objects if o['class']=='TSStatic'];assert len(props)==4
 assert sum(o['class']=='GroundPlane' for o in objects)==1
 assert not any(o['class'] in ('TerrainBlock','Forest') for o in objects)
 mats={}
 for n,b in files.items():
  if n.endswith('.materials.json'):
   for key,m in json_unique(b).items():
    assert key==m['name']==m['mapTo'] and key not in mats
    mats[key]=(n,m)
 assert len(mats)==3 and len({m['mapTo'] for _,m in mats.values()})==3
 source_root=ROOT.parent/'Initial D The Arcade Map Ports'
 reports=[];dds_hashes={SHA(b):n for n,b in files.items() if n.endswith('.dds')}
 assert len(dds_hashes)==4,'Expected four unique packaged source texture payloads'
 for pilot,(stage,pin) in PINS.items():
  archive=source_root/(stage+'.zip');assert SHA(archive.read_bytes())==pin
  with zipfile.ZipFile(archive) as z:
   folded={n.casefold():n for n in z.namelist()}
   shape=next(n for n in z.namelist() if n.endswith('/'+LEAF))
   src_xml=ET.fromstring(z.read(shape))
   material_member='levels/'+stage+'/art/gameproject/unrealengine.materials.json'
   source_material=json_unique(z.read(material_member))[SLOT]
   matching=[]
   for n in z.namelist():
    if n.endswith('items.level.json'):
     matching.extend(json_unique(l) for l in z.read(n).decode('utf-8-sig').splitlines()
                     if l and json_unique(l).get('shapeName','').lstrip('/').casefold()==shape.casefold())
   assert len(matching)==1
   original_scene=matching[0]
   stage_props=[o for o in props if o['name'].startswith('nsjt_'+pilot+'_')];assert len(stage_props)==2
   material_names=set()
   for obj in stage_props:
    diagnostic=obj['name'].endswith('visibility_diagnostic')
    assert obj.get('skin','')==''
    for k,v in original_scene.items():
     if k.startswith('_') or k in ('name','persistentId','position','shapeName'):continue
     if k=='isRenderEnabled' and diagnostic:assert obj[k] is True
     else:assert obj.get(k)==v,(pilot,obj['name'],k)
    path=obj['shapeName'].lstrip('/');assert path in files
    gen_xml=ET.fromstring(files[path])
    materials=gen_xml.findall('.//'+Q+'material');assert len(materials)==1
    runtime_name=materials[0].get('name');assert runtime_name in mats and runtime_name!=SLOT
    assert compare_xml(src_xml,gen_xml,SLOT,runtime_name)==7
    ids={e.get('id'):e for e in gen_xml.iter() if e.get('id')}
    assert len(ids)==len([e for e in gen_xml.iter() if e.get('id')])
    for e in gen_xml.iter():
     for attr in ('url','source','target'):
      if attr in e.attrib:assert e.get(attr).startswith('#') and e.get(attr)[1:] in ids
    material_names.add(runtime_name)
   assert len(material_names)==1
   runtime_name=material_names.pop();matfile,generated_material=mats[runtime_name]
   restored=json.loads(json.dumps(generated_material))
   restored['name']=restored['mapTo']=SLOT
   edges=[]
   for layer,s in enumerate(source_material['Stages']):
    assert set(restored['Stages'][layer])==set(s)
    for field,ref in s.items():
     if not field.endswith('Map') or not ref:continue
     source_path=ref.lstrip('/').casefold()
     exact=folded.get(source_path)
     compiled=folded.get(source_path[:-4]+'.dds') if source_path.endswith('.png') else None
     source_member=exact or compiled;assert source_member
     target=generated_material['Stages'][layer][field].lstrip('/')
     if target.endswith('.png'):target=target[:-4]+'.dds'
     assert target in files
     assert z.read(source_member)==files[target],('texture payload changed',pilot,field)
     assert SHA(files[target]) in dds_hashes
     restored['Stages'][layer][field]=ref
     edges.append({'field':field,'source':source_member,'target':target,'sha256':SHA(files[target])})
   assert restored==source_material,'Material source fields changed beyond approved identities/typed references'
   assert ('opacityMap' in generated_material['Stages'][0])==(pilot=='akina')
   reports.append({'pilot':pilot,'archive_hash_verified':True,'source_shape':shape,
                   'material':runtime_name,'identity_changes_per_mesh':7,'textures':edges,
                   'all_other_XML_attributes_text_arrays_topology_transforms_LOD_and_bindings':'exactly preserved',
                   'source_equivalent_material_fields':'exact after reversing approved references'})
  assert SHA(archive.read_bytes())==pin
 assert reports[0]['material']!=reports[1]['material']
 for n,b in files.items():
  if not n.endswith(('.dds','.png')):
   text=b.decode().casefold();assert '/levels/gameproject_' not in text
   assert 'highlightmaterial' not in text and 'setmaterialfocus' not in text
 info=json_unique(files['levels/japan_p22_canonical/info.json'])
 assert info['defaultSpawnPointName'] in names
 assert all(s['objectname'] in names for s in info['spawnPoints'])
 repeat_hash=None
 if repeat:
  repeat_hash=SHA((Path(repeat)/'japan_p22_canonical.zip').read_bytes())
  assert repeat_hash==SHA(raw),'Repeated build package differs'
 report={'status':'Verified by independent static test only','runtime':'Unknown; no staging or launch',
         'build':str(output.resolve()),'package_sha256':SHA(raw),'repeat_package_sha256':repeat_hash,
         'runtime_files':len(files),'scene_objects':len(objects),'materials':len(mats),
         'meshes':len([n for n in files if n.endswith('.dae')]),'unique_source_DDS_payloads':len(dds_hashes),
         'source_texture_bytes':sum(len(z) for n,z in files.items() if n.endswith('.dds')),
         'source_stage_ZIP_runtime_dependencies':0,'source_preservation':reports,
         'base_game_scope':'Declared installed dependencies reviewed separately in basegame_closure.local.json; native registry/shader/default behavior Unknown'}
 (Path(__file__).parent/'prototype_review.local.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
 print(json.dumps(report,indent=2))
 return report

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('output');p.add_argument('--repeat');a=p.parse_args();verify(a.output,a.repeat)
