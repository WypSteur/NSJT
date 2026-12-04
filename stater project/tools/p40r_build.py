"""Compose successor landscape metadata over the immutable functional world.

Old generated foundation is explicitly superseded; source scene rows/physical
deck are never removed. Full standalone packaging requires independent gates.
"""
from pathlib import Path
import argparse,copy,json,zipfile
import numpy as np
import shapely
from shapely.geometry import shape
import xml.etree.ElementTree as ET
from p40_context import BASE,BASE_SHA,DATA,load,sha,save,lines
from p40_build import Compiler,PREFIX,uid,ndjson,generated_binding,texture_dependency
from p30_backend import json_bytes,NS

OLD_FOUNDATION='/'+PREFIX+'art/canonical/generated_rural_landscape/f5102c91cb921c36c77e908e80d1d2e737a8df7dfc433303d7a1269de308ab27.dae'

def verified_files(directory,manifest):
    receipt={}
    directory=Path(directory).resolve()
    for member,pin in manifest['files'].items():
        path=(directory/member).resolve()
        if not path.is_relative_to(directory):raise ValueError('Upstream member escapes artifact directory')
        expected=pin['sha256']if isinstance(pin,dict)else pin
        if not path.is_file()or sha(path)!=expected:raise ValueError('Upstream payload changed: '+member)
        receipt[str(path)]=expected
    return receipt

def build(output,terrain,environment,road=DATA/'p40/road_visual01'):
    output=Path(output);terrain=Path(terrain);environment=Path(environment);road=Path(road)
    if output.exists():raise ValueError('Fresh successor overlay directory required')
    if sha(BASE)!=BASE_SHA:raise ValueError('Frozen world changed')
    comp=Compiler();tm=load(terrain/'manifest.json');em=load(environment/'manifest.json');rm=load(road/'manifest.json')
    consumed=verified_files(environment,em)|verified_files(road,rm)
    for p in [terrain/'manifest.json',terrain/'regional_geometry.npz',environment/'manifest.json',road/'manifest.json',road/'scene_patch.json',Path(__file__),Path(__file__).with_name('p40_build.py'),Path(__file__).with_name('p30_backend.py'),Path(__file__).with_name('p22_registry.py')]:consumed[str(p)]=sha(p)
    geom=np.load(terrain/'regional_geometry.npz');v,t,codes=geom['vertices'],geom['triangles'],geom['landuse']
    grass='/'+PREFIX+'art/canonical/texture/ff680d48554ae0b98a51291a2051358bcf5c316f23dc7ecbf147d60415338c1c.color.png'
    mats={}
    for kind,color in [('grass',[.8,.9,.7,1]),('forest',[.57,.68,.48,1]),('field_green',[.72,.83,.48,1]),('field_dry',[.87,.75,.48,1])]:
        mats[kind]=comp.material('p40r/terrain/'+kind,{'class':'Material','version':1.5,'groundType':'DIRT','Stages':[{'baseColorMap':grass,'baseColorFactor':color,'roughnessFactor':.95,'metallicFactor':0}]})
    parcels=load(environment/'agricultural_parcels.geojson');assignment=np.full(len(t),-1,int);polygons=[shape(f['geometry'])for f in parcels['features']]
    if polygons:
        pairs=shapely.STRtree(polygons).query(shapely.points(v[t,:2].mean(1)),predicate='intersects')
        if pairs.size:
            order=np.lexsort((pairs[1],pairs[0]));q,p=pairs[:,order];_,first=np.unique(q,return_index=True);assignment[q[first]]=p[first]
    for chunk in tm['chunks']:
        first,last=chunk['triangle_range']
        if first==last:continue
        faces=t[first:last];kind=np.asarray(np.where(codes[faces[:,0]]==500,'forest','grass'),dtype=object);a=assignment[first:last]
        kind[a>=0]=np.where(a[a>=0]%2==0,'field_green','field_dry')
        for label in sorted(set(kind)):comp.triangles('p40r/'+chunk['id']+'_'+label,v,faces[kind==label],mats[label],chunk['collisionType'],'P40RTerrain')
    comp.files[PREFIX+'art/generated/p40r/agricultural_parcels.geojson']=json_bytes(parcels)
    comp.files[PREFIX+'art/generated/p40r/land_use_zones.geojson']=(environment/'land_use_zones.geojson').read_bytes()
    roadmats={}
    for member in rm['files']:
        if member.endswith('.materials.json'):
            for name,d in load(road/member).items():roadmats[name]=comp.material('road/'+name,d)
    for row in load(road/'scene_patch.json'):
        member=row['shapeName'].lstrip('/');raw=(road/member).read_bytes();root=ET.fromstring(raw);old=[e.get('name')for e in root.findall('{%s}library_materials/{%s}material'%(NS,NS))]
        if len(old)!=1:raise ValueError('Single generated road visual material expected')
        mat=roadmats[old[0]];comp.mesh('road_visual/'+row['name'],generated_binding(raw,{old[0]:mat['runtime_name']}),mat,row['position'],'None','P40RRoadVisuals')
    definitions={};aliasmap={}
    for old,d in load(environment/'generated_managedItemData.json').items():
        semantic=copy.deepcopy(d);semantic.pop('name',None);semantic.pop('internalName',None)
        r=comp.register('generated_forest_type',old,json_bytes(semantic),semantic,{'shape':texture_dependency(comp.registry,d['shapeFile'])},'.forest.json')
        name=r['runtime_name'];definition=dict(d,name=name,internalName=name)
        if 'persistentId'in definition:definition['persistentId']=uid(name)
        definitions[name]=definition;aliasmap[old]=name;comp.files[PREFIX+r['output_path']]=json_bytes(definition)
        rows=lines((environment/'forest'/(old+'.forest4.json')).read_bytes())
        for row in rows:
            if row['type']!=old:raise ValueError('Wrong generated Forest type')
            row['type']=name
        comp.files[PREFIX+'forest/'+name+'.forest4.json']=ndjson(rows)
    with zipfile.ZipFile(BASE)as z:
        manager=PREFIX+'art/forest/managedItemData.json';raw=z.read(manager);prior=json.loads(raw);end=raw.rfind(b'}')
        if set(prior)&set(definitions):raise ValueError('Generated Forest namespace collision')
        comp.files[manager]=raw[:end].rstrip()+b','+json_bytes(definitions).strip()[1:-1]+b'}'+raw[end+1:]
        removed=[]
        for member in z.namelist():
            if not member.endswith('/items.level.json'):continue
            old=lines(z.read(member));keep=[r for r in old if r.get('shapeName')!=OLD_FOUNDATION]
            if len(keep)!=len(old):
                removed.extend(r for r in old if r.get('shapeName')==OLD_FOUNDATION);comp.files[member]=ndjson(keep)
        if len(removed)!=1 or removed[0].get('collisionType')!='Visible Mesh Final':raise ValueError('Exact generated-only predecessor foundation not found once')
        groups=sorted(set(r['__parent']for r in comp.scenes));parent=PREFIX+'main/MissionGroup/items.level.json'
        inherited=lines(z.read(parent));existing={r.get('name')for n in z.namelist()if n.endswith('/items.level.json')for r in lines(z.read(n))}
        if existing&({r['name']for r in comp.scenes}|set(groups)):raise ValueError('New scene namespace collision')
        comp.files[parent]=z.read(parent)+ndjson({'class':'SimGroup','name':g,'persistentId':uid(g),'__parent':'MissionGroup'}for g in groups)
        for g in groups:comp.files[PREFIX+'main/MissionGroup/'+g+'/items.level.json']=ndjson(r for r in comp.scenes if r['__parent']==g)
    comp.registry.validate();registry=comp.registry.to_dict();before={r['canonical_id']:r for r in comp.initial['resources']};after={r['canonical_id']:r for r in registry['resources']}
    if any(after.get(k)!=r for k,r in before.items()):raise ValueError('Accepted canonical resource changed')
    output.mkdir(parents=True)
    for member,raw in comp.files.items():
        p=output/'overlay'/member;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
    save(output/'registry.json',registry);save(output/'scene_patch.json',comp.scenes);save(output/'resource_mapping.json',comp.mapping);save(output/'forest_alias_mapping.json',aliasmap)
    save(output/'foundation_disposition.json',{'schema':'nsjt-p40r-foundation-disposition/1','original_protected_instances_removed':0,'superseded_generated_instances':removed,'old_payload_retained_in_history_and_registry':True,'new_owner':'P40RTerrain','physical_road':'Inherited unchanged; no hidden support floor'})
    report={'schema':'nsjt-p40r-world-overlay/1','runtime_ready':False,'staging_authorized':False,'launch_authorized':False,'baseline_sha256':BASE_SHA,
      'inputs':{str(BASE):BASE_SHA,**consumed},
      'source_records':2448,'original_forest_placements':69337,'generated_forest_placements':em['generated_forest_count'],'original_forest_types':35,'generated_forest_types':len(definitions),
      'new_static_consumers':len(comp.scenes),'new_registry_resources':len(after)-len(before),'terrain_vertices_emitted':comp.extra_vertices,'terrain_triangles_emitted':comp.extra_triangles,'new_collision_triangles':comp.collision_triangles,
      'road_visual_vertices':rm['vertices'],'road_visual_triangles':rm['triangles'],'texture_payload_bytes_added':0,'files':{m:__import__('hashlib').sha256(raw).hexdigest()for m,raw in comp.files.items()},
      'superseded_generated_foundation_instances':len(removed),'complete_zip_created':False,'gate':'Independent reconstructed source-boundary, visibility, interpolation and scenery clearance required'}
    if any(sha(p)!=pin for p,pin in consumed.items()):raise ValueError('Upstream artifact changed during build; preserve partial output')
    save(output/'manifest.json',report);return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--terrain',type=Path,required=True);p.add_argument('--environment',type=Path,required=True);a=p.parse_args();r=build(a.output,a.terrain,a.environment);print(json.dumps({k:r[k]for k in ['new_static_consumers','generated_forest_placements','superseded_generated_foundation_instances']}))
