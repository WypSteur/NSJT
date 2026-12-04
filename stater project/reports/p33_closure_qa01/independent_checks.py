"""Independent bounded P3.3 terrain canonical-layer closure QA (2026-11-25)."""
from pathlib import Path
import argparse, hashlib, json, sys, tempfile
import xml.etree.ElementTree as ET
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
REPORT = Path(__file__).resolve().parent
BASE = Path(r'D:\NotSoJapanToge_Geodata\p33\resources01')
LAYER = Path(r'D:\NotSoJapanToge_Geodata\p33\resources_landscape01')
LAND = Path(r'D:\NotSoJapanToge_Geodata\p33\landscape03')
NS = {'c':'http://www.collada.org/2005/11/COLLADASchema'}
def read(p): return json.loads(p.read_text(encoding='utf-8'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def tree_hash(p): return {x.relative_to(p).as_posix():sha(x) for x in sorted(p.rglob('*')) if x.is_file()}
def records(p):
    rows=read(p)['resources']; d={r['canonical_id']:r for r in rows}; assert len(d)==len(rows); return d

def inspect():
    m=read(LAYER/'manifest.json'); old=records(BASE/'registry.json'); new=records(LAYER/'registry.json')
    assert all(new[k]==v for k,v in old.items())
    added=set(new)-set(old); assert added=={m['material_id'],m['mesh_id']}
    mat=new[m['material_id']]; mesh=new[m['mesh_id']]
    assert mesh['dependencies']=={'surface_material':m['material_id']}
    matpath=LAYER/'levels/not_so_japan_toge'/mat['output_path']
    definition=read(matpath)
    assert set(definition)=={mat['runtime_name']}
    definition=definition[mat['runtime_name']]
    assert definition['class']=='Material' and definition['mapTo']==definition['name']==mat['runtime_name']
    assert definition['groundType']=='DIRT'
    meshpath=LAYER/'levels/not_so_japan_toge'/mesh['output_path']
    generated=ET.parse(meshpath); original=ET.parse(LAND/'terrain_PROVISIONAL.dae')
    floats=[e.text for e in generated.findall('.//c:float_array',NS)]
    indices=[e.text for e in generated.findall('.//c:triangles/c:p',NS)]
    assert floats==[e.text for e in original.findall('.//c:float_array',NS)]
    assert indices==[e.text for e in original.findall('.//c:triangles/c:p',NS)]
    elements=list(generated.iter()); ids=[e.attrib['id'] for e in elements if 'id' in e.attrib]
    assert len(ids)==len(set(ids)); refs=[]
    for e in elements:
        for attr in ('source','url','target'):
            ref=e.attrib.get(attr,'')
            if ref.startswith('#'): refs.append(ref[1:]); assert ref[1:] in ids
    materials={e.attrib['id']:e.attrib['name'] for e in generated.findall('.//c:library_materials/c:material',NS)}
    bindings=generated.findall('.//c:instance_material',NS)
    assert [materials[b.attrib['target'][1:]] for b in bindings]==[mat['runtime_name']]
    assert {e.attrib['material'] for e in generated.findall('.//c:triangles',NS)}=={e.attrib['symbol'] for e in bindings}
    origin=read(LAND/'asset_origin.json')['origin_world_m']; scene=read(LAYER/'scene_patch.json')
    assert scene['class']=='TSStatic' and scene['shapeName']=='/levels/not_so_japan_toge/'+mesh['output_path']
    assert scene['position']==origin and scene['scale']==[1,1,1]
    assert scene['collisionType']=='Visible Mesh Final' and scene['isRenderEnabled'] is True
    with np.load(LAND/'terrain_geometry.npz') as d:
        vertices=d['vertices']; triangles=d['triangles']
    assert len(floats)==3 and len(indices)==1
    v=np.fromstring(floats[0],sep=' ').reshape(-1,3)
    triangle_node=generated.find('.//c:triangles',NS)
    offsets={e.attrib['semantic']:int(e.attrib['offset']) for e in triangle_node.findall('c:input',NS)}
    all_indices=np.fromstring(indices[0],sep=' ',dtype=np.int64).reshape(-1,3,max(offsets.values())+1)
    t=all_indices[:,:,offsets['VERTEX']]
    assert np.all(all_indices[:,:,offsets['NORMAL']]>=0) and np.max(all_indices[:,:,offsets['NORMAL']])<len(np.fromstring(floats[1],sep=' '))//3
    assert np.all(all_indices[:,:,offsets['TEXCOORD']]>=0) and np.max(all_indices[:,:,offsets['TEXCOORD']])<len(np.fromstring(floats[2],sep=' '))//2
    assert np.array_equal(v,vertices-np.asarray(origin)) and np.array_equal(t,triangles)
    assert all(sha(LAYER/p)==h for p,h in m['files'].items())
    assert all(sha(Path(p))==h for p,h in m['inputs'].items())
    assert not m['runtime_ready'] and m['copied_base_assets']==0 and m['new_resources']==2
    files=tree_hash(LAYER)
    assert len(files)==5
    base_files=set(tree_hash(BASE))
    assert not any((LAYER/f).exists() for f in base_files if f.startswith('levels/'))
    result={'date':'2026-11-25','scope':'Independent offline canonical terrain layer; native Unknown',
        'old_registry_entries':len(old),'old_entries_exact':True,'appended_resource_count':len(added),
        'only_expected_two_resources_appended':True,'numeric_array_text_exact_landscape03':True,
        'triangle_index_text_exact_landscape03':True,'actual_npz_numeric_and_indices_exact':True,
        'vertices':len(vertices),'triangles':len(triangles),'unique_XML_ids':len(ids),
        'resolved_internal_XML_references':len(refs),'material_mapTo_and_DAE_binding_closed':True,
        'groundType':'DIRT','scene_shape_and_origin_exact':True,'declared_input_and_payload_hashes_match':True,
        'base_assets_copied':False,'runtime_ready':False,'native_binding_and_contact':'Unknown',
        'layer_file_hashes':files,'base_file_hashes':tree_hash(BASE),'landscape_file_hashes':tree_hash(LAND)}
    (REPORT/'artifact_checks.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    return result

def repeat():
    sys.path.insert(0,str(ROOT/'tools'))
    import p33_resources
    before={str(p):tree_hash(p) for p in (BASE,LAYER,LAND)}
    parent=Path(tempfile.mkdtemp(prefix='p33_closure_qa_',dir=r'D:\NotSoJapanToge_Geodata\p33'))
    output=parent/'resources_landscape_repeat'
    p33_resources.build_landscape(LAND,BASE,output)
    actual=tree_hash(output); original=tree_hash(LAYER)
    assert set(actual)==set(original)
    differences={p:{'original':original[p],'repeat':actual[p]} for p in actual if actual[p]!=original[p]}
    payloads=set(read(LAYER/'manifest.json')['files'])|{'registry.json','scene_patch.json'}
    assert not (set(differences)&payloads)
    for p,hashes in before.items(): assert tree_hash(Path(p))==hashes
    result={'date':'2026-11-25','temporary_repeat_directory':str(output),'generator_sha256':sha(ROOT/'tools/p33_resources.py'),
        'repeat_files':len(actual),'payload_registry_scene_byte_identical':True,'all_five_files_byte_identical':not differences,
        'differences':differences,'protected_input_and_layer_trees_unchanged':True,'no_base_assets_copied':True,
        'original_manifest':read(LAYER/'manifest.json'),'repeat_manifest':read(output/'manifest.json'),
        'repeat_file_hashes':actual,'native':'Unknown'}
    (REPORT/'repeat.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--repeat',action='store_true'); a=p.parse_args()
    r=repeat() if a.repeat else inspect()
    print(json.dumps({k:v for k,v in r.items() if not isinstance(v,dict)},indent=2))
