import json,zipfile,xml.etree.ElementTree as E,hashlib
from pathlib import Path
z=zipfile.ZipFile('D:/NotSoJapanToge_Geodata/p34/fixture02/nsjt_p34_terrain.zip');files={n:z.read(n) for n in z.namelist()};names=set(files);checks=[]
def strings(o):
 if isinstance(o,str):yield o
 elif isinstance(o,list):
  for v in o:yield from strings(v)
 elif isinstance(o,dict):
  for v in o.values():yield from strings(v)
def ck(label,value):assert value,label;checks.append(label)
def resolve(s):
 n=s.lstrip('/');return n if n in names else str(Path(n).with_suffix('.dds')).replace('\\','/')
materials={}
for n,b in files.items():
 if n.endswith('.json') and not n.endswith('items.level.json'):
  o=json.loads(b)
  if n.endswith('.materials.json'):
   for key,v in o.items():materials[key]=v
   for s in strings(o):
    if s.startswith('/levels/not_so_japan_toge/'):ck('Material texture resolves '+s,resolve(s) in names)
ns={'c':'http://www.collada.org/2005/11/COLLADASchema'}
for n,b in files.items():
 if not n.endswith('.dae'):continue
 root=E.fromstring(b);ids={x.attrib['id']:x for x in root.iter() if 'id' in x.attrib}
 ck('DAE unique ids '+n,len(ids)==sum('id' in x.attrib for x in root.iter()))
 for x in root.iter():
  for k,v in x.attrib.items():
   if k in ['url','source','target'] and v.startswith('#'):ck('DAE internal ref '+n+v,v[1:] in ids)
 for instance in root.findall('.//c:instance_material',ns):
  actual=ids[instance.attrib['target'][1:]];key=actual.attrib['name'];ck('Actual DAE material name/mapTo closure '+key,key in materials and materials[key]['mapTo']==key)
 for x in root.findall('.//c:triangles',ns):ck('DAE triangle binding '+x.attrib['material'],x.attrib['material'] in {i.attrib['symbol'] for i in root.findall('.//c:instance_material',ns)})
Path('reports/p34_qa01/dependency_checks.local.json').write_text(json.dumps({'checks_passed':len(checks),'checks':checks,'status':'Verified by independent static checks'},indent=2)+'\n');print(len(checks),'dependency checks Passed')
