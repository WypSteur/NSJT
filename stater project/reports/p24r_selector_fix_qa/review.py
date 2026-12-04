"""Independent exact-payload QA for selector-only correction; no staging/launch."""
import collections
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import p24r_selector_fix as fix
from p21_runtime import load,check_retention
from p21_0405_runtime import check_engine_records
from p21b_runtime import assert_protected
from p2_runtime import protected_snapshot
from p24r_reference_runtime import source_check

out=Path(__file__).parent
old=fix.ORIGIN;new=ROOT/'build/p24r_akina/release03';repeat=ROOT/'build/p24r_akina/release04'
checks={}
def check(name,condition):
    checks[name]=bool(condition)
    if not condition:raise RuntimeError(name)
def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def tree(path):return {p.relative_to(path).as_posix():sha(p) for p in path.rglob('*') if p.is_file()}

check('frozen_original_zip_pin',sha(old/'not_so_japan_toge.zip')==fix.ORIGIN_PACKAGE_SHA)
check('frozen_original_manifest_pin',sha(old/'manifest.json')==fix.ORIGIN_MANIFEST_SHA)
check('failed_selector_log_pin',sha(fix.FAILED_LOG)==fix.FAILED_LOG_SHA)
for path,pin in fix.ENGINE.items():check('installed_'+Path(path).stem+'_pin',sha(fix.INSTALL/path)==pin)
changed=[];source_counts=collections.Counter();info_path=fix.BASE+'info.json'
with zipfile.ZipFile(old/'not_so_japan_toge.zip') as a,zipfile.ZipFile(new/'not_so_japan_toge.zip') as b:
    check('same_exact1104_member_set',len(a.namelist())==len(b.namelist())==1104 and set(a.namelist())==set(b.namelist()))
    check('no_duplicate_zip_members',len(set(b.namelist()))==len(b.namelist()))
    for path in a.namelist():
        original=a.read(path);revised=b.read(path)
        if original!=revised:changed.append(path)
        check('manifest_tree_payload_'+path,(new/'runtime_tree'/path).read_bytes()==revised)
        if path.endswith('.dae'):source_counts['DAE']+=1
        if path.endswith('items.level.json'):
            for line in revised.decode('utf-8-sig').splitlines():
                if line.strip():
                    record=json.loads(line);source_counts['scene']+=1
                    if record.get('class')=='TSStatic':source_counts['TSStatic']+=1
        if path.endswith('.forest4.json'):
            source_counts['forest_types']+=1
            for line in revised.decode('utf-8-sig').splitlines():
                if line.strip():json.loads(line);source_counts['forest_placements']+=1
    check('only_info_json_payload_changed',changed==[info_path])
    source_info=json.loads(a.read(info_path));revised_info=json.loads(b.read(info_path));restore=copy.deepcopy(revised_info)
    fields=[]
    for key in ('previews',):
        for index,value in enumerate(source_info[key]):fields.append((key,index))
    fields += [('spawnPoints',i,'preview') for i in range(len(source_info['spawnPoints']))]
    fields += [('minimap',i,'file') for i in range(len(source_info['minimap']))]
    for keys in fields:
        src=source_info;dst=revised_info;undo=restore
        for key in keys[:-1]:src=src[key];dst=dst[key];undo=undo[key]
        src=src[keys[-1]];dst=dst[keys[-1]]
        check('same_existing_image_'+str(keys),src=='/'+fix.BASE+dst and fix.BASE+dst in b.namelist() and not dst.startswith('/') and '..' not in dst.split('/'))
        undo[keys[-1]]=src
    check('exactly7_authorized_image_values_changed',len(fields)==7 and restore==source_info)
    check('default_spawn_and_spawn_ids_unchanged',revised_info['defaultSpawnPointName']==source_info['defaultSpawnPointName'] and [x['objectname'] for x in revised_info['spawnPoints']]==[x['objectname'] for x in source_info['spawnPoints']])
    check('no_fabricated_default_preview',fix.BASE+'_preview.png' not in b.namelist())
    check('all_required_native_validation_paths_exist',fix.selector_resolution(revised_info,set(b.namelist()))['validation_would_pass'])
check('complete_source_geometry_counts',dict(source_counts)=={'DAE':744,'scene':1047,'TSStatic':1008,'forest_types':20,'forest_placements':44024})
check('registry_identical',sha(old/'registry.json')==sha(new/'registry.json'))
check('source_metadata_identical',tree(old/'source_metadata')==tree(new/'source_metadata'))
check('release03_release04_entire_trees_identical',tree(new)==tree(repeat))
manifest=load(new/'manifest.json')
check('revised_zip_pin_matches_manifest',sha(new/'not_so_japan_toge.zip')==manifest['runtime_package']['sha256'])
plan=load(ROOT/'reports/p24r_candidate_runtime02/plan.local.json')
check('failed_profile_keeps_original_package',sha(Path(plan['package']['destination']))==fix.ORIGIN_PACKAGE_SHA)
check('failed_profile_log_unchanged',sha(Path(plan['effective_userpath'])/'beamng.log')==fix.FAILED_LOG_SHA)
check_retention(plan['retention']);checks['historical_retention_unchanged']=True
check_retention(plan['toolchain']);check_engine_records(plan['engine_code']);checks['previous_tools_engine_unchanged']=True
check('all13_originals_unchanged',source_check(plan['source_archives'])==13)
session=Path(plan['sessions']['Candidate']);discovery=load(session/'discovery_after.local.json')
assert_protected(load(session/'protected_after.local.json'),protected_snapshot(discovery),plan['allowed_identical_byte_ini']);checks['all66_protected_files_unchanged']=True
check('all_consumed_candidate_gates_stay_closed',not any(plan['authorization'].values()) and not any(plan['launch_budget'].values()))
run=subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-p','test_p24r_selector_fix.py','-v'],cwd=ROOT,capture_output=True,text=True)
(out/'tests.txt').write_text(run.stdout+run.stderr,encoding='utf-8');check('seven_actual_source_selector_tests_pass',run.returncode==0 and 'Ran 7 tests' in run.stderr)
result={
 'verdict':'Passed bounded static UI correction QA; native selection and complete-stage loading remain Unknown',
 'checks_passed':sum(checks.values()),'checks_total':len(checks),'summary_checks':{k:v for k,v in checks.items() if not k.startswith('manifest_tree_payload_')},
 'unchanged_runtime_payload_count':1103,'runtime_payload_count':1104,'changed_runtime_payloads':changed,
 'source_counts_verified':dict(source_counts),'authorized_info_image_value_edits':7,
 'new_package':manifest['runtime_package'],'whole_release_repeat_identical':True,
 'reviewed_code_sha256':{'tools/p24r_selector_fix.py':sha(ROOT/'tools/p24r_selector_fix.py'),'tests/test_p24r_selector_fix.py':sha(ROOT/'tests/test_p24r_selector_fix.py')},
 'tests_exit_code':run.returncode,
 'limitations':[
  'Installed Lua/path model and exact payload preservation checks are static evidence, not native UI execution or stage acceptance.',
  'No original geometry, scenes, forests, materials, terrain, images, source metadata or canonical registry changed; all1103 non-info runtime payloads are byte-identical.',
  'Failed session/profile retains original package/log; its launch budgets remain consumed. No retry or new runtime authorization granted.',
  'No source/profile/plan/installation edit, staging or game launch performed by this reviewer.'
 ]
}
(out/'review.local.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print(json.dumps(result,indent=2,ensure_ascii=False))
