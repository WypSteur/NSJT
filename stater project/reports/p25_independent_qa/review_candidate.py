"""Independent source-versus-generated P25 QA; no build/profile/runtime writes."""
import argparse
import collections
import copy
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import sys
import time
import zipfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from p24_dae import verify_dae

OUT=Path(__file__).parent
ACCEPTED=ROOT/'build/p24r_akina/release03'
SOURCE=ROOT.parent/'Initial D The Arcade Map Ports/gameproject_akagi.zip'
DX=4760.9279
def load(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def rows(payload):return [json.loads(line) for line in payload.decode('utf-8-sig').splitlines() if line.strip()]
def point(value):return [value[0]+DX,value[1],value[2]]
def walk(value,path=()):
    if isinstance(value,dict):
        for k,v in value.items():yield from walk(v,path+(k,))
    elif isinstance(value,list):
        for i,v in enumerate(value):yield from walk(v,path+(i,))
    else:yield path,value

def review(build,repeat=None):
    start=time.monotonic();build=Path(build);tree=build/'engineering_tree';manifest=load(build/'manifest.json')
    scene=load(build/'manifests/akagi_scene.json');assets=load(build/'manifests/akagi_assets.json');forest=load(build/'manifests/forest_terrain.json')
    contracts=load(build/'manifests/optional_contracts.json');baseline=load(OUT/'baseline.local.json')
    checks={};failures=[]
    def check(name,condition,detail=None):
        checks[name]=bool(condition)
        if not condition:failures.append({'check':name,'detail':detail})
    files={p.relative_to(tree).as_posix():p for p in tree.rglob('*') if p.is_file()}
    check('manifest_exact_payload_set',set(files)=={r['path'] for r in manifest['files']})
    check('all_manifest_payload_hashes',all(p['size_bytes']==files[p['path']].stat().st_size and p['sha256']==sha(files[p['path']]) for p in manifest['files']))
    check('accepted_akina_package_unchanged',sha(ACCEPTED/'not_so_japan_toge.zip')==baseline['accepted_package_sha256'])
    check('accepted_akina_registry_unchanged',sha(ACCEPTED/'registry.json')==baseline['accepted_registry_sha256'])
    unchanged=[];changed=[];removed=[]
    for r in baseline['accepted_runtime_payloads']:
        if r['path'] not in files:removed.append(r['path'])
        elif sha(files[r['path']])==r['sha256']:unchanged.append(r['path'])
        else:changed.append(r['path'])
    allowed={'levels/not_so_japan_toge/info.json','levels/not_so_japan_toge/mainLevel.lua','levels/not_so_japan_toge/art/forest/managedItemData.json'}
    check('no_akina_payload_removed',not removed,removed)
    check('only_reviewed_world_bridge_or_scene_append_changes',all(p in allowed or p.endswith('/items.level.json') for p in changed),changed)
    generated=[]
    for p in files:
        if p.endswith('items.level.json'):generated+=rows(files[p].read_bytes())
    by_name={r['name']:r for r in generated}
    check('all_generated_scene_names_unique',len(by_name)==len(generated))
    ids=[r['persistentId'] for r in generated if r.get('persistentId')]
    check('all_generated_scene_ids_unique',len(ids)==len(set(ids)))
    old_scene=[]
    for p in (ACCEPTED/'runtime_tree').rglob('items.level.json'):old_scene+=rows(p.read_bytes())
    check('all1047_akina_scene_records_exact',len(old_scene)==1047 and all(by_name.get(r['name'])==r for r in old_scene))
    old_registry=load(ACCEPTED/'registry.json');new_registry=load(build/'registry.json')
    for key,identity in [('resources','canonical_id'),('sources','source_id')]:
        index={r[identity]:r for r in new_registry[key]}
        check('registry_'+key+'_append_only_exact',all(index.get(r[identity])==r for r in old_registry[key]))
    check('source_akagi_zip_unchanged',sha(SOURCE)==baseline['source_akagi_sha256'])
    with zipfile.ZipFile(SOURCE) as archive:
        originals={}
        for member in archive.namelist():
            if member.endswith('items.level.json'):
                for n,line in enumerate(archive.read(member).decode('utf-8-sig').splitlines(),1):
                    if line.strip():originals[member+':'+str(n)]=json.loads(line)
        ledger={r['source']:r for r in scene['objects']}
        check('all1401_akagi_scene_sources_accounted_once',len(originals)==len(scene['objects'])==len(ledger)==1401 and set(originals)==set(ledger))
        active=[r for r in scene['objects'] if r['active_record']]
        ownership=scene['world_ownership'];excluded={r['source'] for r in ownership}
        check('all12_global_substitutions_have_exact_provenance',len(ownership)==12 and all(r['original']==originals[r['source']] and r['generated_owner'] in by_name and by_name[r['generated_owner']]['class']==r['source_class'] and r['native_behavior_equivalence'].startswith('Unknown') for r in ownership))
        check('source_coverage2448_with_dispositions',len(old_scene)+len(ledger)==2448 and len(active)+len(ownership)==1401)
        check('source_TSStatic2362_preserved_plus_one_diagnostic',sum(r['class']=='TSStatic' for r in originals.values())==1354 and sum(r['class']=='TSStatic' for r in generated)==2363)
        translation_errors=[];protected_errors=[];ref_changes=collections.Counter();omissions=0
        reference_fields={'name','persistentId','__parent','cloneOrigin','shapeName','terrainFile','ambientScaleGradientFile','colorizeGradientFile','fogScaleGradientFile','nightFogGradientFile','sunScaleGradientFile','texture','filename','fileName','material','cubemap0','nightCubemap','globalEnviromentMap','moonMat','flareType','track','dataBlock','soundAmbience','animationType','sourceGroup'}
        for key,row in ledger.items():
            src=originals[key];dst=row['generated']
            if key in excluded:
                if dst is not None:protected_errors.append((key,'inactive generated record present'))
                continue
            if by_name.get(row['generated_name'])!=dst:protected_errors.append((key,'ledger/tree mismatch'))
            if src['class'] in {'TSStatic','TerrainBlock','SpawnSphere','DecalRoad','SpotLight','PointLight','SFXEmitter','SFXSpace'}:
                expected=point(src['position']) if 'position' in src else [DX,0,0]
                if dst.get('position')!=expected:translation_errors.append((key,'position',dst.get('position'),expected))
                if 'position' not in src:omissions+=1
            if src['class']=='DecalRoad':
                if dst['nodes']!=[point(n[:3])+n[3:] for n in src['nodes']]:translation_errors.append((key,'AI nodes'))
            for field,value in src.items():
                if field in reference_fields:
                    if dst.get(field)!=value:ref_changes[field]+=1
                    continue
                if field in ('position','nodes'):continue
                if dst.get(field)!=value or field not in dst:protected_errors.append((key,field,value,dst.get(field)))
            extra=set(dst)-set(src)-{'name','persistentId','position'}
            if src.get('name')=='MissionGroup' and src['class']=='SimGroup' and dst.get('__parent')=='MissionGroup':extra.discard('__parent')
            if extra:protected_errors.append((key,'unexpected fields',sorted(extra)))
            for field in ('collisionType','decalType','isRenderEnabled','rotationMatrix','scale','hidden'):
                if (field in src)!=(field in dst) or src.get(field)!=dst.get(field):protected_errors.append((key,'protected '+field))
        check('all_akagi_world_positions_and_AI_nodes_exact',not translation_errors,translation_errors[:20])
        check('all_akagi_nonidentity_reference_fields_unchanged',not protected_errors,protected_errors[:30])
        check('571_omitted_TSStatic_positions_explicit_unverified_contract',omissions==571 and scene['omitted_position_contract']['count']==571 and scene['omitted_position_contract']['status'].startswith('Proposed'))
        witness=load(build/'manifests/native_default_witness.json');w=by_name[witness['generated_name']];counterpart=by_name[witness['counterpart']]
        check('disclosed_default_witness_preserves_omission',witness['test_only'] and 'position' not in w and w['collisionType']=='None' and w['isRenderEnabled'] is False and counterpart['position']==[DX,0,0] and w['shapeName']==counterpart['shapeName'] and w['__parent']==counterpart['__parent'])
        check('one_world_forest_environment_owner',sum(r['class']=='Forest' for r in generated)==1 and sum(r['class']=='LevelInfo' for r in generated)==1 and sum(r['class']=='TimeOfDay' for r in generated)==1 and sum(r['class']=='ScatterSky' for r in generated)==1)
        check('two_TerrainBlocks_four_original_spawns',sum(r['class']=='TerrainBlock' for r in generated)==2 and sum(r['class']=='SpawnSphere' for r in generated)==4)
        groups={r['name'] for r in generated if r['class']=='SimGroup'}
        check('all_generated_parent_references_resolve',all(not r.get('__parent') or r['__parent'] in groups for r in generated))
        # Independently invoke the accepted verifier over source bytes and final outputs, never rerun conversion.
        dae_errors=[];all_slots=set()
        for i,r in enumerate(assets['meshes'],1):
            try:
                verify_dae(archive.read(r['source_member']),files[r['output']].read_bytes(),r['slot_map'],r.get('uri_map'))
                all_slots.update(r['slot_map'])
            except Exception as error:dae_errors.append({'source':r['source_member'],'error':str(error)})
            if i%100==0:print('Independent original/final DAE preservation',i,flush=True)
        check('all611_final_DAE_pass_source_preservation_verifier',len(assets['meshes'])==611 and not dae_errors,dae_errors[:20])
        forest_errors=[];instance_count=0;forest_types={r['source_key']:r['canonical_name'] for r in forest['forest_definitions']}
        for r in forest['forest_files']:
            src=rows(archive.read(r['source_member']));dst=rows(files[r['canonical_member']].read_bytes());instance_count+=len(src)
            if len(src)!=len(dst):forest_errors.append((r['source_member'],'count'));continue
            for index,(a,b) in enumerate(zip(src,dst),1):
                expected=copy.deepcopy(a);expected['pos']=point(a['pos']);expected['type']=forest_types[a['type']]
                if expected!=b:forest_errors.append((r['source_member'],index))
        check('all25313_Akagi_forest_records_type_position_ctxid_exact',instance_count==25313 and not forest_errors,forest_errors[:20])
        managed_path='levels/not_so_japan_toge/art/forest/managedItemData.json';managed=load(files[managed_path]);old_managed=load(ACCEPTED/'runtime_tree'/managed_path)
        check('old20_forest_definitions_exact_new15_complete',len(managed)==35 and len(forest_types)==15 and all(managed.get(k)==v for k,v in old_managed.items()))
        for row in forest['forest_definitions']:
            expected=copy.deepcopy(row['source_definition']);expected['name']=expected['internalName']=row['canonical_name'];expected['shapeFile']=row['canonical_shape']
            check('forest_definition_'+row['source_key'],managed[row['canonical_name']]==expected and expected['shapeFile'].lstrip('/') in files)
        forest_total=sum(len(rows(p.read_bytes())) for member,p in files.items() if member.endswith('.forest4.json'))
        check('all69337_forest_placements35partitions',forest_total==69337 and sum(p.endswith('.forest4.json') for p in files)==35)
        terrain=forest['terrain'];old_binary=archive.read('levels/gameproject_akagi/terrain.ter');new_binary=files[terrain['canonical_member']].read_bytes();prefix=5+256*256*3+4
        check('terrain_only_material_identity_tail_changed',old_binary[:prefix]==new_binary[:prefix] and old_binary[prefix+1:].decode()=='ASPHALT' and len(new_binary)==prefix+1+new_binary[prefix] and new_binary[prefix+1:].decode().startswith('NSJT_TERRAIN_MATERIAL_'))
        check('source_terrain_binary_retained_exact',files[terrain['source_binary_canonical_member']].read_bytes()==old_binary)
        native_defs=load(files['levels/not_so_japan_toge/art/terrain/akagi.materials.json']);tm=next(iter(native_defs.values()))
        check('terrain_binary_namespaced_material_reference_matches',len(native_defs)==1 and tm['internalName']==tm['name']==new_binary[prefix+1:].decode() and tm['groundmodelName']=='ASPHALT' and tm['diffuseMap'].lstrip('/') in files)
        original_tm=json.loads(archive.read('levels/gameproject_akagi/art/terrain/main.materials.json'))['ASPHALT']
        ignored_tm={'name','internalName','persistentId','diffuseMap'}
        check('terrain_equivalent_policy_keeps_nonidentity_source_fields',{k:v for k,v in tm.items() if k not in ignored_tm}=={k:v for k,v in original_tm.items() if k not in ignored_tm} and forest['terrain']['source_original_selection'].startswith('Unknown') and forest['terrain']['policy']['mode']=='source-equivalent-project-owned-namespace')
        check('terrain_diffuse_original_payload_exact',files[tm['diffuseMap'].lstrip('/')].read_bytes()==archive.read(original_tm['diffuseMap'].lstrip('/')))
        # Exact unused missing-material contracts: no global missing-asset waiver.
        inactive={r['source_name'] for r in contracts if r.get('disposition')=='Unused definition retained outside active runtime registration'}
        values={v for obj in originals.values() for _,v in walk(obj) if isinstance(v,str)}
        check('only_two_exact_unused_plant_definitions_exempt',inactive=={'MI_SSS_akagi_dry_plant_03','MI_SSS_akagi_dry_plant_07'} and not(inactive&all_slots) and not(inactive&values))
        material_errors=[];material_count=0
        reference_leafs={'name','mapTo','persistentId','baseColorMap','normalMap','roughnessMap','opacityMap','emissiveMap','metallicMap','metallicRoughnessMap','ambientOcclusionMap','clearCoatMap','clearCoatNormalMap','colorMap','overlayMap','detailMap','detailNormalMap','diffuseMap','macroMap','cubeFace','cubemap'}
        inactive_material_names={r['source_name'] for r in contracts if r.get('disposition')=='Unused definition retained outside active runtime registration'}
        for material in assets['materials']:
            if 'generated' not in material:continue
            definition=material['generated'];original=material['source'];material_count+=1
            source_table=json.loads(archive.read(material['source_member']))
            if source_table.get(material['source_name'])!=original:material_errors.append((material['source_name'],'source report differs from actual original'))
            for field,value in walk(original):
                if any(key in reference_leafs for key in field if isinstance(key,str)):continue
                cursor=definition
                try:
                    for key in field:cursor=cursor[key]
                    if cursor!=value:material_errors.append((material['source_name'],field,value,cursor))
                except (KeyError,IndexError,TypeError):material_errors.append((material['source_name'],field,'missing'))
            for field in ('groundType','groundmodelName','class'):
                if (field in original)!=(field in definition) or original.get(field)!=definition.get(field):material_errors.append((material['source_name'],field,'protected association changed'))
        check('all_source_material_nonreference_properties_ground_omissions_preserved',not material_errors,material_errors[:30])
        active_material_names=set();mapto=collections.defaultdict(list);native_ids=collections.defaultdict(list);missing_paths=[]
        optional_uris={r['original'].get('generated_reference') for r in contracts if r.get('disposition')=='Optional disabled source bigmap authoring URI'}
        for member,path in files.items():
            if not member.endswith('.json') or member.endswith('items.level.json'):continue
            try:data=load(path)
            except ValueError:continue
            for field,value in walk(data):
                if isinstance(value,str) and value.startswith('/levels/not_so_japan_toge/'):
                    target=value.lstrip('/');cooked=target[:-4]+'.dds' if target.endswith('.png') else None
                    directory_exists=value.endswith('/') and field[-1:] == ('dir',) and any(p.startswith(target) for p in files)
                    if target not in files and (not cooked or cooked not in files) and value not in optional_uris and not directory_exists:missing_paths.append({'owner':member,'field':list(field),'target':value})
            if member.endswith('.materials.json'):
                for key,definition in data.items():
                    if not isinstance(definition,dict):continue
                    if definition.get('class','').lower()=='material':
                        active_material_names.add(definition.get('name',key));mapto[definition.get('mapTo')].append(member)
                    if definition.get('persistentId'):native_ids[definition['persistentId']].append((member,key))
        check('all_actual_runtime_JSON_canonical_paths_close',not missing_paths,missing_paths[:20])
        check('no_active_duplicate_material_mapTo',all(k is not None and len(v)==1 for k,v in mapto.items()),{k:v for k,v in mapto.items() if k is None or len(v)!=1})
        check('active_material_persistent_ids_unique',all(len(v)==1 for v in native_ids.values()),{k:v for k,v in native_ids.items() if len(v)!=1})
        inactive_outputs={r.get('generated_metadata_output') for r in contracts if r.get('source_name') in inactive}
        check('inactive_material_outputs_outside_runtime',not(inactive_outputs&set(files)))
        sat=[r for r in contracts if r.get('disposition')=='Optional disabled source bigmap authoring URI']
        check('satellite_geometry_retained_only_hidden_noncolliding',len(sat)==1 and sat[0]['geometry_retained'] and all(r['hidden'] is True and r['collisionType']=='None' for r in sat[0]['source_consumers']))
        check('all860_Akagi_members_have_disposition',len(load(build/'manifests/akagi_source_disposition.json'))==len(archive.namelist()) and {r['source_member'] for r in load(build/'manifests/akagi_source_disposition.json')}==set(archive.namelist()))
    check('one_level_canonical_runtime_tree',all(p.startswith('levels/not_so_japan_toge/') for p in files) and manifest['source_zip_runtime_dependencies']==[])
    closure=load(build/'manifests/dependency_closure.json')
    closure_errors=[r for r in closure['edges'] if r['target'].lstrip('/') not in files and not (r.get('cooked_target') in files)]
    check('all_declared_dependency_edges_resolve_actual_payload',not closure_errors and closure['blockers']==[],closure_errors[:20])
    check('explicit_TerrainMaterial_diffuse_dependency_record',any(r['owner']==tm['name']+':diffuseMap' and r['target']==tm['diffuseMap'] for r in closure['edges']))
    check('no_native_or_behavior_acceptance_claim',manifest['runtime_launched'] is False and manifest['runtime_authorized'] is False and manifest['runtime_ready'] is False and manifest['full_source_behavior_equivalent'] is False)
    repeat_result=None
    if repeat:
        a={p.relative_to(build).as_posix():sha(p) for p in build.rglob('*') if p.is_file()};b={p.relative_to(repeat).as_posix():sha(p) for p in Path(repeat).rglob('*') if p.is_file()};repeat_result=a==b;check('entire_repeat_build_identical',repeat_result)
    result={'build':str(build),'verdict':'Passed static independent comparisons; native gate still required' if not failures else 'Static QA findings require review','checks_passed':sum(checks.values()),'checks_total':len(checks),'checks':checks,'failures':failures,'Akina_payloads_byte_unchanged':len(unchanged),'Akina_project_world_changed_paths':changed,'Akina_removed_paths':removed,'source_record_counts':{'Akina':1047,'Akagi':1401,'total':2448,'TSStatic_source_instances':2362,'diagnostic_extra_TSStatic':1,'generated_active_records':len(generated),'global_owner_substitutions':len(ownership)},'forest_placements':forest_total,'DAE_source_verifications':611,'registry_seed_resources':len(old_registry['resources']),'registry_resources':len(new_registry['resources']),'independent_extra_dependency_errors':missing_paths,'declared_dependency_edges_verified':len(closure['edges']),'conditional_bounds_reference':'reports/p25_independent_qa/baseline.local.json; retained P1 omitted-origin assumptions and technical translation only','forest_bounds_scope':'Instance anchors only; mesh canopy/LOD render bounds not verified','source_local_sound_scopes':[{'source':key,'source_position':r.get('position'),'generated_position':ledger[key]['generated'].get('position') if ledger[key]['generated'] else None,'scale':r.get('scale'),'is3D':r.get('is3D'),'volume':r.get('volume'),'maxDistance':r.get('maxDistance'),'minDistance':r.get('minDistance'),'disposition':ledger[key]['disposition']} for key,r in originals.items() if r['class'] in ('SFXEmitter','SFXSpace')],'repeat_identical':repeat_result,'elapsed_seconds':round(time.monotonic()-start,3),'limitations':['Static source preservation is not native placement/contact/material/forest/terrain acceptance.','571 translated omitted-position TSStatic records require native witness and counterpart assertions before stage acceptance.','Terrain namespace changes are identity-tail-only but native multi-block material/contact semantics remain unverified; original Akagi material winner remains Unknown.','Core terrain/forest helpers select first manager; one Forest is emitted and terrain requires explicit per-stage consumers.','Large background/effects geometry overlaps the technical core-stage gap; retained conditional AABBs are not native culling/precision proof.','Sound spatial fields are retained metadata; no measured attenuation/audible-playback or acoustical-volume bounds are inferred.','No native stage test, source edit, profile change or staging performed by reviewer.']}
    target=OUT/('results_'+build.name+'.local.json')
    if target.exists():
        prior=OUT/('results_'+build.name+'_'+sha(target)[:12]+'.local.json')
        if not prior.exists():prior.write_bytes(target.read_bytes())
    target.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k not in ('checks','source_local_sound_scopes')},indent=2,ensure_ascii=False))
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('build',type=Path);parser.add_argument('--repeat',type=Path);args=parser.parse_args();result=review(args.build,args.repeat)
    if result['failures']:raise SystemExit(1)
