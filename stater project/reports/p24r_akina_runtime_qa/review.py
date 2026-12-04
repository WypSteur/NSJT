"""Independent read-only native evidence review; no gameplay inference or retry."""
import collections
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import p24r_selector_runtime as runtime
from p21_runtime import load,check_retention
from p21_0405_runtime import check_engine_records,validate_discovery
from p21b_runtime import assert_protected
from p2_runtime import protected_snapshot

plan=load(runtime.PLAN);session=Path(plan['sessions']['Candidate']);current=Path(plan['effective_userpath']);checks={}
def check(name,condition):
    checks[name]=bool(condition)
    if not condition:raise RuntimeError(name)

closure=load(session/'closure.local.json');exit_record=load(session/'exit.local.json');integrity=load(session/'integrity_closure.local.json')
check('clean_native_closure_exit0',closure['ExitCode']==exit_record['ExitCode']==0 and closure['Launched'] is True and closure['Staged'] is True and closure['Failure'] is None and closure['CollectionErrors']==[] and closure['TestFailures']==[])
check('clean_integrity_and_test_collection',integrity['errors']==[] and integrity['test_failures']==[] and integrity['sources']==13 and integrity['retention'] is True and integrity['engine'] is True and integrity['toolchain'] is True)
raw=(session/'runtime/beamng.log').read_bytes();log=raw.decode('utf-8-sig',errors='replace');log_sha=hashlib.sha256(raw).hexdigest();manifest=load(session/'runtime/evidence_manifest.json')['files'][0]
check('frozen_log_hash',manifest['sha256']==log_sha and manifest['size_bytes']==len(raw) and manifest['source_stable_during_copy'] and manifest['source_hash_matches_copy'])
check('current_log_matches_frozen',runtime.sha(current/'beamng.log')==log_sha)
check('exact_akina02_isolation',('Virtual Filesystem: user path: '+str(current)+'\\ (Command line argument (-userpath))') in log and str(current)==str(Path.home()/'BeamNG_P24R/akina02/current'))
check('version_renderer_suppression',all(x in log for x in ['v 0.40.5.0 - x64 - build 302427','d3d12 render initialized','Steam not in use','SaveData cloud sync status: inactive','Command listener disabled']))
missions=runtime.classify_mission_load(log)
check('canonical_mission_loaded_exactly_once',missions['canonical_mission_loaded_once'] and not missions['wrong_levels'])
mods=current/'mods';active=[p for p in mods.glob('*.zip')]
check('only_generated_package_active',len(active)==1 and active[0]==Path(plan['package']['destination']) and runtime.sha(active[0])==plan['package']['sha256']=='a8402b7912d5ec2693232860a190185865837bb1c38ff1f95a447fe6f8452130')
runtime.verify_package(plan);checks['source_and_staged_package_pinned']=True
check('pinned_logger_source_staged',runtime.sha(Path(plan['logger']['path']))==runtime.sha(Path(plan['logger']['destination']))==plan['logger']['sha256'])
check('one_active_mod_database',set(load(mods/'db.json')['mods'])=={'not_so_japan_toge'})
runtime.verify_preparation_scope(plan);checks['five_frozen_prep_records_match']=len(plan['preparation_records'])==5
check('all13_original_archives_unchanged',runtime.source_check(plan['source_archives'])==13)
check_engine_records(plan['engine_code']);checks['engine28_unchanged']=len(plan['engine_code'])==28
check_retention(plan['toolchain']);checks['toolchain61_unchanged']=len(plan['toolchain'])==61
check_retention(plan['retention']);checks['retention12810_unchanged']=len(plan['retention'])==12810
discovery=load(session/'discovery_after.local.json');validate_discovery(discovery)
before=load(session/'protected_before.local.json');after=load(session/'protected_after.local.json')
assert_protected(load(plan['reviews']['Bootstrap']['protected_snapshot']),before,plan['allowed_identical_byte_ini'])
assert_protected(before,after,plan['allowed_identical_byte_ini'])
assert_protected(after,protected_snapshot(discovery),plan['allowed_identical_byte_ini']);checks['protected66_bootstrap_before_after_current_match']=len(after['files'])==66
check('both_launch_gates_consumed',not any(plan['authorization'].values()) and not any(plan['launch_budget'].values()))
observations=load(session/'candidate_observation.local.json')
check('one_complete_readonly_capture',len(observations)==1 and integrity['candidate_capture_records']==1 and integrity['candidate_capture_complete'] is True)
obs=observations[0]
check('capture_correct_mission_and_scope',obs['mission']=='/levels/not_so_japan_toge/main.level.json' and obs['observationOnly'] is True and obs['terrainContactVerified'] is False and obs['forestPlacementCountVerified'] is False)
reference=load(ROOT/'reports/p24r_reference_review/observation.local.json')
resolution=load(runtime.BUILD/'manifests/p24r_resolution.json')
scene=load(runtime.BUILD/'manifests/scene.json')
check('terrain_geometry_parameters_match_original_native',obs['terrain']['squareSize']==reference['terrain']['squareSize']==14 and obs['terrain']['maxHeight']==reference['terrain']['maxHeight']=='0' and obs['terrain']['materialCount']==reference['terrain']['materialCount']==1)
check('terrain_mapped_identity_matches_scene',obs['terrain']['name']==scene['source_name_to_generated']['theTerrain'])
check('terrain_pointer_available_both_access_paths',len(obs['selectedMaterials'])==len(obs['materialsVector'])==1 and obs['selectedMaterials'][0]['nativeZeroBasedIndex']==0 and obs['materialsVector'][0]['luaOneBasedIndex']==1 and obs['selectedMaterials'][0]['material']['id']==obs['materialsVector'][0]['material']['id']==18288)
material=obs['selectedMaterials'][0]['material'];original_material=reference['selectedMaterials'][0]['material'];generated=resolution['terrain']['active']['generated']
identity_fields={'id','name','fileName','diffuseMap'}
check('terrain_all_other_native_material_fields_match_source',{k:v for k,v in material.items() if k not in identity_fields}=={k:v for k,v in original_material.items() if k not in identity_fields})
check('terrain_material_canonical_name_and_fields',material['name']==generated['name'] and material['internalName']==material['groundmodelName']=='ASPHALT' and material['diffuseMap']==generated['diffuseMap'] and material['fileName']=='/levels/not_so_japan_toge/art/terrain/main.materials.json')
with zipfile.ZipFile(plan['package']['path']) as package,zipfile.ZipFile(runtime.SOURCE) as source:
    check('terrain_dds_payload_source_identical',package.read(material['diffuseMap'].lstrip('/'))==source.read(original_material['diffuseMap'].lstrip('/')))
    check('terrain_binary_source_identical',package.read(obs['terrain']['terrainFile'].lstrip('/'))==source.read(reference['terrain']['terrainFile'].lstrip('/')))
    forest_data=json.loads(package.read('levels/not_so_japan_toge/art/forest/managedItemData.json'))
    native_forest=obs['forestTypes']
    check('forest_20_native_types_exact_generated_set',len(native_forest)==len(forest_data)==20 and {row['name'] for row in native_forest}==set(forest_data))
    check('forest_native_found_and_shape_binding_fields',all(row['found'] is True and row['className']=='forestItemData' and row['internalName']==row['name'] and row['shapeFile']==forest_data[row['name']]['shapeFile'] and row['shapeFile'].lstrip('/') in package.namelist() for row in native_forest))
    scene_shape_paths=set()
    for member in package.namelist():
        if member.endswith('items.level.json'):
            for line in package.read(member).decode('utf-8-sig').splitlines():
                if line.strip():
                    obj=json.loads(line)
                    if obj.get('class')=='TSStatic':scene_shape_paths.add(obj['shapeName'])
    forest_shape_paths={row['shapeFile'] for row in forest_data.values()}
    consumer_meshes={Path(path).name for path in scene_shape_paths|forest_shape_paths}
    imported_meshes=set(re.findall(r'Importing COLLADA: ([^\s]+\.dae)',log))
    package_meshes={Path(path).name for path in package.namelist() if path.endswith('.dae')}
    missing_consumer_import_records=sorted(consumer_meshes-imported_meshes)
    unreferenced_not_imported=sorted(package_meshes-imported_meshes)
    check('every_scene_forest_consumer_shape_has_native_import_record',not missing_consumer_import_records)
    check('native_import_names_all_packaged',imported_meshes<=package_meshes)
check('one_expected_forest_manager',obs['forestManagerClassCount']==1 and obs['forestManager']['found'] is True and obs['forestManager']['className']=='Forest' and obs['forestManager']['name']==scene['source_name_to_generated']['theForest'])
spawns={row['generated']['name']:row['generated'] for row in scene['spawn_records']}
check('two_native_original_spawn_names',len(obs['spawns'])==2 and {row['name'] for row in obs['spawns']}==set(spawns) and all(row['found'] is True and row['className']=='SpawnSphere' for row in obs['spawns']))
check('spawn_position_display_matches_static',all(all(math.isclose(float(actual),expected,rel_tol=0,abs_tol=0.0002) for actual,expected in zip(row['position'].split(),spawns[row['name']]['position'])) for row in obs['spawns']))
world_records=[]
for line in log.splitlines():
    if '|GELua.nsjtP24World|' in line:
        payload=line.split('| ',1)[-1]
        if payload.startswith('{'):world_records.append(json.loads(payload))
check('one_project_world_record',len(world_records)==1 and world_records[0]['loaded'] is True and world_records[0]['level']=='not_so_japan_toge' and world_records[0]['stage']=='akina' and world_records[0]['mutationsEnabled'] is False)
world=world_records[0]
check('all39_controller_mapped_object_lookups_found',len(world['objects'])==len(scene['source_name_to_generated'])==39 and all(row['found'] is True and row['generatedName']==scene['source_name_to_generated'][key] for key,row in world['objects'].items()))
assets=load(runtime.BUILD/'manifests/assets.json');expected_materials={row['source_name']:row['generated']['name'] for row in assets['materials'] if row.get('generated',{}).get('class','').lower()=='material'}
check('all75_source_material_names_registered',set(world['materials'])==set(expected_materials) and len(expected_materials)==75 and all(row['found'] is True and row['generatedName']==expected_materials[key] for key,row in world['materials'].items()))
screenshots=load(session/'screenshots.local.json')
check('screenshot_copies_hash_match',all(runtime.sha(Path(row['source']))==runtime.sha(Path(row['copy']))==row['sha256'] for row in screenshots))
severities=collections.Counter(re.findall(r'^\s*[0-9.]+\|([DIWEA])\|',log,re.M))
shutdown=float(re.search(r'^\s*([0-9.]+)\|D\|engine::MainLoop::shutdown\| \*\*\* shutdown',log,re.M).group(1))
error_lines=[x for x in log.splitlines() if re.match(r'^\s*[0-9.]+\|E\|',x)]
check('all_error_severity_entries_d3d12ma_after_shutdown',all('|E|d3d12ma|' in line and float(line.split('|',1)[0])>=shutdown for line in error_lines))
critical=[x for x in log.splitlines() if re.search(r'NoMesh|xml.*fail|failed.*import|missing.*(?:material|texture)|collision.*(?:error|fail)',x,re.I)]
check('no_matching_nomesh_import_material_collision_error_lines',critical==[])
check('no_previous_selector_image_or_validation_failure',not any(x in log for x in ['request_fail | reason=NOT_FOUND url=levels/not_so_japan_toge/','Spawnpoint validation failed, fetching tile']))
warnings=[x for x in log.splitlines() if re.match(r'^\s*[0-9.]+\|W\|',x)]
loading_time=float(re.search(r'^\s*([0-9.]+)\|I\|GELua.levelLoading\| Level loading:',log,re.M).group(1))
loaded_time=float(re.search(r'^\s*([0-9.]+)\|I\|GELua.levelLoading\| Level loaded:',log,re.M).group(1))
result={
 'verdict':'Native canonical Akina load, selected terrain attachment and bounded registration/integrity checks verified; physical/visual acceptance requires separate observations',
 'checks_passed':sum(checks.values()),'checks_total':len(checks),'checks':checks,
 'log_sha256':log_sha,'log_bytes':len(raw),'severity_counts':dict(severities),'warnings':warnings,
 'canonical_mission_loads':missions,'logged_loading_to_loaded_interval_seconds':round(loaded_time-loading_time,5),
 'terrain_selected_material':material,'terrain_source_equivalent_fields_excluding_id_name_path_refs':True,
 'forest_types_observed_class':'forestItemData','native_forest_type_count':20,'native_forest_manager_count':1,'native_forest_placement_count':'Unknown; logger explicitly does not verify this',
 'collada_import_coverage':{'packaged_meshes':len(package_meshes),'logged_import_mesh_names':len(imported_meshes),'distinct_scene_forest_consumer_shapes':len(consumer_meshes),'missing_consumer_import_records':missing_consumer_import_records,'packaged_without_import_record':unreferenced_not_imported,'interpretation':'All scene/forest mesh references have native importer-start records. Other archive-only meshes need not be instantiated; importer-start records alone do not prove every mesh visually rendered or physically correct.'},
 'spawn_count':2,'spawn_position_display_tolerance_abs_units':0.0002,
 'controller_object_lookups':len(world['objects']),'controller_material_source_name_lookups':len(world['materials']),'controller_distinct_generated_material_names':len({row['generatedName'] for row in world['materials'].values()}),
 'screenshots_hash_verified':len(screenshots),
 'counts':{'sources':len(plan['source_archives']),'engine':len(plan['engine_code']),'tools':len(plan['toolchain']),'retention':len(plan['retention']),'protected':len(after['files']),'frozen_preparation':len(plan['preparation_records'])},
 'limitations':[
  'This QA does not infer driving/support/steering/braking/barrier observations. Human confirmation is handled separately.',
  'Terrain material pointer/fields and identical DDS/.ter bytes do not verify actual terrain tire contact or exact road friction.',
  '20 native forest type registrations and one manager do not prove all44024 placements instantiated or visibly correct.',
  '75 source material name lookups resolve to canonical registrations; this does not prove all per-consumer rendered draw bindings.',
  '39 mapped named-object lookups do not prove all1047 native objects independently inspected. Complete static scene coverage remains separate evidence.',
  'Absence of matching importer/material/collision errors is bounded log evidence, not exhaustive mesh import/physical acceptance.',
  '51 d3d12ma allocation errors occur after shutdown begins; no claim they are harmless or attributable to Akina.',
  'Logged loading-to-loaded interval measures those engine events only, not total launch time, usable-frame latency, FPS, VRAM or road-performance equivalence.',
  'One screenshot was hash-checked; its visual interpretation belongs to coordinator review.',
  'No source/profile/plan/code/installation changes, staging, launch or retry performed by reviewer; both approved gates are consumed.'
 ]
}
(Path(__file__).parent/'review.local.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print(json.dumps(result,indent=2,ensure_ascii=False))
