"""Canonical generated landscape overlay; original payloads stay immutable.

Overlay preparation does not imply a passed source-clearance/native gate.
An integrated ZIP requires a separately hash-bound independent static review.
"""
from pathlib import Path
import argparse,copy,hashlib,io,json,uuid,zipfile
import xml.etree.ElementTree as ET
from xml.parsers import expat
import numpy as np
import shapely
from shapely.geometry import shape
from p40_context import ROOT,DATA,BASE,BASE_SHA,CANDIDATE,LANDSCAPE,load,sha,save,lines
from p22_registry import CanonicalRegistry,fingerprint,material_semantics
from p24_dae import _start_tag_spans
from p30_backend import dae_mesh,json_bytes,NS
from p40_road_visual import textured_dae
from p35i_build import write_zip

PREFIX='levels/not_so_japan_toge/'
DEFAULT={'schema':'nsjt-p40-build-config/1','seed':4001,
    'terrain':'D:/NotSoJapanToge_Geodata/p40/terrain02',
    'environment':'D:/NotSoJapanToge_Geodata/p40/environment02',
    'road_visual':'D:/NotSoJapanToge_Geodata/p40/road_visual01',
    'foundation_visual_offset_m':.004,'parcel_visual_offset_m':.015,
    'native_status':'Unknown; no staging/launch authorized'}

def digest(b):return hashlib.sha256(b).hexdigest()
def uid(s):return str(uuid.uuid5(uuid.NAMESPACE_URL,'nsjt/p40/'+s))

def ndjson(rows):
    """Native scene/forest records require one complete JSON object per line."""
    return b''.join(json.dumps(r,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')+b'\n' for r in rows)

def terrain_dae(world_vertices,triangles,material,label,*,origin=None):
    """Legacy replay uses its mean; V2 supplies one pre-partition chunk frame."""
    v=np.asarray(world_vertices,float);origin=v.mean(0) if origin is None else np.asarray(origin,float)
    if origin.shape!=(3,)or not np.isfinite(origin).all():raise ValueError('Finite explicit 3D mesh origin required')
    return textured_dae(v-origin,triangles,v[:,:2]/8.,material,label),origin

def generated_binding(raw,mapping):
    """Parser-located identity spans for project-authored meshes ONLY.

    Preserves all numeric arrays, topology, UVs, transforms and namespace bytes.
    It is not a replacement for the accepted third-party COLLADA converter.
    """
    root=ET.fromstring(raw);old=root.findall('{%s}library_materials/{%s}material'%(NS,NS))
    if {m.get('name') for m in old}!=set(mapping):raise ValueError('Complete generated material mapping required')
    replacements={}
    for a,b in mapping.items():
        for source,target in ((a,b),(a+'-material',b+'-material'),(a+'-effect',b+'-effect')):
            replacements[source]=target;replacements['#'+source]='#'+target
    allowed={('effect','id'),('material','id'),('material','name'),('instance_effect','url'),
             ('triangles','material'),('instance_material','symbol'),('instance_material','target')}
    parser=expat.ParserCreate(namespace_separator='|');edits=[];counts={k:0 for k in mapping}
    def start(tag,attrs):
        local=tag.rsplit('|',1)[-1];_,spans=_start_tag_spans(raw,parser.CurrentByteIndex)
        for key,value in attrs.items():
            if value not in replacements:continue
            if (local,key) not in allowed:raise ValueError('Unexpected generated identity consumer')
            a,b,_=spans[key]
            if raw[a:b].decode()!=value:raise ValueError('Ambiguous lexical generated identity')
            edits.append((a,b,replacements[value].encode()))
            for name in mapping:
                if value in (name,name+'-material',name+'-effect','#'+name+'-material','#'+name+'-effect'):counts[name]+=1
    parser.StartElementHandler=start
    parser.StartDoctypeDeclHandler=lambda *a:(_ for _ in ()).throw(ValueError('DTD unsupported'))
    parser.Parse(raw,True)
    if any(v!=7 for v in counts.values()):raise ValueError('Seven unique generated binding spans required')
    result=raw
    for a,b,v in sorted(edits,reverse=True):result=result[:a]+v+result[b:]
    after=ET.fromstring(result)
    for tag in ('float_array','p','matrix','translate','rotate','scale'):
        if [e.text for e in root.iter('{'+NS+'}'+tag)]!=[e.text for e in after.iter('{'+NS+'}'+tag)]:raise ValueError('Protected generated numeric text changed')
    return result

def texture_dependency(registry,path):
    p=path.lstrip('/').removeprefix(PREFIX)
    options={p,p.replace('.png','.dds')}
    matches=[r for r in registry.resources.values() if r['output_path'] in options]
    if len(matches)!=1:raise ValueError('Canonical texture reference ambiguous/unresolved: '+path)
    return matches[0]['canonical_id']

class Compiler:
    def __init__(self):
        self.registry=CanonicalRegistry.load(BASE.parent/'registry.json');self.initial=copy.deepcopy(self.registry.to_dict())
        self.files={};self.scenes=[];self.mapping=[];self.extra_vertices=0;self.extra_triangles=0;self.collision_triangles=0
    def register(self,kind,label,raw,semantics,deps=None,extension=''):
        return self.registry.register(resource_type=kind,archive_sha256=fingerprint({'generator':'nsjt-p40/1','label':label}),
            virtual_path='generated/p40/'+label,content_sha256=digest(raw),semantics=semantics,dependencies=deps or {},
            extension=extension,provenance={'origin':'Project-authored generated landscape or identity-only derivative of generated resource','rights':'Referenced original content remains private/unknown; no redistribution approval'})
    def material(self,label,definition):
        d=copy.deepcopy(definition)
        for k in ('name','mapTo','persistentId'):d.pop(k,None)
        deps={}
        for i,stage in enumerate(d.get('Stages',[])):
            for key,value in stage.items():
                if key.endswith('Map') and isinstance(value,str) and value.startswith('/levels/'):
                    deps[f'stage{i}/{key}']=texture_dependency(self.registry,value)
        r=self.register('material',label,json_bytes(d),material_semantics(d),deps,'.materials.json')
        name=r['runtime_name'];d.update(name=name,mapTo=name,persistentId=uid(r['canonical_id']))
        self.files[PREFIX+r['output_path']]=json_bytes({name:d});self.mapping.append({'role':label,'canonical_id':r['canonical_id'],'runtime_name':name})
        return r
    def mesh(self,label,raw,material,position,collision,parent):
        r=self.register('generated_landscape_mesh',label,raw,{'role':label,'position':position,'collisionType':collision},
            {'surface_material':material['canonical_id']},'.dae')
        member=PREFIX+r['output_path'];self.files[member]=raw
        name='p40_'+r['canonical_id'];self.scenes.append({'class':'TSStatic','name':name,'persistentId':uid(name),
            '__parent':parent,'position':position,'scale':[1,1,1],'shapeName':'/'+member,
            'isRenderEnabled':True,'collisionType':collision,'decalType':'None'})
        self.mapping.append({'role':label,'canonical_id':r['canonical_id'],'member':member,'scene':name})
        return r
    def triangles(self,label,v,t,material,collision='None',parent='P40Terrain',*,export_context=None,chunk_id=None):
        v=np.asarray(v);t=np.asarray(t);used,inv=np.unique(t,return_inverse=True)
        if export_context is None:
            if chunk_id is not None:raise ValueError('A V2 chunk requires its shared export contract')
            raw,origin=terrain_dae(v[used],inv.reshape(-1,3),material['runtime_name'],label)
        else:
            if not np.array_equal(v,export_context.v):raise ValueError('Compiler vertices differ from V2 contract')
            raw,origin=export_context.partition(label,t,material['runtime_name'],collision,chunk_id)
        self.extra_vertices+=len(used);self.extra_triangles+=len(t)
        if collision!='None':self.collision_triangles+=len(t)
        return self.mesh(label,raw,material,origin.tolist(),collision,parent)

def prepare(output,config=None):
    output=Path(output);cfg=dict(DEFAULT,**(config or {}))
    if output.exists():raise ValueError('Fresh overlay required')
    if sha(BASE)!=BASE_SHA:raise ValueError('Frozen baseline changed')
    terrain=Path(cfg['terrain']);environment=Path(cfg['environment']);road=Path(cfg['road_visual'])
    tm=load(terrain/'manifest.json');em=load(environment/'manifest.json');rm=load(road/'manifest.json')
    comp=Compiler();new_forest={};definitions={};forest_mappings={}
    with zipfile.ZipFile(BASE)as z:
        # Independent generated terrain definitions reuse cooked canonical payloads.
        grass='/'+PREFIX+'art/canonical/texture/ff680d48554ae0b98a51291a2051358bcf5c316f23dc7ecbf147d60415338c1c.color.png'
        rock='/'+PREFIX+'art/canonical/texture/e6053ac8be1a0aed9db3d009907d4166bafbf211d7ca8972c189919c2b76f003.color.png'
        mats={}
        for label,color in [('grass',[.8,.9,.7,1]),('forest',[.57,.68,.48,1]),('soil',[.62,.55,.38,1]),('field_green',[.72,.83,.48,1]),('field_dry',[.87,.75,.48,1])]:
            mats[label]=comp.material('terrain/'+label,{'class':'Material','version':1.5,'groundType':'DIRT',
                'Stages':[{'baseColorMap':rock if label=='soil' else grass,'baseColorFactor':color,'roughnessFactor':.95,'metallicFactor':0}]})
        a=np.load(terrain/'regional_geometry.npz');v,t,codes=a['vertices'],a['triangles'],a['landuse']
        parcels=load(environment/'agricultural_parcels.geojson')
        parcel_geoms=[shape(f['geometry'])for f in parcels['features']]
        parcel_assignment=np.full(len(t),-1,dtype=int)
        if parcel_geoms:
            pairs=shapely.STRtree(parcel_geoms).query(shapely.points(v[t,:2].mean(1)),predicate='intersects')
            if pairs.size:
                order=np.lexsort((pairs[1],pairs[0]));q,pairs_parcel=pairs[:,order]
                _,first=np.unique(q,return_index=True);parcel_assignment[q[first]]=pairs_parcel[first]
        for chunk in tm['chunks']:
            first,last=chunk['triangle_range'];faces=t[first:last];centroid_codes=codes[faces[:,0]]
            kinds=np.where(centroid_codes==500,'forest','grass')
            assignment=parcel_assignment[first:last]
            kinds=np.asarray(kinds,dtype=object)
            kinds[assignment>=0]=np.where(assignment[assignment>=0]%2==0,'field_green','field_dry')
            for kind in sorted(set(kinds)):
                comp.triangles(chunk['id']+'_'+kind,v,faces[kinds==kind],mats[kind],chunk['collisionType'])
        # New render-only visual finish over frozen side foundation, not a support floor.
        with np.load(LANDSCAPE/'terrain_geometry.npz')as d:
            fv=d['vertices'].copy();ft=d['triangles'];fv[:,2]+=cfg['foundation_visual_offset_m']
        for start in range(0,len(ft),5000):comp.triangles('foundation_visual_'+str(start),fv,ft[start:start+5000],mats['grass'],'None','P40RoadsideVisuals')
        # Centroid material approximation of procedural parcel boundaries: the
        # actual polygon remains distinct from the coarser rendered face mask.
        comp.files[PREFIX+'art/generated/p40/agricultural_parcels.geojson']=json_bytes(parcels)
        comp.files[PREFIX+'art/generated/p40/land_use_zones.geojson']=(environment/'land_use_zones.geojson').read_bytes()
        visual_mats={}
        for member in rm['files']:
            if member.endswith('.materials.json'):
                for name,d in load(road/member).items():visual_mats[name]=comp.material('road/'+name,d)
        for row in load(road/'scene_patch.json'):
            member=row['shapeName'].lstrip('/');raw=(road/member).read_bytes();root=ET.fromstring(raw)
            old=[e.get('name')for e in root.findall('{%s}library_materials/{%s}material'%(NS,NS))]
            if len(old)!=1:raise ValueError('Single material road visual expected')
            m=visual_mats[old[0]];raw=generated_binding(raw,{old[0]:m['runtime_name']})
            comp.mesh('road_visual/'+row['name'],raw,m,row['position'],'None','P40RoadVisuals')
        generated_defs=load(environment/'generated_managedItemData.json')
        for old,d in generated_defs.items():
            deps={'shape':texture_dependency(comp.registry,d['shapeFile'])}
            semantic=copy.deepcopy(d);semantic.pop('name',None);semantic.pop('internalName',None)
            r=comp.register('generated_forest_type',old,json_bytes(semantic),semantic,deps,'.forest.json')
            name=r['runtime_name'];d=dict(d,name=name,internalName=name)
            if 'persistentId'in d:d['persistentId']=uid(name)
            definitions[name]=d;forest_mappings[old]=name
            comp.files[PREFIX+r['output_path']]=json_bytes(d)
            source=environment/'forest'/ (old+'.forest4.json')
            rows=lines(source.read_bytes())
            for row in rows:
                if row['type']!=old:raise ValueError('Generated forest filename/type mismatch')
                row['type']=name
            new_forest[PREFIX+'forest/'+name+'.forest4.json']=ndjson(rows)
        comp.files.update(new_forest)
        manager=PREFIX+'art/forest/managedItemData.json';old=z.read(manager);original_defs=json.loads(old)
        if len(original_defs)!=35 or set(original_defs)&set(definitions):raise ValueError('Original Forest type namespace changed')
        # Keep every original serialized field span; append independent members.
        end=old.rfind(b'}');extra=json_bytes(definitions).strip()[1:-1]
        comp.files[manager]=old[:end].rstrip()+b','+extra+b'}'+old[end+1:]
        combined=json.loads(comp.files[manager])
        if any(combined[k]!=v for k,v in original_defs.items()):raise ValueError('Original Forest definition altered')
        group_names=sorted({r['__parent']for r in comp.scenes})
        existing_scene=[r for n in z.namelist()if n.endswith('/items.level.json')for r in lines(z.read(n))]
        if {r['name']for r in existing_scene}&({r['name']for r in comp.scenes}|set(group_names)):
            raise ValueError('Generated scene namespace collides with accepted world')
        groups=[{'class':'SimGroup','name':name,'__parent':'MissionGroup','persistentId':uid(name)}for name in group_names]
        member=PREFIX+'main/MissionGroup/items.level.json'
        comp.files[member]=z.read(member)+ndjson(groups)
        for name in group_names:
            member=PREFIX+'main/MissionGroup/'+name+'/items.level.json'
            comp.files[member]=ndjson(r for r in comp.scenes if r['__parent']==name)
    comp.registry.validate();after=comp.registry.to_dict()
    old_resources={r['canonical_id']:r for r in comp.initial['resources']};new_resources={r['canonical_id']:r for r in after['resources']}
    if any(new_resources[k]!=v for k,v in old_resources.items()):raise ValueError('Accepted registry changed')
    output.mkdir(parents=True)
    for member,b in comp.files.items():
        target=output/'overlay'/member;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(b)
    save(output/'scene_patch.json',comp.scenes);save(output/'registry.json',after);save(output/'resource_mapping.json',comp.mapping)
    save(output/'forest_alias_mapping.json',forest_mappings)
    save(output/'source_disposition_overlay.json',{'schema':'nsjt-p40-source-disposition-overlay/1',
        'accepted_ledger':str(BASE.parent/'source_disposition.json'),'accepted_ledger_sha256':sha(BASE.parent/'source_disposition.json'),
        'all_original_2448_records':'Retained without change in the immutable inherited world',
        'original_69337_forest_records':'Each original forest4 member inherited byte-for-byte',
        'original_1355_DAE':'Every accepted canonical payload inherited byte-for-byte',
        'manager_container':'Original35definitionvalues preserved; six additional independent aliases appended',
        'new_generated_records':len(comp.scenes)+len(group_names),'blocked':'Mandatory source-boundary continuity, scenery clearance and horizon gates remain open'})
    report={'schema':'nsjt-p40-canonical-landscape-overlay/1','runtime_ready':False,'runtime_staging_authorized':False,'game_launch_authorized':False,
        'baseline_sha256':BASE_SHA,'config':cfg,'source_resources_changed':False,'original_forest_count':69337,'original_forest_types':35,
        'generated_forest_count':em['generated_forest_count'],'generated_forest_types':len(definitions),'new_static_objects':len(comp.scenes),
        'new_resources':len(after['resources'])-len(comp.initial['resources']),'accepted_registry_entries_unchanged':True,
        'counted_terrain_foundation_vertices':comp.extra_vertices,'counted_terrain_foundation_triangles':comp.extra_triangles,
        'new_road_visual_vertices':rm['vertices']if 'vertices'in rm else None,'new_road_visual_triangles':rm.get('triangles'),
        'new_collision_triangles':comp.collision_triangles,'texture_payload_bytes_added':0,
        'parcel_rendering_status':'Generated parcel centroid-based triangle material approximation; exact polygon boundary refinement remains open',
        'inputs':{str(q):sha(q)for q in (BASE,terrain/'manifest.json',terrain/'regional_geometry.npz',environment/'manifest.json',road/'manifest.json')},
        'files':{m:digest(b)for m,b in comp.files.items()},'mandatory_remaining':['Independent serialized source/scenery/forest clearance','Boundary seam residuals','Coverage/horizon and interpolation error','Serialized package preservation and typed closure','New native method-specific observation contract']}
    save(output/'manifest.json',report);return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--config',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=prepare(a.output,load(a.config)if a.config else None);print(json.dumps({k:r[k]for k in ('new_static_objects','new_resources','generated_forest_count','runtime_ready')}))
