"""Canonical generated-road resource overlay; never a runnable world package."""
from pathlib import Path
import argparse,hashlib,json,uuid
import numpy as np
import xml.etree.ElementTree as ET
from p22_registry import CanonicalRegistry,fingerprint,material_semantics
from p30_backend import dae_mesh,json_bytes
from p33_pipeline import ROOT,load,sha


def build(directory,output):
    directory=Path(directory);output=Path(output)
    if output.exists():raise ValueError('Fresh overlay output required')
    registry_path=ROOT/'build/p31_lod_fix/release01/registry.json'
    registry=CanonicalRegistry.load(registry_path);before=registry.to_dict();old={x['canonical_id']:x for x in before['resources']}
    definition={'name':'NSJT_P33_RURAL_ASPHALT_V1','mapTo':'NSJT_P33_RURAL_ASPHALT_V1','class':'Material','version':1.5,
                'groundType':'ASPHALT_OLD','Stages':[{'baseColorFactor':[.18,.18,.18,1],'roughnessFactor':.95,'metallicFactor':0}]}
    source=fingerprint({'generator':'nsjt-p33-generated-material/1','definition':definition})
    mat=registry.register(resource_type='material',archive_sha256=source,
        virtual_path='generated/p33/asphalt.material.json',content_sha256=fingerprint(definition),
        semantics=material_semantics(definition),original_name=definition['name'],extension='.materials.json',
        provenance={'origin':'Project-authored engineering asphalt; no source texture payloads',
                    'physical_status':'Declared groundType; actual native wheel selection Unknown'})
    definition['name']=definition['mapTo']=mat['runtime_name']
    definition['persistentId']=str(uuid.uuid5(uuid.NAMESPACE_URL,'nsjt/p33/'+mat['canonical_id']))
    files={'levels/not_so_japan_toge/'+mat['output_path']:json_bytes({definition['name']:definition})}
    rows=[];inputs={str(directory/'manifest.json'):sha(directory/'manifest.json'),str(registry_path):sha(registry_path)}
    for candidate in load(directory/'manifest.json')['candidates']:
        folder=directory/candidate['id'];c=load(folder/'candidate.json');inputs[str(folder/'geometry.npz')]=sha(folder/'geometry.npz')
        with np.load(folder/'geometry.npz') as d:v,t=d['vertices'],d['triangles']
        origin=np.asarray(c['frames'][0]['position']);payload=dae_mesh(v-origin,t,mat['runtime_name'],c['id']+'_road')
        mesh=registry.register(resource_type='generated_rural_mesh',archive_sha256=sha(folder/'candidate.json'),
            virtual_path='generated/p33/'+c['id']+'/road.dae',content_sha256=hashlib.sha256(payload).hexdigest(),
            semantics={'role':'closed generated road','origin':origin.tolist(),'source_candidate':sha(folder/'candidate.json')},
            dependencies={'surface_material':mat['canonical_id']},extension='.dae',
            provenance={'origin':'Generated-only mesh; source endpoints measured, original assets unchanged'})
        member='levels/not_so_japan_toge/'+mesh['output_path'];files[member]=payload
        scene={'class':'TSStatic','name':'p33_'+mesh['canonical_id'],'persistentId':str(uuid.uuid5(uuid.NAMESPACE_URL,'nsjt/p33/'+mesh['canonical_id'])),
               '__parent':'P33GeneratedCorridors','shapeName':'/'+member,'position':origin.tolist(),'scale':[1,1,1],
               'isRenderEnabled':True,'collisionType':'Visible Mesh Final','decalType':'None'}
        rows.append({'candidate_id':c['id'],'mesh_id':mesh['canonical_id'],'material_id':mat['canonical_id'],
                     'scene':scene,'native_binding':'Unknown','source_texture_dependencies':[]})
    after=registry.to_dict();new={x['canonical_id']:x for x in after['resources']}
    if any(new[k]!=x for k,x in old.items()):raise ValueError('Accepted registry entries changed')
    output.mkdir(parents=True)
    for member,b in files.items():
        target=output/member;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(b)
    (output/'registry.json').write_bytes(json_bytes(after))
    (output/'scene_alternatives.json').write_bytes(json_bytes({'simultaneously_active':False,'alternatives':rows}))
    result={'schema':'nsjt-p33-resource-overlay/1','inputs':inputs,'files':{p:hashlib.sha256(b).hexdigest() for p,b in files.items()},
            'accepted_registry_entries_unchanged':True,'new_resources':len(new)-len(old),'new_level_identifiers':[],
            'original_ZIP_runtime_dependencies':[],'accepted_library_materialized':False,'runtime_ready':False,
            'scene_policy':'Alternative connector meshes only; do not activate all three or stage this engineering tree',
            'native_material_binding':'Unknown','physical_material_status':'Declared ASPHALT_OLD, numerical friction Unknown'}
    (output/'manifest.json').write_bytes(json_bytes(result));return result


def verify(output):
    output=Path(output);manifest=load(output/'manifest.json');registry=CanonicalRegistry.load(output/'registry.json')
    for path,digest in manifest['inputs'].items():
        if sha(path)!=digest:raise ValueError('Resource input changed: '+path)
    for path,digest in manifest['files'].items():
        if sha(output/path)!=digest:raise ValueError('Generated resource changed: '+path)
    baseline=CanonicalRegistry.load(ROOT/'build/p31_lod_fix/release01/registry.json')
    if any(registry.resources[k]!=r for k,r in baseline.resources.items()):raise ValueError('Baseline registry migration not authorized')
    rows=load(output/'scene_alternatives.json')
    if rows['simultaneously_active']:raise ValueError('Alternative road layouts must not be activated together')
    definitions={}
    for path in manifest['files']:
        if path.endswith('.materials.json'):definitions.update(load(output/path))
    ns={'c':'http://www.collada.org/2005/11/COLLADASchema'}
    for row in rows['alternatives']:
        shape=output/row['scene']['shapeName'].lstrip('/');tree=ET.fromstring(shape.read_bytes())
        bindings=tree.findall('.//c:instance_material',ns)
        materials={e.attrib['id']:e.attrib.get('name') for e in tree.findall('.//c:library_materials/c:material',ns)}
        targets=[materials.get(e.attrib['target'].lstrip('#')) for e in bindings]
        expected=registry.resources[row['material_id']]['runtime_name']
        if targets!=[expected] or expected not in definitions or definitions[expected]['mapTo']!=expected:
            raise ValueError('Generated mesh-to-material closure mismatch')
        if {e.attrib['material'] for e in tree.findall('.//c:triangles',ns)}!={e.attrib['symbol'] for e in bindings}:
            raise ValueError('Generated triangle slot lacks a material binding')
        if definitions[expected]['groundType']!='ASPHALT_OLD':raise ValueError('Generated physical material changed')
        mesh=registry.resources[row['mesh_id']]
        if mesh['dependencies']!={'surface_material':row['material_id']}:raise ValueError('Typed material dependency changed')
    return {'alternatives':len(rows['alternatives']),'static_dependency_closure':True,'old_resources_unchanged':True,'native_binding':'Unknown'}


def qualified_landscape(landscape):
    """A frozen acceptance review authorizes only its exact measured inputs."""
    landscape=Path(landscape);review=load(landscape/'final_static_review.json')
    if sha(landscape/'terrain_geometry.npz')!=review['geometry_npz_sha256']:
        raise ValueError('Landscape geometry differs from accepted source review')
    if sha(landscape/'terrain_plan.json')!=review['raw_plan_sha256']:
        raise ValueError('Landscape plan differs from accepted source review')
    from p33_landscape import json_bytes as landscape_bytes
    profile=load(landscape/'terrain_plan.json')['profile']
    if hashlib.sha256(landscape_bytes(profile)).hexdigest()!=review['profile_sha256']:
        raise ValueError('Landscape profile differs from accepted source review')
    qualified_path=Path(review['qualified_source_clearance_file'])
    if sha(qualified_path)!=review['qualified_source_clearance_sha256']:
        raise ValueError('Landscape qualified source evidence changed')
    qualified=load(qualified_path)
    if (qualified['binding']['geometry_sha256']!=review['geometry_npz_sha256'] or
        qualified['binding']['placements_sha256']!=sha(landscape/'placements.json')):
        raise ValueError('Landscape source evidence has different geometry or placements')
    if (review['unqualified_intersections'] or qualified['unqualified_intersections'] or
        review['maximum_source_boundary_contact_distance_m']>1e-8):
        raise ValueError('Generated landscape source protection is not qualified')
    return review


def build_landscape(landscape,road_overlay,output):
    """Append two own terrain resources; reference the road layer, do not copy it."""
    landscape=Path(landscape);road_overlay=Path(road_overlay);output=Path(output)
    if output.exists():raise ValueError('Fresh landscape resource layer required')
    verify(road_overlay)
    review=qualified_landscape(landscape)
    registry=CanonicalRegistry.load(road_overlay/'registry.json');old=dict(registry.resources)
    semantics={'class':'Material','version':1.5,'groundType':'DIRT',
               'Stages':[{'baseColorFactor':[.29,.25,.16,1],'roughnessFactor':.95,'metallicFactor':0}]}
    origin_id=fingerprint({'generator':'nsjt-p33-landscape-material/1','semantics':semantics})
    mat=registry.register(resource_type='material',archive_sha256=origin_id,
        virtual_path='generated/p33/earth.material.json',content_sha256=fingerprint(semantics),semantics=semantics,
        extension='.materials.json',provenance={'origin':'Project-authored plain engineering earth; not source-equivalent scenery'})
    definition=dict(semantics,name=mat['runtime_name'],mapTo=mat['runtime_name'],
                    persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,'nsjt/p33/'+mat['canonical_id'])))
    origin=np.asarray(load(landscape/'asset_origin.json')['origin_world_m'])
    with np.load(landscape/'terrain_geometry.npz') as data:v,t=data['vertices'],data['triangles']
    if not np.array_equal(origin,v[0]):raise ValueError('Landscape DAE origin differs from the verified mesh origin')
    payload=dae_mesh(v-origin,t,mat['runtime_name'],'p33_landscape_provisional')
    mesh=registry.register(resource_type='generated_rural_landscape',archive_sha256=sha(landscape/'terrain_geometry.npz'),
        virtual_path='generated/p33/landscape03/terrain.dae',content_sha256=hashlib.sha256(payload).hexdigest(),
        semantics={'role':'lane-excluded side terrain','origin':origin.tolist(),'profile':review['profile_sha256']},
        dependencies={'surface_material':mat['canonical_id']},extension='.dae',
        provenance={'origin':'Generated design DEM-relative terrain; not modified source stage'})
    if any(registry.resources[k]!=r for k,r in old.items()):raise ValueError('Existing overlay registry changed')
    files={'levels/not_so_japan_toge/'+mat['output_path']:json_bytes({mat['runtime_name']:definition}),
           'levels/not_so_japan_toge/'+mesh['output_path']:payload}
    scene={'class':'TSStatic','name':'p33_'+mesh['canonical_id'],'persistentId':str(uuid.uuid5(uuid.NAMESPACE_URL,'nsjt/p33/'+mesh['canonical_id'])),
           '__parent':'P33GeneratedCorridors','shapeName':'/levels/not_so_japan_toge/'+mesh['output_path'],
           'position':origin.tolist(),'scale':[1,1,1],'isRenderEnabled':True,'collisionType':'Visible Mesh Final','decalType':'None'}
    output.mkdir(parents=True)
    for member,b in files.items():
        p=output/member;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
    (output/'scene_patch.json').write_bytes(json_bytes(scene));(output/'registry.json').write_bytes(json_bytes(registry.to_dict()))
    result={'schema':'nsjt-p33-landscape-resource-layer/1','runtime_ready':False,'new_resources':2,
            'inputs':{str(road_overlay/'registry.json'):sha(road_overlay/'registry.json'),
                      str(landscape/'final_static_review.json'):sha(landscape/'final_static_review.json'),
                      str(landscape/'terrain_geometry.npz'):sha(landscape/'terrain_geometry.npz')},
            'material_id':mat['canonical_id'],'mesh_id':mesh['canonical_id'],
            'files':{p:hashlib.sha256(b).hexdigest() for p,b in files.items()},
            'base_resource_layer':str(road_overlay),'copied_base_assets':0,'previous_registry_entries_unchanged':True,
            'groundType':'DIRT','lane_support_floor':False,'native_binding_and_contact':'Unknown',
            'production_use':'Blocked: native stage transforms, source landscape blend and hydrology not accepted'}
    (output/'manifest.json').write_bytes(json_bytes(result));return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--directory',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--landscape',type=Path,help='Append a separate landscape layer on the supplied road-resource directory')
    a=p.parse_args();print(json.dumps(build_landscape(a.landscape,a.directory,a.output) if a.landscape else build(a.directory,a.output)))
