"""Verify actual P1 output, source integrity and reproducibility locally.

--repeat reruns both analyzers and checks exact JSON equality. No game access.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile
import numpy as np
from p1_contract import catalog_errors
from p1_geometry import apply_transform, parse_dae

ROOT=Path(__file__).resolve().parents[1]


def sha_file(path):
    digest=hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''):digest.update(chunk)
    return digest.hexdigest()


def snapshot(directory):
    result=[]
    for p in sorted(directory.glob('*.zip')):
        st=p.stat()
        result.append({'archive':p.name,'size_bytes':st.st_size,'mtime_ns':st.st_mtime_ns,'sha256':sha_file(p)})
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repeat',action='store_true')
    args=p.parse_args();os.chdir(ROOT)
    output=Path('reports/p1');directory=Path('../Initial D The Arcade Map Ports')
    def read(name):return json.loads((output/name).read_text(encoding='utf-8'))
    checks={};commands=[]
    if args.repeat:
        for filename,command in [
            ('pilot_geometry_catalog.json',[sys.executable,'tools/p1_investigate.py',str(directory),'--output',str(output),'--no-previews']),
            ('dependencies.json',[sys.executable,'tools/p1_dependencies.py',str(directory),'--output',str(output/'dependencies.json')])]:
            before=read(filename)
            run=subprocess.run(command,check=False)
            checks[filename+'_repeat_exit_zero']=run.returncode==0
            checks[filename+'_repeat_exact_json_equal']=before==read(filename)
            commands.append({'command':command,'exit_code':run.returncode})
    suite_command=[sys.executable,'-m','unittest','discover','-s','tests','-v']
    suite=subprocess.run(suite_command,capture_output=True,text=True,check=False)
    print(suite.stdout+suite.stderr,flush=True)
    checks['unit_tests_pass']=suite.returncode==0
    catalog=read('pilot_geometry_catalog.json');dependencies=read('dependencies.json')
    errors=catalog_errors(catalog,dependencies)
    checks['catalog_geometry_dependency_integrity']=errors==[]
    checks['pilot_coverage_exact']=[s['coverage']['dae_members_parsed'] for s in catalog['stages']]==[744,611]
    checks['complete_source_triangle_counts']=[s['coverage']['exact_instantiated_dae_triangle_count_before_scene_repetition'] for s in catalog['stages']]==[1319761,1045132]
    checks['known_polygon_limitation_explicit']=[s['coverage']['untriangulated_polygons_before_scene_repetition'] for s in catalog['stages']]==[4096,0]
    checks['all_dae_unit_metre_zup']=all(a['unit_meter']==1 and a['up_axis']=='Z_UP' for s in catalog['stages'] for a in s['assets'])
    checks['road_and_collision_node_chains_identity']=all(not a['nonidentity_node_matrices'] for s in catalog['stages'] for a in s['assets']
        if '_road_' in a['member'] or Path(a['member']).stem in ('collision','collsision'))
    checks['nonidentity_effect_nodes_preserved']=all(
        [a['member'] for a in s['assets'] if a['nonidentity_node_matrices']]==['levels/'+s['stage_id']+'/art/ck_prototype/godray.dae']
        for s in catalog['stages'])
    checks['forest_transform_counts_and_resolution']=all(not s['forest_transform_assessment']['problems'] for s in catalog['stages']) and [s['forest_transform_assessment']['placement_count'] for s in catalog['stages']]==[44024,25313]
    checks['four_geometry_supported_candidates']=sum(len(s['endpoints']) for s in catalog['stages'])==4 and all(e['validation']['static_candidate_checks_passed'] for s in catalog['stages'] for e in s['endpoints'])
    residuals=[];crc_results={};all_member_refs=True;all_file_candidates=True
    for s in catalog['stages']:
        with zipfile.ZipFile(directory/s['source_archive'],'r') as z:
            members=set(z.namelist())
            crc_results[s['stage_id']]=z.testzip()
            all_member_refs &= all(a['member'] in members for a in s['assets'])
            dep=next(d for d in dependencies['stages'] if d['stage_id']==s['stage_id'])
            all_file_candidates &= all(c in members for edge in dep['file_edges'] for c in edge['candidates'])
            for e in s['endpoints']:
                origin=e['support_origin'];asset=parse_dae(z.read(origin['asset_member']))
                primitive=asset['geometries'][origin['geometry_id']]['primitives'][origin['primitive_index']]
                tri=primitive['triangles'][origin['triangle_index']]
                instance=next(i for i in asset['instances'] if i['geometry_id']==origin['geometry_id'] and i['node_path']==origin['node_path'])
                mesh=next(a for a in s['assets'] if a['member']==origin['asset_member'])
                scene=next(i for i in mesh['scene_instances'] if i['scene']==origin['scene'] and i['primitive_index']==origin['primitive_index'] and i['geometry_id']==origin['geometry_id'])
                transformed=apply_transform(tri,np.asarray(scene['transform'])@instance['matrix'])
                point=np.asarray(e['support_barycentric'])@transformed
                residuals.append(float(np.linalg.norm(point-e['position_m'])))
    checks['pilot_all_member_crc_pass']=all(value is None for value in crc_results.values())
    checks['catalog_member_and_dependency_candidates_exist']=all_member_refs and all_file_candidates
    checks['endpoint_barycentric_reconstruction_from_sources']=len(residuals)==4 and max(residuals)<1e-8
    after=snapshot(directory);before=read('archive_integrity_before.json')
    checks['all_13_source_zip_bytes_sizes_times_unchanged']=after==before and len(after)==13
    baseline={a['archive']:a['sha256'] for a in before}
    checks['catalog_source_hashes_match_manifests']=all(s['source_sha256']==baseline[s['source_archive']] for s in catalog['stages'])
    remotes=subprocess.run(['git','remote'],capture_output=True,text=True,check=False)
    checks['local_git_has_no_remote']=remotes.returncode==0 and not remotes.stdout.strip()
    probes=['sample.zip','sample.dae','data/extracted/scene.json','local/installation.json','tools/__pycache__/test.pyc','reports/p1/previews/map.png','sample.npz','paths.local.json']
    # NUL delimiters avoid Windows text-mode CRLF becoming part of a path.
    ignored=subprocess.run(['git','check-ignore','-z','--stdin'],input='\0'.join(probes)+'\0',capture_output=True,text=True,check=False)
    checks['git_ignores_sources_extracted_assets_cache_binary_install_paths']=set(ignored.stdout.rstrip('\0').split('\0'))==set(probes)
    tracked=subprocess.run(['git','ls-files'],capture_output=True,text=True,check=False)
    checks['no_tracked_raw_asset_files']=not any(Path(n).suffix.lower() in ('.zip','.dae','.dds','.ter','.png','.npz','.mp3','.ogg') for n in tracked.stdout.splitlines())
    (output/'archive_integrity_after.json').write_text(json.dumps(after,indent=2)+'\n',encoding='utf-8')
    result={'status':'Verified by test','all_checks_passed':all(checks.values()),'checks':checks,
        'catalog_errors':errors,'source_triangle_reconstruction_residual_m':residuals,
        'pilot_full_crc_results':crc_results,'commands':commands,
        'test_command':'python -m unittest discover -s tests -v','test_exit_code':suite.returncode,
        'test_stdout':suite.stdout,'test_stderr':suite.stderr,'python_version':sys.version,
        'in_game_verified':False,'limitations':['CRC and SHA do not establish upstream authenticity or asset rights','No compatibility, contact, performance or artistic acceptance established']}
    (output/'verification.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    for key,passed in checks.items():print(('PASS ' if passed else 'FAIL ')+key,flush=True)
    return 0 if result['all_checks_passed'] else 1


if __name__=='__main__':raise SystemExit(main())
