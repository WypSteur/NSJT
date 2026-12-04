"""Independent completed P25 Candidate review. Read-only outside this folder."""
import collections
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).parent
sys.path.insert(0,str(ROOT/'tools'))
from p2_runtime import protected_snapshot
from p21b_runtime import assert_protected

def load(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def rows(path):return [json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]

planpath=ROOT/'reports/p25_runtime02/plan.local.json';plan=load(planpath)
session=Path(plan['sessions']['Candidate']);current=Path(plan['effective_userpath'])
build=ROOT/'build/p25_combined/release03';tree=build/'engineering_tree'
logpath=session/'runtime/beamng.log';text=logpath.read_text(encoding='utf-8',errors='replace')
closure=load(session/'closure.local.json');exitrec=load(session/'exit.local.json')
observations=load(session/'observations.local.json')
contract=load(ROOT/'reports/p25_preparation02/diagnostic_contracts.local.json')
frozen={str(p):sha(p) for p in [planpath,logpath,session/'closure.local.json',session/'observations.local.json',build/'manifest.json']}
checks={}
def check(name,value):
    checks[name]=bool(value)
    if not value:raise AssertionError(name)

check('clean_native_and_wrapper_exit',closure['ExitCode']==exitrec['ExitCode']==0 and closure['Launched'] is True and closure['Staged'] is True and closure['Failure'] is None and closure['CollectionErrors']==[] and closure['TestFailures']==[])
check('both_gates_consumed_no_automatic_further_start',plan['launch_budget']=={'Bootstrap':0,'Candidate':0} and plan['authorization']=={'Bootstrap':False,'Candidate':False} and closure['FurtherStartAuthorized'] is False)
check('correct_native_context_0405_d3d12',('Virtual Filesystem: user path: '+str(current)+'\\ (Command line argument (-userpath))') in text and 'v 0.40.5.0 - x64 - build 302427' in text and 'd3d12 render initialized' in text)
check('suppression_steam_cloud_telemetry_context',all(s in text for s in ['Steam not in use','SaveData cloud sync status: inactive','Command listener disabled','Telemetry disabled due to -notelemetry argument']))
loadlines=[l for l in text.splitlines() if 'Level loading:' in l or 'Level loaded:' in l]
check('one_canonical_mission_only',len(loadlines)==2 and all('/levels/not_so_japan_toge/' in l for l in loadlines))
check('completed_single_precheck_and_final_no_stop',[o['kind'] for o in observations]==['Precheck','Final'] and text.count('P25_PRECHECK_PASSED')==1 and text.count('P25_CAPTURE_COMPLETE')==1 and 'P25_STOP|' not in text)
logged=[json.loads(l.split('P25_OBSERVATION|',1)[1]) for l in text.splitlines() if 'P25_OBSERVATION|' in l]
check('collected_observations_exact_native_log',logged==observations)
scene=[r for p in tree.rglob('items.level.json') for r in rows(p)]
forest=load(tree/'levels/not_so_japan_toge/art/forest/managedItemData.json')
defs={k:v for p in tree.rglob('*.materials.json') for k,v in load(p).items()}
position_differences={}
for o in observations:
    check(o['kind']+'_native_scene_and_owners',o['mission']=='/levels/not_so_japan_toge/main.level.json' and not o['missingSceneNames'] and o['terrainClassCount']==2 and o['forestClassCount']==1)
    check(o['kind']+'_all_35_forest_type_shapes',set(o['forestTypes'])==set(contract['forestTypes']) and all(v['className']=='forestItemData' and v['shapeFile']==contract['forestTypes'][k] for k,v in o['forestTypes'].items()))
    check(o['kind']+'_all_144_named_resource_registrations',len(o['materials'])==144 and set(o['materials'])==set(contract['materialNames']) and all(o['materials'].values()))
    check(o['kind']+'_native_material_mapto_and_ground_fields_match_definitions',all(v['mapTo']==defs[k].get('mapTo','') and v['groundType']==defs[k].get('groundType','') for k,v in o['materials'].items() if v['className']=='material'))
    for name,e in contract['terrains'].items():
        t=o['terrains'][name];m=t['selected']
        check(o['kind']+'_terrain_attachment_'+name,t['found'] and t['materialCount']==1 and t['terrainFile']==e['file'] and t['materialName']==e['internalName'] and m['name']==e['material'] and m['internalName']==e['internalName'] and m['diffuseMap']==e['diffuseMap'] and m['groundmodelName']=='ASPHALT' and t['squareSize']==14 and t['maxHeight']=='0')
    check(o['kind']+'_exact_omitted_origin_witness',o['positions']['p25_omitted_position_witness']==[0,0,0])
    deltas={k:[v[i]-contract['positions'][k][i] for i in range(3)] for k,v in o['positions'].items()}
    check(o['kind']+'_translated_counterpart_and_explicit_sample_2mm',all(abs(d)<=0.002 for ds in deltas.values() for d in ds))
    position_differences[o['kind']]=deltas
    check(o['kind']+'_all_four_original_spawns_registered',set(o['spawns'])==set(contract['allSpawns']) and all(isinstance(v,list) and len(v)==3 for v in o['spawns'].values()))
final=observations[-1]
check('actual_one_whitelisted_akagi_placement',final['diagnosticPlacements']=={'akagi_default':True} and text.count('P25_PLACEMENT_REQUEST|')==1)
check('final_stock_vivace_configuration_observed',final['vehicle']['jbeam']=='vivace' and final['vehicle']['partConfig']=='vehicles/vivace/ardente_S_410Q_DCT.pc')
shapes={r['shapeName'].rsplit('/',1)[-1] for r in scene if r['class']=='TSStatic'}|{r['shapeFile'].rsplit('/',1)[-1] for r in forest.values()}
imports=set(re.findall(r'Importing COLLADA: ([^ ]+) ',text))
check('all_1328_active_shape_identities_have_native_import_start',shapes==imports and len(shapes)==1328)
check('no_native_nomesh_or_shape_import_failure',not re.search(r'NoMesh|unable to load shape|failed.*(?:COLLADA|XML)',text,re.I))
mods=current/'mods'
check('only_generated_package_active_no_original_archives',{p.name for p in mods.iterdir()}=={'db.json','not_so_japan_toge.zip'} and sha(mods/'not_so_japan_toge.zip')==plan['package']['sha256'])
check('generated_zip_and_helper_source_staged_integrity',sha(plan['package']['path'])==plan['package']['sha256']=='60bcd9ecf0e97fb04d30252eb7cdf37f659c3770752b603bd8240f97c492b912' and sha(plan['logger']['path'])==sha(plan['logger']['destination'])==plan['logger']['sha256'])
check('current_log_identical_closed_session',sha(logpath)==sha(current/'beamng.log'))

scope={}
for key,n in [('source_archives',13),('engine_code',29),('toolchain',28),('retention',13853),('preparation_records',7)]:
    check(key+'_count',len(plan[key])==n)
    for r in plan[key]:
        if 'archive' in r:
            with zipfile.ZipFile(r['archive']) as z:payload=z.read(r['member'])
            if hashlib.sha256(payload).hexdigest()!=r['sha256'] or len(payload)!=r['bytes']:raise AssertionError(key+' archive member changed')
        else:
            p=Path(r['path'])
            if sha(p)!=r['sha256']:raise AssertionError(key+' SHA changed '+str(p))
            if 'mtime_ns' in r and p.stat().st_mtime_ns!=r['mtime_ns']:raise AssertionError(key+' timestamp changed '+str(p))
            size=r.get('size_bytes',r.get('bytes'))
            if size is not None and p.stat().st_size!=size:raise AssertionError(key+' size changed '+str(p))
    check(key+'_actual_pins_preserved',True);scope[key]=n
discovery=load(session/'discovery_after.local.json')
snapshots=[load(plan['preparation_protected_snapshot']),load(Path(plan['sessions']['Bootstrap'])/'protected_after.local.json'),load(session/'protected_before.local.json'),load(session/'protected_after.local.json'),protected_snapshot(discovery)]
for a,b in zip(snapshots,snapshots[1:]):assert_protected(a,b,plan['allowed_identical_byte_ini'])
check('protected_66_prep_bootstrap_before_after_current_match',all(len(s['files'])==66 for s in snapshots))
check('game_no_longer_running',discovery['running_beamng_processes']==[])

# Independently reconstruct the one pre-shutdown scene-file diagnostic.
akagi=load(build/'manifests/akagi_scene.json')
group=next(r for r in akagi['objects'] if r['generated_name']=='p25_akagi_c311f6c0187efd790aa4')
children=[r for r in scene if r.get('__parent')==group['generated_name']]
sourcepath='levels/gameproject_akagi/main/missiongroup/level_objects/cloud/items.level.json'
sourcezip=next(r['path'] for r in plan['source_archives'] if Path(r['path']).name=='gameproject_akagi.zip')
with zipfile.ZipFile(sourcezip) as z:sourcecloud=[json.loads(l) for l in z.read(sourcepath).decode('utf-8-sig').splitlines() if l.strip()]
mapped=[r for r in akagi['objects'] if r['source_member']==sourcepath]
check('empty_cloud_group_exact_source_three_global_owner_dispositions',group['active_record'] and children==[] and len(sourcecloud)==len(mapped)==3 and all(r['class']=='CloudLayer' for r in sourcecloud) and all(not r['active_record'] and r['generated'] is None and r['generated_name'].startswith('p24_akina_') for r in mapped))
check('cloud_owner_targets_present_native_and_scene',all(any(s['name']==r['generated_name'] and s['class']=='CloudLayer' for s in scene) for r in mapped) and all(not o['missingSceneNames'] for o in observations))
cloudmissing=group['output_file'].rsplit('/',1)[0]+'/'+group['generated_name']+'/items.level.json'
check('missing_child_file_is_truly_absent_from_frozen_zip',not (tree/cloudmissing).exists())

errors=[l for l in text.splitlines() if '|E|' in l];warnings=[l for l in text.splitlines() if '|W|' in l]
prior_log=ROOT/'reports/p24r_selector_runtime01/session_candidate01/runtime/beamng.log'
prior_text=prior_log.read_text(encoding='utf-8',errors='replace')
prior_errors=[l for l in prior_text.splitlines() if '|E|' in l]
prior_error_categories=dict(collections.Counter(l.split('|')[2] for l in prior_errors))
sceneerrors=[l for l in errors if '|bng::json::deserializeLineObjectsRecursive|' in l]
check('exact_one_scene_error_is_documented_empty_cloud_child',len(sceneerrors)==1 and cloudmissing in sceneerrors[0] and 'Path not found' in sceneerrors[0])
check('remaining_errors_are_late_d3d12ma_diagnostics',all('|d3d12ma|' in l and float(l.split('|',1)[0])>500 for l in errors if l not in sceneerrors))
memory=load(session/'process_memory.local.json')
check('actual_memory_sample_summary_consistent',memory['SampleCount']==len(memory['Samples'])==496 and memory['MaxWorkingSetBytes']==max(s['WorkingSetBytes'] for s in memory['Samples']) and memory['MaxPrivateMemoryBytes']==max(s['PrivateMemoryBytes'] for s in memory['Samples']))
images=[{'path':str(p),'bytes':p.stat().st_size,'sha256':sha(p)} for folder in [current/'screenshots',session/'runtime'] for p in folder.rglob('*') if p.is_file() and p.suffix.lower() in {'.png','.jpg','.jpeg','.jxl','.webp'}]
check('review_preserved_plan_log_closure_observations_build',frozen=={p:sha(p) for p in frozen})
report={'schema':'nsjt-independent-p25-candidate-qa-1','checks':checks,'passed':sum(checks.values()),'total':len(checks),
 'session':str(session),'log_sha256':sha(logpath),'log_bytes':logpath.stat().st_size,'scope_verified':scope,
 'runtime_resource_class_counts':dict(collections.Counter(v['className'] for v in final['materials'].values())),
 'material_groundType_counts':dict(collections.Counter(v['groundType'] for v in final['materials'].values() if v['className']=='material')),
 'positions_minus_generated_expected_meters':position_differences,'native_import_shape_count':len(imports),
 'placements_observed':final['diagnosticPlacements'],'vehicle_observed':final['vehicle'],
 'native_load_seconds':float(re.search(r'Level loaded in ([0-9.]+)s',text).group(1)),
 'process_memory':{k:v for k,v in memory.items() if k!='Samples'},'screenshots_found':images,
 'diagnostics':{'errors':errors,'warning_count':len(warnings),'warning_categories':dict(collections.Counter(l.split('|')[2] for l in warnings)),'warnings':warnings,
  'empty_cloud_group':{'source_children':3,'active_generated_children':0,'retained_group':group['generated_name'],'missing_child_path':cloudmissing,'disposition':'Confirmed empty-group child-file packaging defect. No evidence of omitted stage geometry; retain actual native error and fix in future version, not this completed package.'},
  'late_d3d12ma':'273 late shutdown diagnostics retained; not assumed harmless, map-specific, or a crash with exit0',
  'prior_akina_comparison':{'log_path':str(prior_log),'log_sha256':sha(prior_log),'error_categories':prior_error_categories,
    'interpretation':'Accepted complete Akina log has51d3d12ma errors. Combined log has273 of the same logger category plus one empty-cloud-file error. Counts alone do not establish allocation leak, stage causality, severity or compatibility regression.'}},
 'human_report_via_coordinator':{'question_scope':'Four basic contact/driving checks on both stages with specified stock car',
  'reply':'RAS, seul défaut que j\'ai vu, c\'est la carte satéllité qui avait "des cercles" de trois tailles differente centré sur leur map respectif, donc 6 cercles, on aurait dit de la végétation.',
  'followup_reply':'pas pu voir voir ça en 3d, que carte',
  'interpretation':'User reported no basic problem in the question scope and six circles in satellite/map view only. No screenshot, measured maneuver results, exhaustive barrier validation or3D landscape defect established. Vegetation/LOD causality remains Unknown.'},
 'verdict':'Native mission load, guarded contracts and integrity verified with one known empty-cloud-group packaging defect; human reported RAS for bounded basic checks and a separate map-view visual issue',
 'limits':['Import start records plus successful native scene lookup do not independently inspect every triangle or LOD at runtime',
  'Native 35 forest type registration does not prove all69,337 placements instantiated or visible',
  'Two terrains attach independently to intended native material objects; terrain tire contact remains Unknown',
  'Native material mapTo/groundType/definition provenance matches generated definitions; complete-stage per-consumer rendered bindings remain unverified',
  'Only akagi_default diagnostic placement observed. Both alternative spawn regions uninspected unless human evidence separately supplied',
  'No screenshots found in inspected isolated or collected screenshot locations; no visual acceptance invented',
  'Human report is overall RAS within the asked basic-check scope; no instrumented maneuver measurements, exhaustive scenery/barrier coverage or all-spawn inspection inferred',
  'Process memory is whole-process approximately1Hz samples; no VRAM, frame-time or stage-specific allocation measurement',
  'No exact friction, full behavior, original Akagi native terrain winner, all-stage compatibility or connector readiness claim']}
(OUT/'review.local.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'passed':report['passed'],'total':report['total'],'log_sha256':report['log_sha256'],'error_count':len(errors),'warnings':len(warnings),'report':str(OUT/'review.local.json')}))
