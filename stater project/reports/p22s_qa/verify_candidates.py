"""Read-only independent source-to-generated candidate verification."""
import copy,json,sys,zipfile,hashlib
from pathlib import Path
from independent_helpers import check_dae,digest
ROOT=Path(__file__).resolve().parents[2]
BASELINE=ROOT/'build/p22r/release01'
ACCEPTED=ROOT/'build/p21/release03/pair/manifest.json'
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def roads(build):
    summaries={}
    for variant in ('control','pair'):
        root=build/variant;meta=load(root/'manifest.json')
        files={p.relative_to(root).as_posix():p.read_bytes() for p in (root/'levels').rglob('*') if p.is_file()}
        package=root/'japan_p23_roads.zip'
        with zipfile.ZipFile(package) as z:
            assert len(z.namelist())==len(set(n.casefold() for n in z.namelist()))
            assert {n:z.read(n) for n in z.namelist()}==files
        for n,b in files.items():
            assert n.startswith('levels/japan_p23_roads/') and '..' not in n.split('/')
            if not n.endswith('.dds'):assert '/levels/gameproject_' not in b.decode(errors='ignore').lower()
        baseline=load(BASELINE/'registry.json');registry=load(root/'registry.json')
        for section,identity,mutable in [('resources','canonical_id',{'source_aliases'}),('sources','source_id',{'decision'})]:
            new={r[identity]:r for r in registry[section]}
            for old in baseline[section]:
                value=new[old[identity]]
                assert {k:v for k,v in old.items() if k not in mutable}=={k:v for k,v in value.items() if k not in mutable}
                if 'source_aliases' in mutable:assert set(old['source_aliases'])<=set(value['source_aliases'])
        mesh_results=[]
        for row in meta['meshes']:
            with zipfile.ZipFile(row['source_archive']) as z:source=z.read(row['source_member'])
            assert digest(Path(row['source_archive']).read_bytes())==row['source_archive_sha256']
            mesh_results.append({'pilot':row['pilot'],'role':row['role'],**check_dae(source,files[row['output']],row['slot_map'])})
        texture_count=0
        for row in meta['textures']:
            mesh=next(m for m in meta['meshes'] if m['pilot']==row['pilot'] and m['role']==row['role'])
            with zipfile.ZipFile(mesh['source_archive']) as z:original=z.read(row['source']['member'])
            assert original==files[row['output']];texture_count+=1
        definitions={}
        for name,data in files.items():
            if name.endswith('.materials.json'):
                for key,value in json.loads(data).items():
                    assert key not in definitions and value['name']==key==value['mapTo'];definitions[key]=value
        material_results=[]
        for row in meta['materials']:
            mesh=next(m for m in meta['meshes'] if m['pilot']==row['pilot'] and m['role']==row['role'])
            with zipfile.ZipFile(mesh['source_archive']) as z:source=json.loads(z.read(row['source_origin']['member']))[row['source_name']]
            assert source==row['source'];expected=copy.deepcopy(source)
            generated=definitions[row['generated']['name']]
            expected['name']=expected['mapTo']=generated['name']
            for texture in meta['textures']:
                s=texture['source']
                if texture['pilot']==row['pilot'] and texture['role']==row['role'] and s['material']==row['source_name']:
                    assert expected['Stages'][s['layer']][s['field']]==s['reference']
                    expected['Stages'][s['layer']][s['field']]=texture['logical_reference']
                    assert files[texture['output']][:4]==b'DDS '
            assert expected==generated
            material_results.append({'pilot':row['pilot'],'source_name':row['source_name'],'canonical_name':generated['name'],'groundType':source.get('groundType','OMITTED'),'all_other_properties_retained':True})
        objects=[json.loads(line) for n,b in files.items() if n.endswith('/items.level.json') for line in b.splitlines() if line]
        assert len(objects)==len({o['name'] for o in objects})==len({o['persistentId'] for o in objects})
        assert {o['class'] for o in objects}<={'SimGroup','LevelInfo','ScatterSky','TSStatic','SpawnSphere'}
        assert all(o.get('__parent',o['name']) in {r['name'] for r in objects} for o in objects)
        statics=[o for o in objects if o['class']=='TSStatic'];assert len(statics)==len(meta['meshes'])
        accepted={(r['pilot'],r['role']):r for r in load(ACCEPTED)['dependencies']}
        for row in meta['instances']:
            obj=next(o for o in statics if o['name']==row['generated']['name']);before=row['source'];old=accepted[(row['pilot'],row['role'])]
            assert before==old['source_scene'];assert row['placement']['translation_m']==old['placement']['translation_m']
            preserve={k:v for k,v in before.items() if not k.startswith('_') and k not in ('name','persistentId','__parent','position','shapeName')}
            assert preserve=={k:v for k,v in obj.items() if k not in ('name','persistentId','__parent','position','shapeName')}
            assert obj['position']==old['placement']['translation_m'] and obj.get('scale',[1,1,1])==[1,1,1]
            assert obj['isRenderEnabled'] is False
            assert obj['collisionType']==('None' if row['pilot']=='akina' and row['role']=='markings' else 'Visible Mesh Final')
            assert obj['shapeName'].lstrip('/') in files
        assert meta['source_zip_runtime_dependencies']==[] and meta['terrain_or_floor'] is False
        summaries[variant]={'package_sha256':digest(package.read_bytes()),'files':len(files),'mesh_checks':mesh_results,'material_checks':material_results,'unchanged_DDS_occurrences':texture_count,'unique_DDS_payloads':len({r['output'] for r in meta['textures']}),'scene_objects':len(objects),'road_TSStatics':len(statics),'no_support_floor_or_terrain':True,'original_runtime_zip_dependency':False,'accepted_P21_positions_and_flags_equal':True,'canonical_registry_identity_preserved':True,'runtime_collision_and_bindings':'Unknown'}
    assert (build/'control/registry.json').read_bytes()==(build/'pair/registry.json').read_bytes()
    return summaries
if __name__=='__main__':
    build=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'build/p23_roads/release01'
    result=roads(build)
    out=Path(__file__).parent/(build.name+'_roads_verification.json');out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({v:{k:d[k] for k in ('package_sha256','files','unchanged_DDS_occurrences','unique_DDS_payloads','scene_objects','road_TSStatics')} for v,d in result.items()},indent=2))
