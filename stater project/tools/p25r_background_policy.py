"""Exclude eight approved noncolliding distant-backdrop scene instances.

Immutable resources remain packaged. Only two generated NDJSON members change.
No game, profile, source archive or runtime staging operation is implemented.
"""
from __future__ import annotations
import argparse
import base64
import copy
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import zipfile
import p25r_scene as scene

ROOT=Path(__file__).resolve().parents[1]
INPUT=ROOT/'build/p25r_combined/release01'
INPUT_PACKAGE_SHA='af2d3ce8992a2ffcb6f0a77af75b6f8c5fb238be5dc310ba27d8106c334e1e9d'
INPUT_MANIFEST_SHA='3831fbbf156188a2fc7704846dace20130aea43a79d997113532b96e516654d4'
REGISTRY_SHA='56da9665c522a09bb765d00e2291a016e913a7f85574f7d028acecc1787270f7'
OUTPUT_PARENT=ROOT/'build/p25r_background'
AKINA_MEMBER=scene.BASE+'main/MissionGroup/p24_akina_36271996676704437fa5/items.level.json'
AKAGI_MEMBER=(scene.BASE+'main/MissionGroup/p25_akagi_a7c8120e32031b651d44/'
              'p25_akagi_b2997d1fc791bb81ae8a/items.level.json')
# Full serialized-line pins include the source-derived geometry instance flags,
# canonical shape/material association, position, rotation, scale and UUID.
PINS={
 'p24_akina_886c6b19f04e8e0228e6':('0e0ed45782a7b0e62bbfa5895c947d891ef4fd1d0c5442e3ec07e14520ac6f3f',2),
 'p24_akina_a524cbacb557fcaef81d':('5935574d5f23d879115224eb0695710e321eebbcea07f8f84e0ab1f08de84ee3',3),
 'p24_akina_1d7d35eeb1278d11d1dd':('80ed5985e23f1dfdcf384a826feeef465752dea65c6c765e1bed3040f2020519',1005),
 'p24_akina_f30961b32e39cd7c9bca':('f03014faa0136fe2b2fb22fd9c22839a823e22dbfad7a75bb74114fdfb1978e8',1006),
 'p25_akagi_cfbc5dfdfb9c98384f2f':('38f86aac3d80c8f4c422dfd74fde73e106547449907d45ef150684bf8a2dc0f6',46),
 'p25_akagi_5a34553bf89f1fb0dd18':('2cd79ca5cbde159b4c15ef03e7ce0233f4620175b25273aaddde3acd43e39db7',47),
 'p25_akagi_321f6994404ee59082ec':('fe5b7039f79b5a53c7d67475b2e7ae86d5d03c636f561ac9d4e4e44013dfa791',1350),
 'p25_akagi_e4cfef29c8d848859d0c':('a0c547ee24d56e457418a70fffbf27399c0062dc1e42b5f960b16db4fe911f02',1351)}
SCENE_OBJECT_FIELDS=frozenset({'__parent','cloneOrigin'})


def digest(payload):return hashlib.sha256(payload).hexdigest()


def config():
    return {'schema':'nsjt-background-instance-policy-1','version':1,'seed':2501,
        'level':'not_so_japan_toge','policy':'Early generated world excludes eight source-native distant forest backdrops',
        'source_archives_immutable':True,'retain_all_resource_payloads':True,
        'candidate_names':sorted(PINS),'input_package_sha256':INPUT_PACKAGE_SHA,
        'native_visual_result':'Unknown; no native observation of this derivative',
        'reversal':'Restore exact serialized lines from disposition ledger or rebuild accepted input'}


def typed_references(rows,selector):
    """Only actual compiler-supported scene identity fields are references.

    Description text, canonical paths and provenance strings are not scene links.
    Persistent IDs are definitions here; duplicate IDs are checked by closure.
    """
    refs=[]
    for row in rows:
        for field in SCENE_OBJECT_FIELDS:
            if field in row:refs.append((row['name'],field,row[field]))
    if 'defaultSpawnPointName' in selector:
        refs.append(('info.json','defaultSpawnPointName',selector['defaultSpawnPointName']))
    for point in selector.get('spawnPoints',[]):
        if 'objectname' in point:refs.append(('info.json','spawnPoints.objectname',point['objectname']))
    return refs


def transform(files,selector):
    before=scene.folder_closure(files)
    if before['missing_child_files']:raise ValueError('Input folder hierarchy incomplete')
    found={};output={};removed=[]
    for path,payload in sorted(files.items()):
        kept=[]
        for number,line in enumerate(payload.splitlines(keepends=True),1):
            if not line.strip():kept.append(line);continue
            row=json.loads(line);name=row['name']
            if name not in PINS:kept.append(line);continue
            expected=PINS[name][0]
            if name in found:raise ValueError('Duplicate exclusion candidate: '+name)
            if digest(line)!=expected:raise ValueError('Altered exclusion candidate: '+name)
            expected_member=AKINA_MEMBER if name.startswith('p24_akina_') else AKAGI_MEMBER
            if path!=expected_member or row.get('class')!='TSStatic' or row.get('collisionType')!='None':
                raise ValueError('Candidate identity/location/collision mismatch: '+name)
            found[name]=row
            stage='akina' if name.startswith('p24_akina_') else 'akagi'
            source_level='gameproject_akina_day_dry' if stage=='akina' else 'gameproject_akagi'
            removed.append({'stage':stage,'generated_name':name,'persistentId':row['persistentId'],
                'source_reference':'levels/'+source_level+'/main/missiongroup/exported/items.level.json:'+str(PINS[name][1]),
                'generated_member':path,'generated_line_before_exclusion':number,
                'serialized_line_sha256':expected,'serialized_line_base64':base64.b64encode(line).decode('ascii'),
                'generated_record_retained':row,
                'disposition':'Source record retained in provenance; excluded from early generated active scene by explicit user display policy',
                'resource_retained':row['shapeName'],'source_or_resource_edit':False,
                'native_circle_causation':'Unknown; policy exclusion is not proof of original circle cause'})
        output[path]=b''.join(kept)
    if set(found)!=set(PINS):raise ValueError('Missing exclusion candidates: '+str(sorted(set(PINS)-set(found))))
    rows=[json.loads(line) for b in output.values() for line in b.splitlines() if line.strip()]
    identities=set(PINS)|{r['persistentId'] for r in found.values()}
    dangling=[(owner,field,target) for owner,field,target in typed_references(rows,selector)
              if isinstance(target,str) and target in identities]
    if dangling:raise ValueError('Retained typed reference to excluded instance: '+str(dangling))
    after=scene.folder_closure(output)
    if after['missing_child_files'] or after['SimGroups']!=20 or after['scene_records']!=2429 or after['classes']['TSStatic']!=2355:
        raise ValueError('Unexpected active scene scope after bounded policy')
    changed=sorted(p for p in files if files[p]!=output[p])
    if changed!=sorted([AKINA_MEMBER,AKAGI_MEMBER]):raise ValueError('Unexpected scene payload change set')
    return output,{'schema':'nsjt-background-disposition-1','configuration':config(),
        'source_original_counts':{'scene':2448,'TSStatic':2362,'forest':69337,'DAE':1355,'forest_types':35},
        'source_scene_dispositions':{'active_original_source_records':2428,'unified_original_world_owners':12,
            'approved_inactive_distant_instances':8,'total_accounted_original_records':2448,
            'test_only_active_witness_records':1},
        'before':before,'after':after,'excluded_instances':sorted(removed,key=lambda r:r['generated_name']),
        'changed_scene_members':changed,'all_other_serialized_lines_preserved':True,
        'typed_reference_fields':sorted(SCENE_OBJECT_FIELDS),
        'selector_reference_fields':['defaultSpawnPointName','spawnPoints.objectname'],
        'retained_reference_failures':dangling,'native_visual_result':'Unknown; not launched'}


def prepare():
    for name,expected in [('not_so_japan_toge.zip',INPUT_PACKAGE_SHA),('manifest.json',INPUT_MANIFEST_SHA),('registry.json',REGISTRY_SHA)]:
        if scene.sha(INPUT/name)!=expected:raise ValueError('Frozen accepted input changed: '+name)
    manifest=json.loads((INPUT/'manifest.json').read_bytes())
    if manifest.get('level')!='not_so_japan_toge' or manifest.get('source_zip_runtime_dependencies')!=[]:
        raise ValueError('Single self-contained world invariant failed')
    with zipfile.ZipFile(INPUT/'not_so_japan_toge.zip') as z:
        names=z.namelist()
        if len(names)!=len(set(names)) or set(names)!={r['path'] for r in manifest['files']}:
            raise ValueError('Frozen ZIP membership collision/mismatch')
        files={n:z.read(n) for n in names if n.endswith('/items.level.json')}
        selector=json.loads(z.read(scene.BASE+'info.json'))
    transformed,ledger=transform(files,selector)
    overlay={n:b for n,b in transformed.items() if files[n]!=b}
    revised=copy.deepcopy(manifest)
    for row in revised['files']:
        if row['path'] in overlay:
            b=overlay[row['path']];row.update(size_bytes=len(b),sha256=digest(b))
    revised['generated_scene_records']=2429
    revised['background_policy_revision']={'schema':'nsjt-background-instance-policy-1',
        'input_package_sha256':INPUT_PACKAGE_SHA,'excluded_scene_instances':sorted(PINS),
        'active_original_source_TSStatic':2354,'active_TSStatic_including_test_witness':2355,
        'changed_runtime_members':sorted(overlay),'asset_payload_changes':[],
        'native_visual_result':'Unknown; separate runtime authorization required'}
    return manifest,revised,overlay,ledger


def write_package(target,original,overlay):
    """Stream unchanged resources in bounded chunks; verify every input member."""
    expected={r['path']:r for r in original['files']}
    with zipfile.ZipFile(INPUT/'not_so_japan_toge.zip') as source, zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as out:
        for name in sorted(expected):
            scene.safe_path(name);row=expected[name]
            info=zipfile.ZipInfo(name,date_time=(2020,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
            info._compresslevel=9;info.file_size=len(overlay[name]) if name in overlay else row['size_bytes']
            h=hashlib.sha256();count=0
            if name in overlay:
                with source.open(name) as src:
                    for b in iter(lambda:src.read(1024*1024),b''):h.update(b);count+=len(b)
                out.writestr(info,overlay[name],compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
            else:
                with source.open(name) as src,out.open(info,'w') as dst:
                    for b in iter(lambda:src.read(1024*1024),b''):
                        h.update(b);count+=len(b);dst.write(b)
            if count!=row['size_bytes'] or h.hexdigest()!=row['sha256']:
                raise ValueError('Input member changed: '+name)


def guarded_temporary_target(directory):
    directory=Path(directory).resolve();parent=OUTPUT_PARENT.resolve()
    if directory.parent!=parent or not directory.name.startswith('p25r_repeat_'):
        raise ValueError('Temporary cleanup target outside owned build parent')
    target=directory/'not_so_japan_toge.zip'
    if target.resolve().parent!=directory:raise ValueError('Temporary ZIP outside verified target')
    return target


def build(output,repeat=False):
    output=Path(output).resolve()
    if output.parent!=OUTPUT_PARENT.resolve() or not output.name.startswith('release') or output.exists():
        raise ValueError('Fresh ignored build/p25r_background/release* output required')
    if shutil.disk_usage(output.parent if output.parent.exists() else ROOT).free<1500*1024*1024:
        raise ValueError('Need at least1500MiB free for bounded package and optional temporary repeat')
    original,revised,overlay,ledger=prepare();output.mkdir(parents=True)
    for name,b in overlay.items():
        target=output/'overlay'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(b)
    for name,value in [('manifest.json',revised),('background_policy.json',config()),('source_disposition_overlay.json',ledger)]:
        (output/name).write_bytes(scene.json_bytes(value))
    shutil.copyfile(INPUT/'registry.json',output/'registry.json')
    package=output/'not_so_japan_toge.zip';write_package(package,original,overlay)
    record={'path':package.name,'sha256':scene.sha(package),'size_bytes':package.stat().st_size,
        'manifest_sha256':scene.sha(output/'manifest.json'),'registry_sha256':REGISTRY_SHA,
        'input_package_sha256':INPUT_PACKAGE_SHA,'source_zip_runtime_dependencies':[],
        'runtime_authorized':False,'native_visual_result':'Unknown','static_preparation_ready':True,
        'payloads':len(revised['files']),'changed_payloads':sorted(overlay),
        'source_disposition_overlay_sha256':scene.sha(output/'source_disposition_overlay.json')}
    (output/'package.local.json').write_bytes(scene.json_bytes(record))
    if repeat:
        repeat_original,repeat_manifest,repeat_overlay,repeat_ledger=prepare()
        if repeat_original!=original or repeat_manifest!=revised or repeat_overlay!=overlay or repeat_ledger!=ledger:
            raise ValueError('Repeat pure preparation differs')
        with tempfile.TemporaryDirectory(prefix='p25r_repeat_',dir=OUTPUT_PARENT) as temp:
            temp_target=guarded_temporary_target(temp)
            write_package(temp_target,repeat_original,repeat_overlay)
            repeat_sha=scene.sha(temp_target);repeat_size=temp_target.stat().st_size
            if repeat_sha!=record['sha256'] or repeat_size!=record['size_bytes']:
                raise ValueError('Actual repeat package bytes differ')
            # Verify the absolute target again immediately before automatic cleanup.
            guarded_temporary_target(temp)
            repeat_record={'schema':'nsjt-background-repeat-1','package_sha256':record['sha256'],
                'repeat_package_sha256':repeat_sha,'size_bytes':repeat_size,
                'actual_repeat_written':True,'all_2026_members_preserved':len(revised['files'])==2026,
                'pure_manifest_overlay_ledger_repeat_equal':True,
                'temporary_parent':str(OUTPUT_PARENT.resolve()),'temporary_directory':str(Path(temp).resolve()),
                'cleanup_scope':'Only the new guarded temporary repeat directory; no historical deletion'}
        repeat_record['temporary_directory_removed']=not Path(repeat_record['temporary_directory']).exists()
        (output/'repeat.local.json').write_bytes(scene.json_bytes(repeat_record))
    return record


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True);parser.add_argument('--verify-repeat',action='store_true')
    args=parser.parse_args();print(json.dumps(build(args.output,args.verify_repeat),sort_keys=True))
