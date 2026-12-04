"""Read-only independent material-overlay audit against accepted P2.2R bytes."""
import copy,json,zipfile
from pathlib import Path
from independent_helpers import digest
ROOT=Path(__file__).resolve().parents[2]
REFERENCE=ROOT/'build/p22r/release01'
CANDIDATE=ROOT/'build/p22s_binding/release01/diagnostic'
def tree(root):return {p.relative_to(root).as_posix():p.read_bytes() for p in (root/'levels').rglob('*') if p.is_file()}
def verify():
 meta=json.loads((REFERENCE/'manifest.json').read_text());a=tree(REFERENCE);b=tree(CANDIDATE);assert set(a)==set(b)
 allowed={'levels/japan_p22_canonical/info.json','levels/japan_p22_canonical/mainLevel.lua'};checks=[]
 for row in meta['derivative_materials']:
  path=row['output'];allowed.add(path);old=json.loads(a[path]);new=json.loads(b[path]);name=row['generated']['name'];assert set(old)==set(new)=={name}
  expected=copy.deepcopy(old);color=[1,0,0,1] if row['pilot']=='akina' else [0,0,1,1];expected[name]['Stages'][0]['baseColorFactor']=color;assert new==expected
  assert new[name]['name']==new[name]['mapTo']==name
  checks.append({'pilot':row['pilot'],'name':name,'mapTo':name,'field':'Stages/0/baseColorFactor','value':color,'all_other_fields_identical':True})
 changed={p for p in a if a[p]!=b[p]};assert changed==allowed
 for name,data in b.items():
  if name.endswith('/items.level.json'):
   for line in data.splitlines():
    obj=json.loads(line);assert 'instanceColor' not in obj and 'skin' not in obj
  if name.endswith(('.dae','.dds')):assert data==a[name]
 assert (REFERENCE/'registry.json').read_bytes()==(CANDIDATE/'registry.json').read_bytes()
 control=meta['source_control'];assert a[control['output']]==b[control['output']];assert a[control['material_output']]==b[control['material_output']]
 lua=b['levels/japan_p22_canonical/mainLevel.lua'].decode()
 for forbidden in ('setField(',':setPosition(',':setRotation(',':setSkin(','o.instanceColor=','setMaterialFocus'):assert forbidden not in lua,forbidden
 assert 'm:getField("baseColorFactor",layer)' in lua
 assert 'P22S_VIEW' in lua and 'P22S_BINDING_CONSUMER' in lua and 'P22S_BINDING_DEFINITION' in lua
 with zipfile.ZipFile(CANDIDATE/'japan_p22_canonical.zip') as z:assert {n:z.read(n) for n in z.namelist()}==b
 result={'status':'Verified static only; effective rendering Unknown','package_sha256':digest((CANDIDATE/'japan_p22_canonical.zip').read_bytes()),'changed_files':sorted(changed),'material_only_overrides':checks,'protected_DAE_DDS_scene_bytes_unchanged':True,'source_control_mesh_and_material_unchanged':True,'production_registry_unchanged':True,'no_instance_tint_or_skin_assignment':True,'no_material_editor_or_render_mutation_in_instrumentation':True,'material_factor_actual_native_query_planned':True}
 for variant in ('diagnostic','reference_observed'):
  root=ROOT/'build/p22s_binding'/('release01' if variant=='diagnostic' else 'release02')/variant;other=ROOT/'build/p22s_binding'/('release02' if variant=='diagnostic' else 'release03')/variant
  if other.exists():
   t1={p.relative_to(root).as_posix():digest(p.read_bytes()) for p in root.rglob('*') if p.is_file()};t2={p.relative_to(other).as_posix():digest(p.read_bytes()) for p in other.rglob('*') if p.is_file()};assert t1==t2
   result[variant+'_all_files_repeat_identical']=len(t1)
  if variant=='reference_observed':
   assert json.loads((root/'manifest.json').read_text())['variant']=='reference_observed'
   obs=tree(root);assert {p for p in a if a[p]!=obs[p]}=={'levels/japan_p22_canonical/info.json','levels/japan_p22_canonical/mainLevel.lua'};assert set(a)==set(obs)
   result['observation_only_reference_materials_scene_DAE_DDS_unchanged']=True
 return result
if __name__=='__main__':
 result=verify();Path(__file__).with_name('diagnostic_verification.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
