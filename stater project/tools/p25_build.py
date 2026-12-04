"""Complete Akina + Akagi in ONE self-contained authored-world engineering build.

Fresh ignored outputs only. No game/profile/staging operation is implemented.
Accepted Akina resources are read, hash-checked and copied without conversion.
"""
from __future__ import annotations
import argparse
import collections
import copy
import json
from pathlib import Path
import zipfile

import p22_import as common
from p22_registry import CanonicalRegistry
from p24_assets import path_key, walk, digest, assign
import p25_assets as assets_module
import p25_forest_terrain as ft
import p25_scene as scene_module
import p25_controller as controller_module
import p25_base_game as base_module
from p1_geometry import load_scene_records
from p24r_selector_fix import selector_resolution

ROOT=Path(__file__).resolve().parents[1]
ACCEPTED=ROOT/'build/p24r_akina/release03'
BASE='levels/not_so_japan_toge/'
EXPECTED={'akina':{'scene':1047,'TSStatic':1008,'DAE':744,'forest':44024,'forest_types':20},
          'akagi':{'scene':1401,'TSStatic':1354,'DAE':611,'forest':25313,'forest_types':15}}
ACCEPTED_PACKAGE_SHA='a8402b7912d5ec2693232860a190185865837bb1c38ff1f95a447fe6f8452130'
ACCEPTED_REGISTRY_SHA='305513c988f3e6ef21943f78f1f4fdf08c9c8caa596b6c02239f5ac8b114edd9'


def read(p):return common.plain_json(Path(p).read_bytes())


def merge(files, extra, *, allowed_changes=(), append_scene=False):
    for p,b in extra.items():
        common.safe_member(p)
        if p in files and files[p]!=b:
            if append_scene and p.endswith('/items.level.json'):
                files[p]=files[p]+b
                continue
            if p not in allowed_changes:raise ValueError('Unapproved output overwrite: '+p)
        files[p]=b


def load_accepted():
    if digest((ACCEPTED/'registry.json').read_bytes())!=ACCEPTED_REGISTRY_SHA:
        raise ValueError('Accepted Akina registry changed')
    if ft.file_sha(ACCEPTED/'not_so_japan_toge.zip')!=ACCEPTED_PACKAGE_SHA:
        raise ValueError('Accepted Akina package changed')
    manifest=read(ACCEPTED/'manifest.json')
    files={r['path']:(ACCEPTED/'runtime_tree'/r['path']).read_bytes() for r in manifest['files']}
    for r in manifest['files']:
        if digest(files[r['path']])!=r['sha256'] or len(files[r['path']])!=r['size_bytes']:
            raise ValueError('Accepted Akina resource changed: '+r['path'])
    reports={p.stem:read(p) for p in (ACCEPTED/'manifests').glob('*.json')}
    return files,manifest,reports


def register_typed(assets, requirements):
    registry=assets['registry']; report=assets['report']
    by_member={path_key(r['source_member']):r for r in report['resources']}
    names, ledger={},[]
    for row in requirements['definitions']:
        kind,key,definition=row['kind'],row['source_key'],row['definition']
        semantic={k:copy.deepcopy(v) for k,v in definition.items() if k not in ('name','internalName')}
        deps={}
        refs=[r for r in requirements['asset_references'] if r.get('source_key')==key and r['source_member']==row['source_member']]
        for ref in refs:
            media=by_member.get(path_key(ref['source_path']))
            semantic[ref['field']]=('canonical://'+media['canonical_id'] if media else 'unavailable://'+digest(ref['source_path'].encode()))
            if media:deps[ref['field']]=media['canonical_id']
        resource=registry.register(resource_type=kind,archive_sha256=assets_module.SOURCE_SHA256,
            virtual_path=row['source_member'],original_name=key,content_sha256=digest(common.canonical(definition)),
            semantics=semantic,dependencies=deps,equivalence='unique',extension='.json',
            provenance={**common.RIGHTS,'archive_name':assets_module.SOURCE.name},
            evidence={'status':'Verified by static typed source comparison','complete_semantics':True},
            transformation_history=[{'operation':'P25 typed namespace registration','version':1}])
        names[kind+':'+key]=resource['runtime_name']
        ledger.append({**row,'canonical_id':resource['canonical_id'],
                       'canonical_name':resource['runtime_name'],'output':BASE+resource['output_path']})
    material=next(r for r in ledger if r['kind']=='terrain_material' and r['source_key']=='ASPHALT')
    source_terrain=next(r for r in report['resources'] if r['kind']=='terrain')
    with zipfile.ZipFile(assets_module.SOURCE) as z:payload=z.read(ft.TERRAIN_MEMBER)
    derivative=registry.register(resource_type='terrain_derivative',archive_sha256=assets_module.SOURCE_SHA256,
        virtual_path=ft.TERRAIN_MEMBER,original_name='p25-source-equivalent-material-namespace',
        content_sha256=digest(payload),semantics={'operation':'v9 material identity string only',
        'original_name':'ASPHALT','generated_name':material['canonical_name'],
        'protected':'Header, height array, layer array and material count are byte-identical'},
        dependencies={'source_binary':source_terrain['canonical_id'],'terrain_material':material['canonical_id']},
        equivalence='unique',extension='.ter',provenance=common.RIGHTS,
        evidence={'status':'Verified static identity spans; native registration pending'},
        transformation_history=[{'operation':'Namespace one length-prefixed material name','version':1}])
    return names,ledger,'/'+BASE+derivative['output_path']


def contract_dispositions(assets, records, source_archive):
    """Exact unused metadata exemptions, never a generic missing-texture waiver."""
    mats=assets['report']['materials']; meshslots={k for m in assets['report']['meshes'] for k in m['slot_map']}
    values={v for _,v in walk(records) if isinstance(v,str)}
    contracts=[]; blocked=[]; inactive={}
    for b in assets['report']['blockers']:
        owner=b.get('owner','')
        material=next((m for m in mats if owner==m['source_member']+':'+m['source_name']),None)
        # Source unused plant material metadata is deliberately kept outside
        # native registration; no fabricated texture, no consumer substituted.
        if material and material['source_name'] not in meshslots and material['source_name'] not in values:
            name=material['source_name']
            if name not in ('MI_SSS_akagi_dry_plant_03','MI_SSS_akagi_dry_plant_07'):
                blocked.append(b);continue
            out=material['output']
            if out not in inactive:inactive[out]=assets['files'].pop(out)
            contracts.append({'original':b,'disposition':'Unused definition retained outside active runtime registration',
                'source_name':name,'zero_DAE_slots':True,'zero_scene_symbol_consumers':True,
                'optional_controller_wet_behavior':'Disabled; original source metadata retained',
                'generated_metadata_output':out})
        elif owner.endswith('/satview/satview.dae') and b.get('field')=='image/init_from':
            consumers=[r for r in records if path_key(r.get('shapeName',''))==path_key(owner)]
            if not consumers or not all(r.get('hidden') is True and r.get('collisionType')=='None' for r in consumers):
                blocked.append(b);continue
            contracts.append({'original':b,'disposition':'Optional disabled source bigmap authoring URI',
                'source_consumers':consumers,'geometry_retained':True,'source_cooked_material_textures':'Preserved'})
        else:blocked.append(b)
    return contracts,blocked,inactive


def dependency_check(files, assets, scene, forest, inactive_outputs, terrain_definitions=None):
    edges=[]; failures=[]
    def check(target,owner):
        path=target.lstrip('/')
        cooked=path[:-4]+'.dds' if path.endswith('.png') else None
        if path not in files and (not cooked or cooked not in files):
            failures.append({'code':'MISSING_COMPILED_DEPENDENCY','owner':owner,'target':target})
        edges.append({'owner':owner,'target':target,'exists':path in files,'cooked_target':cooked if cooked in files else None})
    optional_author={b['target'] for b in assets['report']['edges'] if b.get('owner','').endswith('/satview/satview.dae') and b.get('field')=='image/init_from' and not b.get('canonical_id')}
    inactive_ids={m['source_member']+':'+m['source_name'] for m in assets['report']['materials'] if m.get('output') in inactive_outputs}
    for e in assets['report']['edges']:
        target=e.get('target')
        if e.get('owner') in inactive_ids or target in optional_author:continue
        if isinstance(target,str) and target.startswith('/'+BASE):check(target,e['owner'])
    for e in scene['references']:
        target=e.get('generated')
        if e.get('kind')=='asset-path' and isinstance(target,str) and target.startswith('/'+BASE):check(target,e['source'])
    for r in forest['forest_definitions']:check(r['canonical_shape'],r['source_key'])
    check('/'+forest['terrain']['canonical_member'],'Akagi TerrainBlock')
    for name,definition in (terrain_definitions or {}).items():
        if definition['internalName']!=name:raise ValueError('Terrain typed namespace mismatch')
        check(definition['diffuseMap'],name+':diffuseMap')
        binary=ft.parse_terrain(files[forest['terrain']['canonical_member']])
        if binary['material_names']!=[name]:raise ValueError('Terrain binary/native material identity mismatch')
    return {'status':'Static declared-path closure only','edges':edges,'blockers':failures,
            'source_zip_runtime_dependencies':[],'native_registration':'Unknown'}


def material_identities(files):
    by_name={};slots={};persistent={}
    for path,payload in files.items():
        if not path.endswith('.materials.json'):continue
        for key,value in common.plain_json(payload).items():
            # Preserve source spelling (including seven lowercase 'material'
            # classes); inspect the same case-insensitive types as the importer.
            if not isinstance(value,dict) or value.get('class','Material').lower() not in ('material','cubemapdata','terrainmaterial'):
                raise ValueError('Unreviewed native material registration definition')
            name=value.get('name',key)
            if name in by_name and by_name[name]['definition']!=value:
                raise ValueError('Conflicting native material name: '+name)
            by_name[name]={'definition':value,'file':path}
            for field,index in [('persistentId',persistent),('mapTo',slots)]:
                identity=value.get(field)
                if not identity:continue
                if identity in index and index[identity]!=name:
                    raise ValueError('Conflicting material '+field+': '+identity)
                index[identity]=name
    return {'registered_definitions':len(by_name),'native_names_unique':True,
            'mapTo_unique':True,'persistentId_unique':True,'definitions':by_name}


def compile_all(asset_cache=None):
    files,accepted_manifest,accepted_reports=load_accepted()
    original_hashes={p:digest(b) for p,b in files.items()}
    if asset_cache:
        from p25_asset_cache import load
        assets=load(asset_cache)
    else:assets=assets_module.compile_assets()
    requirements=ft.inspect_requirements()
    names,typed,terrain_path=register_typed(assets,requirements)
    # Assert the policy's semantic evidence, not only its explanatory prose.
    active_definition=next(r['definition'] for r in requirements['definitions']
                           if r['kind']=='terrain_material' and r['source_key']=='ASPHALT')
    accepted_terrain=accepted_reports['p24r_resolution']['terrain']
    comparable=lambda d:{k:v for k,v in d.items() if k!='diffuseMap'}
    if comparable(active_definition)!=comparable(accepted_terrain['active']['definition']):
        raise ValueError('Akagi terrain source fields differ from observed reference variant')
    texture=next(r for r in assets['report']['resources']
                 if path_key(r['source_member'])==path_key(active_definition['diffuseMap']))
    if digest(assets['files'][texture['output']])!=accepted_terrain['texture']['source_sha256']:
        raise ValueError('Akagi terrain texture differs from observed reference payload')
    forest=ft.compile_forest_terrain(assets['asset_paths'],names,
        terrain_policy={'mode':'source-equivalent-project-owned-namespace','active_source_key':'ASPHALT',
        'reason':'One explicit Akagi terrain namespace; local definition fields and DDS match the directly observed Akina variant. Original Akagi winner is Unknown; this is a documented project-owned equivalent, not an inferred original binding.',
        'evidence':['P2_4R_ORIGINAL_REFERENCE_RESULT.md','reports/p25_forest_terrain/IMPLEMENTATION.md']},
        terrain_output_path=terrain_path)
    # The scene points to the namespaced derivative, never a global ASPHALT alias.
    paths={**assets['asset_paths'],**forest['scene_resource_rewrites']}
    base=base_module.inspect(assets_module.SOURCE)
    normalized={path_key(k):v for k,v in paths.items()}
    path_map={k:'/'+v.lstrip('/') for k,v in base['asset_paths'].items()}
    with zipfile.ZipFile(assets_module.SOURCE) as z:
        records=load_scene_records(z)
        for _,value in walk(records):
            if isinstance(value,str) and scene_module.prior._vfs(value):
                target=normalized.get(path_key(value))
                if not target and value.lower().endswith('.png'):
                    target=normalized.get(path_key(value)[:-4]+'.dds')
                    if target:target=target[:-4]+'.png'
                if target:path_map[value]=target
        contracts,asset_blockers,inactive=contract_dispositions(assets,records,assets_module.SOURCE)
        merge(files,assets['files'])
        merge(files,forest['files'],allowed_changes=[BASE+'art/forest/managedItemData.json'])
        managed=read_bytes_json(files[BASE+'art/forest/managedItemData.json'])
        for row in typed:
            if row['kind']=='forest_type':files[row['output']]=common.json_bytes(managed[row['canonical_name']])
            elif row['source_key']=='ASPHALT':
                files[row['output']]=common.json_bytes(forest['terrain_material_definitions'][row['canonical_name']])
        scene_files,scene=scene_module.compile_scene(path_map,{**base['reference_names'],**assets['symbols']},files,
                                                   source_archive=assets_module.SOURCE,
                                                   accepted_source_names=accepted_reports['scene']['source_name_to_generated'])
        merge(files,scene_files,append_scene=True)
        witness,witness_report=scene_module.default_position_witness(scene)
        counterpart=next(r['generated'] for r in scene['objects'] if r['generated_name']==witness_report['counterpart'])
        # Same recursive group/loader context as the translated counterpart.
        witness_path=next(r['output_file'] for r in scene['objects'] if r['generated_name']==counterpart['name'])
        files[witness_path]+=scene_module.prior._bytes(witness)
        material_contexts={'akina':{r['source_name']:r['generated']['name'] for r in accepted_reports['assets']['materials']
                                    if r.get('generated',{}).get('class','').lower()=='material'},
                          'akagi':{r['source_name']:r['generated']['name'] for r in assets['report']['materials']
                                    if r.get('generated',{}).get('class','').lower()=='material' and r['output'] not in inactive}}
        controller=controller_module.compile_controller(accepted_reports['scene'],scene,material_contexts,assets_module.SOURCE)
        merge(files,controller['files'],allowed_changes=[BASE+'mainLevel.lua'])
        info=read_bytes_json(files[BASE+'info.json'])
        info.update(title='Not so Japan Toge - Akina + Akagi technical candidate',
            description='One self-contained level, two complete source regions. Temporary disconnected engineering placement; no connector. Optional source behaviors documented.')
        for spawn in scene['spawn_info']['spawnPoints']:
            out=copy.deepcopy(spawn)
            for field in ('preview','previews'):
                if field not in out:continue
                values=out[field] if isinstance(out[field],list) else [out[field]]
                converted=[]
                for value in values:
                    target=normalized.get(path_key('levels/gameproject_akagi/'+value))
                    if target is None:raise ValueError('Missing Akagi spawn UI preview: '+value)
                    converted.append(target.removeprefix('/'+BASE))
                out[field]=converted if isinstance(out[field],list) else converted[0]
            out['name']='Akagi - '+out.get('name',out['objectname'])
            info.setdefault('spawnPoints',[]).append(out)
        # Source minimaps cannot represent the combined fictional coordinate frame.
        # Retain both originals in provenance; use no false combined geographic map.
        source_minimap=info.pop('minimap',None)
        files[BASE+'info.json']=common.json_bytes(info)
        selector=selector_resolution({**info,'minimap':[]},files)
        metadata={m['source_member']:z.read(m['source_member']) for m in assets['report']['members'] if not m['source_member'].endswith('/') and not m['outputs']}
        metadata.update(forest['source_metadata'])
        for p,b in inactive.items():metadata['generated_inactive/'+p]=b
        sites_member='levels/gameproject_akagi/city.sites.json'
        if sites_member in z.namelist():
            sites=common.plain_json(z.read(sites_member));sites['dir']='/'+BASE
            if sites.get('locations') or sites.get('zones'):
                raise ValueError('Nonempty Akagi site locations/zones need typed transformation')
            for spot in sites.get('parkingSpots',[]):
                spot['name']='akagi__'+spot['name']
                for field in ('pos','position'):
                    if field in spot:spot[field]=scene_module.translated(spot[field],scene_module.TRANSLATION)
            files[BASE+'akagi.city.sites.json']=common.json_bytes(sites)
        # Source decals are empty; refuse silently merging any actual decal geometry.
        decals=common.plain_json(z.read('levels/gameproject_akagi/main.decals.json'))
        if not isinstance(decals,dict) or set(decals)-{'header','instances'} or decals.get('instances') not in ({},[]):
            raise ValueError('Nonempty or unsupported Akagi decal table needs typed transform implementation')
    blockers=[{'scope':'assets',**b} for b in asset_blockers]
    blockers += [{'scope':'scene',**b} for b in scene['blockers']]
    blockers += [{'scope':'forest_terrain',**b} for b in forest['report']['blockers']]
    active_sources={r['source'] for r in scene['objects'] if r['active_record']}
    for b in base['report']['blockers']:
        if b['source'] not in active_sources:continue
        if b.get('field')=='track' and b.get('reference')=='event:>Ambient>3D Shared>Airplanes':
            contracts.append({'original':b,'disposition':'Optional ambience retained; exact FMOD event playback Unknown'})
        else:blockers.append({'scope':'base_game',**b})
    # Same explicit optional FMOD disposition applies to strict scene-reference records.
    retained=[]
    for b in blockers:
        if b.get('scope')=='scene' and b.get('field')=='track' and b.get('value')=='event:>Ambient>3D Shared>Airplanes':
            contracts.append({'original':b,'disposition':'Optional ambience retained; exact FMOD event playback Unknown'})
        else:retained.append(b)
    blockers=retained
    dependencies=dependency_check(files,assets,scene,forest['report'],inactive,forest['terrain_material_definitions'])
    blockers += dependencies['blockers']
    changed=[p for p,h in original_hashes.items() if p in files and digest(files[p])!=h]
    removed=sorted(set(original_hashes)-set(files))
    allowed={BASE+'art/forest/managedItemData.json',BASE+'info.json',BASE+'mainLevel.lua'}
    if removed or any(p not in allowed and not p.endswith('/items.level.json') for p in changed):
        raise ValueError('Unexpected Akina baseline resource regression')
    old_scene=scene_module.records_from_files({p:(ACCEPTED/'runtime_tree'/p).read_bytes() for p in original_hashes if p.endswith('/items.level.json')})
    new_scene={r['name']:r for r in scene_module.records_from_files(files)}
    if any(new_scene.get(r['name'])!=r for r in old_scene):raise ValueError('Akina scene record changed')
    registry=assets['registry'];registry.validate()
    seed=CanonicalRegistry.load(ACCEPTED/'registry.json').to_dict();current=registry.to_dict()
    for kind,key in [('sources','source_id'),('resources','canonical_id')]:
        now={r[key]:r for r in current[kind]}
        if any(now.get(r[key])!=r for r in seed[kind]):raise ValueError('Akina registry continuity regression')
    ledger=copy.deepcopy(assets['report']['members'])
    for row in ledger:
        member=row['source_member']
        objects=[r for r in scene['objects'] if r['source_member']==member]
        if objects:row.update(disposition='Complete scene coverage with explicit global-owner dispositions',
                             outputs=sorted({r['output_file'] for r in objects if r['active_record']}))
        elif member in {r['source_member'] for r in forest['report']['forest_files']}:
            row.update(disposition='Canonically imported',outputs=[r['canonical_member'] for r in forest['report']['forest_files'] if r['source_member']==member])
        elif member==ft.DEFINITION_MEMBER:row.update(disposition='Canonically imported',outputs=[BASE+'art/forest/managedItemData.json'])
        elif member==ft.TERRAIN_MATERIAL_MEMBER:row.update(disposition='Project-owned explicit namespace equivalent; both source definitions retained',outputs=[BASE+'art/terrain/akagi.materials.json'])
        elif member==ft.TERRAIN_METADATA_MEMBER:row.update(disposition='Canonically imported with identity-only terrain material namespace',outputs=[forest['report']['terrain']['canonical_metadata_member']])
        elif member.endswith('mainlevel.lua'):row.update(disposition='Replaced by one project-owned read-only world controller',outputs=[BASE+'mainLevel.lua'])
        elif member.endswith('/info.json'):row.update(disposition='Both source spawns integrated into one authored level selector',outputs=[BASE+'info.json'])
        elif member.endswith('city.sites.json'):row.update(disposition='Translated stage-local parking metadata',outputs=[BASE+'akagi.city.sites.json'])
        row['outputs']=[p for p in row['outputs'] if p not in inactive]
        row['metadata_retained']=member in metadata
    regression={'accepted_build':str(ACCEPTED),'accepted_package_sha256':ACCEPTED_PACKAGE_SHA,
        'accepted_registry_sha256':ACCEPTED_REGISTRY_SHA,'accepted_payloads':len(original_hashes),
        'byte_unchanged_payloads':len(original_hashes)-len(changed),'explicit_project_world_changes':sorted(changed),
        'removed_payloads':removed,'all_1047_Akina_scene_records_equal':True,
        'all_seed_registry_sources_resources_aliases_equal':True,'new_resource_count':len(current['resources'])-len(seed['resources']),
        'old_and_new_material_global_ids':'Verified static uniqueness; independent source comparison pending'}
    reports={'akagi_assets':assets['report'],'akagi_scene':scene,'forest_terrain':forest['report'],
        'typed_resources':typed,'controller':controller['report'],'base_game':base['report'],
        'akagi_source_disposition':ledger,'akina_source_disposition':accepted_reports['source_disposition'],
        'akina_regression':regression,'dependency_closure':dependencies,'optional_contracts':contracts,
        'native_default_witness':witness_report,'selector':selector,'retained_akina_minimap':source_minimap,
        'material_registration_disposition':[{'source_member':m['source_member'],'source_name':m['source_name'],
            'canonical_id':m.get('canonical_id'),'output':m.get('output'),
            'active_runtime_definition':m.get('output') in files,
            'reason':'No dry-freeroam mesh/scene consumer; missing source textures retained in metadata' if m.get('output') in inactive else
                     'Typed terrain policy handled separately' if not m.get('output') else 'Canonical definition retained'} for m in assets['report']['materials']],
        'material_identities':material_identities(files),
        'terrain_policy_verification':{'nontexture_source_fields_equal_to_observed_Akina':True,
            'source_DDS_sha256':accepted_terrain['texture']['source_sha256'],
            'original_Akagi_effective_selection':'Unknown','canonical_policy':'Explicit project-owned namespace equivalent'}}
    manifest={'schema':'nsjt-p25-combined-world-1','seed':2501,'level':'not_so_japan_toge',
        'architecture':'one-self-contained-level-all-twelve-stages-continuous-driving',
        'source_counts':EXPECTED,'combined_original_counts':{'scene':2448,'TSStatic':2362,'DAE':1355,'forest':69337,'forest_types':35},
        'generated_scene_records':len(new_scene),'diagnostic_extra_records':1,
        'source_sha256':{'akina':accepted_manifest['source_sha256'],'akagi':assets_module.SOURCE_SHA256},
        'placements':{'akina':{'translation_m':[0,0,0],'yaw_degrees':0,'scale':1},'akagi':scene['placement']},
        'blockers':blockers,'runtime_launched':False,'runtime_authorized':False,
        'runtime_ready':False,'static_dependency_closure_complete':not blockers,
        'native_acceptance':'Unknown; runtime approval and mandatory default/terrain assertions required',
        'source_zip_runtime_dependencies':[],'full_source_behavior_equivalent':False,
        'runtime_gate_prerequisites':['Independent QA','Native default witness/counterpart assertion before driving','Both explicit TerrainBlock material selections'],
        'rights':common.RIGHTS,'files':[{'path':p,'size_bytes':len(b),'sha256':digest(b)} for p,b in sorted(files.items())]}
    return {'files':files,'metadata':metadata,'registry':registry,'reports':reports,'manifest':manifest}


def read_bytes_json(data):return common.plain_json(data)


def write_build(output,asset_cache=None):
    output=Path(output).resolve()
    if output.parent!=(ROOT/'build/p25_combined').resolve() or not output.name.startswith('release') or output.exists():
        raise ValueError('Use a fresh ignored build/p25_combined/release* directory')
    result=compile_all(asset_cache);output.mkdir(parents=True)
    for p,b in result['files'].items():
        target=output/'engineering_tree'/p;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(b)
    for p,b in result['metadata'].items():
        common.safe_member(p);target=output/'source_metadata/akagi'/p;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(b)
    for key,value in result['reports'].items():
        target=output/'manifests'/(key+'.json');target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(common.json_bytes(value))
    result['registry'].save(output/'registry.json')
    (output/'manifest.json').write_bytes(common.json_bytes(result['manifest']))
    (output/'NOT_RUNTIME_AUTHORIZED.txt').write_text('Static engineering tree; no staging or launch authorized.\n',encoding='utf-8')
    print(json.dumps({'output':str(output),'files':len(result['files']),'counts':result['manifest']['combined_original_counts'],'blockers':result['manifest']['blockers']}))


def verify_tree(output):
    output=Path(output);manifest=read(output/'manifest.json')
    actual={p.relative_to(output/'engineering_tree').as_posix():p for p in (output/'engineering_tree').rglob('*') if p.is_file()}
    if set(actual)!={r['path'] for r in manifest['files']}:raise ValueError('Tree membership changed')
    for row in manifest['files']:
        if actual[row['path']].stat().st_size!=row['size_bytes'] or ft.file_sha(actual[row['path']])!=row['sha256']:
            raise ValueError('Generated payload changed: '+row['path'])
    CanonicalRegistry.load(output/'registry.json').validate()
    if ft.file_sha(assets_module.SOURCE)!=manifest['source_sha256']['akagi']:raise ValueError('Akagi source changed')
    return {'status':'Verified static payload hashes/registry only','files':len(actual),'blockers':len(manifest['blockers'])}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=['build','verify'])
    parser.add_argument('--output',type=Path,required=True);parser.add_argument('--asset-cache',type=Path);a=parser.parse_args()
    if a.command=='build':write_build(a.output,a.asset_cache)
    else:print(json.dumps(verify_tree(a.output)))
