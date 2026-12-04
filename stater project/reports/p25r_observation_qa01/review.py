"""Independent closed P25R Observation review; no writes outside this folder."""
from pathlib import Path
import collections
import hashlib
import json
import re
import sys
import zipfile
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tools'))
from p2_runtime import protected_snapshot
from p21b_runtime import assert_protected

def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    output=OUT/'review.local.json'
    if output.exists():raise RuntimeError('Preserve previous independent review')
    planpath=ROOT/'reports/p25r_runtime01/plan.local.json';p=load(planpath)
    s=Path(p['sessions']['Observation']);current=Path(p['effective_userpath'])
    c=load(s/'closure.local.json');exitrec=load(s/'exit.local.json');integrity=load(s/'integrity_closure.local.json')
    obs=load(s/'observations.local.json');logpath=s/'runtime/beamng.log';text=logpath.read_text(encoding='utf-8',errors='replace')
    frozen={str(f):sha(f) for f in [planpath,logpath,s/'closure.local.json',s/'observations.local.json']}
    checks={}
    def check(k,v):
        checks[k]=bool(v)
        if not v:raise RuntimeError(k)
    check('native_exit0_no_wrapper_or_collection_exception',exitrec['ExitCode']==c['ExitCode']==0 and c['Launched'] is True and c['Staged'] is True and c['Failure'] is None and c['CollectionErrors']==[])
    expectedfail=['Diagnostic assertions/capture incomplete','Unexpected diagnostic sequence']
    check('exact_two_protocol_failures_preserved',c['TestFailures']==integrity['test_failures']==expectedfail)
    check('no_further_start_both_gates_consumed',p['authorization']=={'Bootstrap':False,'Observation':False} and p['launch_budget']=={'Bootstrap':0,'Observation':0} and c['FurtherStartAuthorized'] is False)
    check('correct_native_isolation0405_D3D12',('Virtual Filesystem: user path: '+str(current)+'\\ (Command line argument (-userpath))') in text and 'v 0.40.5.0 - x64 - build 302427' in text and 'd3d12 render initialized' in text)
    check('SteamCloud_listener_telemetry_suppressed',all(t in text for t in ['Steam not in use','SaveData cloud sync status: inactive','Command listener disabled','Telemetry disabled due to -notelemetry argument']))
    launch=load(s/'launch.local.json')
    check('native_executable_args_Bin64_exact',launch['Executable']==p['executable'] and launch['Args']==p['argv'] and launch['WorkingDirectory']==p['cwd'])
    loading=re.findall(r"Level loading: '([^']+)'",text);loaded=re.findall(r'Level loaded: ([^\s]+)',text)
    check('exact_one_authored_mission_loaded',loading==['/levels/not_so_japan_toge/'] and loaded==['/levels/not_so_japan_toge/main.level.json'])
    logged=[json.loads(line.split('P25R_OBSERVATION|',1)[1]) for line in text.splitlines() if 'P25R_OBSERVATION|' in line]
    check('collected_observation_exact_full_native_json',obs==logged)
    check('only_precheck_logged_no_stop_or_final',[o['label'] for o in obs]==['precheck'] and text.count('P25R_PRECHECK_PASSED')==1 and 'P25R_CAPTURE_COMPLETE' not in text and 'P25R_STOP|' not in text)
    o=obs[0];contracts=load(ROOT/'reports/p25r_preparation01/visual_contracts.local.json')
    check('precheck_scene_owners_cloudgroup_and11candidates',o['mission']=='/levels/not_so_japan_toge/main.level.json' and o['forestCount']==1 and o['terrainCount']==2 and o['cloudGroupFound'] is True and len(o['candidates'])==11 and set(o['candidates'])==set(contracts['candidates']) and all(r['found'] for r in o['candidates'].values()))
    check('precheck_is_normal_orbit_not_map_observation',o['bigMapActive'] is False and o['bigMapOrtho'] is False and o['camera']['activeName']=='orbit')
    check('no_Nomesh_XML_shape_import_failure',not re.search(r'NoMesh|unable to load shape|failed.*(?:COLLADA|XML)',text,re.I))
    cloud='p25_akagi_c311f6c0187efd790aa4'
    check('no_missing_child_or_scene_deserialize_diagnostic',not re.search(r'Unable to deserialize file .*items\.level\.json',text,re.I))
    build=ROOT/'build/p25r_combined/release01';tree=build/'engineering_tree'
    scene=[]
    for f in tree.rglob('items.level.json'):
        scene.extend(json.loads(l) for l in f.read_text().splitlines() if l.strip())
    forest=load(tree/'levels/not_so_japan_toge/art/forest/managedItemData.json')
    shapes={r['shapeName'].rsplit('/',1)[-1] for r in scene if r['class']=='TSStatic'}|{r['shapeFile'].rsplit('/',1)[-1] for r in forest.values()}
    imports=set(re.findall(r'Importing COLLADA: ([^ ]+) ',text))
    check('all1328_active_canonical_shapes_have_import_start',len(shapes)==1328 and shapes==imports)
    check('only_generated_package_active_no_source_ZIPs',{f.name for f in (current/'mods').iterdir()}=={'db.json','not_so_japan_toge.zip'} and sha(p['package']['destination'])==p['package']['sha256']=='af2d3ce8992a2ffcb6f0a77af75b6f8c5fb238be5dc310ba27d8106c334e1e9d')
    check('source_staged_package_and_helper_exact_pins',sha(p['package']['path'])==p['package']['sha256'] and sha(p['logger']['path'])==sha(p['logger']['destination'])==p['logger']['sha256']=='d5bff399b51394d923289783e98927dc48701872d48a4aeb3b9adf35bbb2f05b')
    check('current_log_identical_closed_session',sha(logpath)==sha(current/'beamng.log'))
    scope={}
    for key,count in [('source_archives',13),('engine_code',39),('retention',17774),('toolchain',21),('preparation_records',7)]:
        rows=p[key];check(key+'_exact_count',len(rows)==count)
        for row in rows:
            if 'archive' in row:
                with zipfile.ZipFile(row['archive']) as z:payload=z.read(row['member'])
                if hashlib.sha256(payload).hexdigest()!=row['sha256'] or len(payload)!=row['bytes']:raise RuntimeError(key+' member mismatch')
            else:
                f=Path(row['path'])
                if sha(f)!=row['sha256']:raise RuntimeError(key+' hash mismatch '+str(f))
                size=row.get('size_bytes',row.get('bytes'))
                if size is not None and f.stat().st_size!=size:raise RuntimeError(key+' size mismatch '+str(f))
                if 'mtime_ns' in row and f.stat().st_mtime_ns!=row['mtime_ns']:raise RuntimeError(key+' timestamp mismatch '+str(f))
        check(key+'_actual_frozen_pins_unchanged',True);scope[key]=count
    discovery=load(s/'discovery_after.local.json')
    protected=[load(p['preparation_protected_snapshot']),load(Path(p['sessions']['Bootstrap'])/'protected_after.local.json'),load(s/'protected_before.local.json'),load(s/'protected_after.local.json'),protected_snapshot(discovery)]
    for first,second in zip(protected,protected[1:]):assert_protected(first,second,p['allowed_identical_byte_ini'])
    check('protected66_preparation_bootstrap_before_after_current',all(len(x['files'])==66 for x in protected))
    check('closed_native_discovery_normal_profile_distinct',discovery['running_beamng_processes']==[] and discovery['registry_userpath_override'] is None and Path(discovery['normal_profile']).resolve()!=current.resolve())
    errors=[l for l in text.splitlines() if '|E|' in l];warnings=[l for l in text.splitlines() if '|W|' in l]
    shutdown=float(next(l.split('|')[0] for l in text.splitlines() if '*** shutdown ***' in l))
    check('all262_error_records_after_shutdown_d3d12ma',len(errors)==262 and all('|d3d12ma|' in l and float(l.split('|')[0])>shutdown for l in errors))
    memory=load(s/'process_memory.local.json')
    check('process_sampler_summary_matches_actualsamples',memory['SampleCount']==len(memory['Samples']) and memory['MaxWorkingSetBytes']==max(r['WorkingSetBytes'] for r in memory['Samples']) and memory['MaxPrivateMemoryBytes']==max(r['PrivateMemoryBytes'] for r in memory['Samples']))
    check('no_profile_screenshots_collected',load(s/'screenshots.local.json')==[])
    check('review_preserved_completed_plan_log_closure_observations',all(sha(f)==v for f,v in frozen.items()))
    allocations=[int(re.search(r'Size: (\d+)',l).group(1)) for l in errors if 'UNFREED ALLOCATION;' in l]
    result={'status':'Independent review complete; loading/packaging/integrity verified, requested visual diagnostic protocol incomplete','checks':checks,'passed':sum(checks.values()),'total':len(checks),'failures':[],'scope_verified_actual':scope,'log_sha256':sha(logpath),'log_bytes':logpath.stat().st_size,'exit_code':0,'verdicts':{'native_loading':'Passed within observed one-session scope','empty_cloudgroup_packaging':'Passed for absence of previous error plus successful scene load and native group lookup','source_package_protected_integrity':'Passed','diagnostic_sequence':'Failed / incomplete: Precheck only, no labelled map/3D captures or final marker','circle_identity':'Unknown from native log; user screenshot review must be separate','full_visual_acceptance':'Unknown; no full source-equivalent acceptance'},'observation_labels':[x['label'] for x in obs],'precheck':o,'runtime_markers':{'precheck':text.count('P25R_PRECHECK_PASSED'),'final':text.count('P25R_CAPTURE_COMPLETE'),'stop':text.count('P25R_STOP|')},'native_load_seconds':float(re.search(r'Level loaded in ([0-9.]+)s',text).group(1)),'process_memory':{k:v for k,v in memory.items() if k!='Samples'},'diagnostics':{'errors':len(errors),'error_categories':dict(collections.Counter(l.split('|')[2] for l in errors)),'warnings':len(warnings),'warning_categories':dict(collections.Counter(l.split('|')[2] for l in warnings)),'logged_shutdown_allocation_size_sum_bytes':sum(allocations),'allocation_size_histogram':dict(collections.Counter(allocations)),'non_shutdown_errors':[]},'screenshots_collected_from_profile':[],'limits':['Precheck getters were captured in normal orbit mode. No labelled map/close/3D view pose, map fog/visibleDistance or final getter state is available.','Zero screenshots in isolated collection does not negate user-supplied external clipboard images; those require separate provenance/visual review.','All1328 import-start identities plus scene loading do not inspect every LOD, collision triangle or consumer rendering binding.','No new driving/contact, numerical friction, full forest instance enumeration, terrain-contact or optional source behavior acceptance.','FPS/CPU/GPU/adapter fields are one console-time snapshot, not sustained performance or per-map VRAM. Shutdown size totals are logged records, not proof of a leak.','Both starts consumed; no restart/retry, staging, code change or source/protected-profile mutation performed by this reviewer.']}
    output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:result[k] for k in ['status','passed','total','log_sha256','log_bytes','native_load_seconds','diagnostics']},indent=2))
if __name__=='__main__':main()
