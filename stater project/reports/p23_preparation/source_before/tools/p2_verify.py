"""Offline verification of P2 preparation and geographic diagnostic evidence.

This tool never creates BeamNG user-data folders, stages mods or launches games.
It checks the preparation-only authorization boundary explicitly.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile
import numpy as np
from p1_geometry import parse_dae,load_scene_records,scene_transform,apply_transform
from p2_runtime import protected_snapshot,compare_protected,sha

ROOT=Path(__file__).resolve().parents[1]


def main():
    os.chdir(ROOT);output=Path('reports/p2');output.mkdir(parents=True,exist_ok=True)
    def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
    checks={};commands=[]
    testcmd=[sys.executable,'-m','unittest','discover','-s','tests','-v']
    suite=subprocess.run(testcmd,capture_output=True,text=True,check=False)
    print(suite.stdout+suite.stderr,flush=True)
    checks['all_unit_tests_pass']=suite.returncode==0
    gcmd=[sys.executable,'tools/p2_geodata.py','verify']
    georun=subprocess.run(gcmd,capture_output=True,text=True,check=False)
    print(georun.stdout+georun.stderr,flush=True)
    commands.append({'command':['python','tools/p2_geodata.py','verify'],'exit_code':georun.returncode,'stdout':georun.stdout,'stderr':georun.stderr})
    checks['offline_geodata_verification_pass']=georun.returncode==0
    geo=read('reports/p2/geodata/study_results.json');gv=read('reports/p2/geodata/verification.json')
    checks['three_distinct_diagnostic_corridors']=gv['candidate_paths_distinct']==3
    checks['hard_grade_probe_honestly_no_path']=geo['feasibility_probe']['status']=='no_path' and geo['feasibility_probe']['max_grade_ratio']==.12
    cache=Path('data/geodata/haruna_sample');manifest=read(cache/'manifest.json')
    checks['bounded_actual_acquisition']=len(manifest['sources'])==5 and sum(s['size'] for s in manifest['sources'])<1_000_000
    checks['geodata_source_hashes_match']=all(sha(cache/s['file'])==s['sha256'] for s in manifest['sources'])
    snapshot=read('data/geodata_manifests/haruna_sample.json')
    checks['versioned_geodata_provenance_matches_raw_manifest']=snapshot['raw_manifest_sha256']==sha(cache/'manifest.json') and snapshot['sources']==manifest['sources']
    discovery=read('reports/p2/runtime/discovery.local.json');plan=read('reports/p2/runtime/launch_plan.local.json')
    checks['installed_version_corroborated']=discovery['installs'][0]['product_version']=='0.40.4.0.296339' and discovery['global_ini_values']['version']=='0.40.4.0'
    checks['executable_unchanged_since_discovery']=all(sha(i['executable'])==i['executable_sha256'] for i in discovery['installs'])
    runtime_result={}
    if plan['authorization_received']:
        authorization=read('reports/p2/runtime/authorization.local.json')
        runtime_result=read('reports/p2/runtime/runtime_result.local.json')
        checks['runtime_authorization_boundary_preserved']=authorization['approval_text']=='Approve isolated runtime baseline' and runtime_result['authorization_received'] is True
        checks['runtime_bootstrap_issue_reported_without_map_claim']=runtime_result['map_loaded'] is False and runtime_result['runtime_contact_verified'] is False and runtime_result['stage_checks']=={'akina':'Not run','akagi':'Not run'}
        if runtime_result.get('revised_authorization_received'):
            retry=read('reports/p2/runtime/runtime_retry_plan.local.json')
            evidence=read('reports/p2/runtime/retry_result.local.json')
            checks['revised_runtime_flags_explicitly_authorized']=retry['authorization_received'] is True and retry['authorization_text']=='Approve revised isolated baseline' and all(
                '-windowed' not in s['bootstrap_argv'] and '-gfx' not in s['bootstrap_argv'] for s in retry['stages'])
            checks['revised_failure_record_matches_exit_and_stale_log']=evidence['attached_retry']['exit_code']==50331652 and runtime_result['game_launch_attempts']==3 and evidence['no_fresh_runtime_log'] is True and evidence['existing_log_sha256']==sha('reports/p2/runtime/evidence/akina-bootstrap/beamng.log') and evidence['stage_mod_zip_count']==0 and evidence['protected_retry_diff']['unchanged'] is True
    else:
        checks['runtime_authorization_boundary_preserved']=plan['game_launched'] is False and all(not Path(s['isolation_root']).exists() for s in plan['stages'])
    checks['runtime_plan_safe_session_flags']=all('-userpath' in s['bootstrap_argv'] and '-nosteam' in s['bootstrap_argv'] and '-nouserpath' not in s['bootstrap_argv'] and '-safemode' not in s['bootstrap_argv'] for s in plan['stages'])
    before=read('reports/p2/runtime/protected_before.local.json');after=protected_snapshot(discovery)
    diff=compare_protected(before,after)
    (output/'runtime'/'protected_after.local.json').write_text(json.dumps(after,indent=2)+'\n',encoding='utf-8')
    (output/'runtime'/'protected_diff.local.json').write_text(json.dumps(diff,indent=2)+'\n',encoding='utf-8')
    beforefiles={r['path']:r for r in before['files']};afterfiles={r['path']:r for r in after['files']}
    checks['normal_profile_control_bytes_unchanged']=set(beforefiles)==set(afterfiles) and all(
        beforefiles[p]['sha256']==afterfiles[p]['sha256'] and beforefiles[p]['size_bytes']==afterfiles[p]['size_bytes'] for p in beforefiles)
    checks['protected_metadata_changes_recorded']=all(p==discovery['global_ini'] for p in diff['changed']) and not diff['added'] and not diff['removed'] and not diff['registry_observation_changed']
    baseline=read('docs/p0/archive_integrity_baseline.json');current=[]
    directory=Path('../Initial D The Arcade Map Ports')
    for p in sorted(directory.glob('*.zip')):
        current.append({'archive':p.name,'size_bytes':p.stat().st_size,'mtime_ns':p.stat().st_mtime_ns,'sha256':sha(p)})
    lookup={a['archive']:a for a in baseline}
    checks['all_13_source_archives_unchanged']=len(current)==len(baseline)==13 and all(
        a['archive'] in lookup and a['sha256']==lookup[a['archive']]['sha256'] and a['size_bytes']==lookup[a['archive']]['size_bytes'] for a in current)
    (output/'archive_integrity_after.json').write_text(json.dumps(current,indent=2)+'\n',encoding='utf-8')
    catalog=read('reports/p1/pilot_geometry_catalog.json');residuals=[]
    for stage in plan['stages']:
        expected=next(s for s in catalog['stages'] if s['stage_id']==stage['stage_id'])
        with zipfile.ZipFile(stage['source_archive'],'r') as z:
            records=load_scene_records(z)
            for sample in stage['samples']:
                if sample.get('position_m') is None:continue
                origin=sample['support_origin']
                bary=sample.get('barycentric')
                if bary is None:bary=next(e['support_barycentric'] for e in expected['endpoints'] if e['endpoint_id']==sample['sample_id'])
                parsed=parse_dae(z.read(origin['asset_member']))
                di=next(i for i in parsed['instances'] if i['geometry_id']==origin['geometry_id'] and i['node_path']==origin['node_path'])
                record=next(r for r in records if r['_member']==origin['scene']['member'] and r['_line']==origin['scene']['line'])
                tri=parsed['geometries'][origin['geometry_id']]['primitives'][origin['primitive_index']]['triangles'][origin['triangle_index']]
                world=apply_transform(tri,scene_transform(record)@di['matrix'])
                residuals.append(float(np.linalg.norm(np.asarray(bary)@world-np.asarray(sample['position_m']))))
    checks['ten_runtime_samples_supported_by_original_triangles']=len(residuals)==10 and max(residuals)<1e-8
    git=subprocess.run(['git','merge-base','--is-ancestor','f63c9f310929a84a02cba4716db276f60035ea04','HEAD'],capture_output=True,text=True,check=False)
    checks['initial_commit_exists']=git.returncode==0
    remotes=subprocess.run(['git','remote'],capture_output=True,text=True,check=False)
    checks['no_git_remote']=remotes.returncode==0 and not remotes.stdout.strip()
    paths=['data/geodata/haruna_sample/osm.json','data/geodata/haruna_sample/manifest.json','reports/p2/geodata/corridor_diagnostic.png','reports/p2/runtime/discovery.local.json']
    ignored=subprocess.run(['git','check-ignore','-z','--stdin'],input='\0'.join(paths)+'\0',capture_output=True,text=True,check=False)
    checks['raw_geodata_binary_and_machine_paths_ignored']=set(ignored.stdout.rstrip('\0').split('\0'))==set(paths)
    tracked=subprocess.run(['git','ls-files'],capture_output=True,text=True,check=False)
    checks['no_tracked_archives_or_generated_binary_data']=not any(Path(p).suffix.lower() in ('.zip','.dae','.dds','.png','.ter','.npz') or p.startswith('data/geodata/') for p in tracked.stdout.splitlines())
    result={'status':'Verified by test','all_checks_passed':all(checks.values()),'checks':checks,
        'unit_test_command':'python -m unittest discover -s tests -v','unit_test_exit_code':suite.returncode,
        'unit_test_stdout':suite.stdout,'unit_test_stderr':suite.stderr,'commands':commands,
        'runtime_triangle_reconstruction_residual_m':residuals,
        'runtime_status':runtime_result.get('status','Not run; authorization pending'),
        'runtime_baseline_completed':False,
        'runtime_issue':runtime_result.get('fatal_error'),
        'limitations':['Geographic corridors are diagnostics, not feasible road alignments','No BeamNG load, physical contact or performance verified','Protected snapshot scope is partial, not an OS sandbox']}
    (output/'verification.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    for k,v in checks.items():print(('PASS ' if v else 'FAIL ')+k,flush=True)
    return 0 if result['all_checks_passed'] else 1


if __name__=='__main__':raise SystemExit(main())
