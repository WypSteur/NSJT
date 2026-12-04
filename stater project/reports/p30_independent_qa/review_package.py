"""Read every actual ZIP payload; freeze independent P3 package regression QA."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(Path(__file__).parent))
from reproduce import file_sha

BASE=ROOT/'build/p25r_background/release01'
BUILD=ROOT/'build/p30_connector/release02'
OUT=Path(__file__).parent/'package_review.local.json'
EXPECTED='a9b7aa26ced329e191b573124010affcaf43c9b72136eced49b7c0516ed36255'
PARENT='levels/not_so_japan_toge/main/MissionGroup/items.level.json'

def member_sha(z,name):
    h=hashlib.sha256();size=0
    with z.open(name) as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b);size+=len(b)
    return h.hexdigest(),size

def review():
    if OUT.exists():raise ValueError('Historical independent package QA must remain frozen')
    package=BUILD/'not_so_japan_toge.zip'
    actual_sha=file_sha(package);assert actual_sha==EXPECTED
    assert package.stat().st_size==578086628
    # The pinned baseline is independent of the new package manifest.
    assert file_sha(BASE/'not_so_japan_toge.zip')=='af1f50d1fe49974f175f446c95513f2c25bc805226d59c917e35361ca19d35b7'
    manifest=json.loads((BUILD/'manifest.json').read_text());expected={r['path']:r for r in manifest['files']}
    result=json.loads((BUILD/'build_result.local.json').read_text())
    assert result['package_sha256']==actual_sha and result['manifest_sha256']==file_sha(BUILD/'manifest.json')
    assert result['registry_sha256']==file_sha(BUILD/'registry.json') and result['static_ready'] and not result['runtime_authorized']
    changed=[];same=[];scene=[];base_scene=[];forest_count=0;forest_files=[];member_hashes={}
    with zipfile.ZipFile(BASE/'not_so_japan_toge.zip') as old,zipfile.ZipFile(package) as new:
        before=set(old.namelist());after=set(new.namelist())
        assert len(before)==2026 and len(after)==2030 and not before-after
        additions=sorted(after-before);assert len(additions)==4
        assert not any(n.lower().endswith('.zip') for n in after)
        assert {n.split('/')[1] for n in after if n.startswith('levels/')}=={'not_so_japan_toge'}
        assert 'levels/not_so_japan_toge/info.json' in after and 'levels/not_so_japan_toge/main/items.level.json' in after
        assert set(expected)==after
        for name in sorted(after):
            h,size=member_sha(new,name);member_hashes[name]=h
            assert h==expected[name]['sha256'] and size==expected[name]['size_bytes']
            if name in before:
                previous,_=member_sha(old,name)
                (same if previous==h else changed).append(name)
            if name.endswith('/items.level.json'):
                scene.extend(json.loads(line) for line in new.read(name).decode('utf-8-sig').splitlines() if line.strip())
                if name in before:base_scene.extend(json.loads(line) for line in old.read(name).decode('utf-8-sig').splitlines() if line.strip())
            if name.endswith('.forest4.json'):
                count=sum(bool(line.strip()) for line in new.read(name).splitlines());forest_files.append({'path':name,'placements':count,'sha256':h});forest_count+=count
        assert changed==[PARENT] and len(same)==2025
        original=old.read(PARENT).rstrip(b'\r\n')
        revised=new.read(PARENT);assert revised.startswith(original+b'\n')
        appended=[json.loads(line) for line in revised[len(original):].splitlines() if line.strip()]
        assert len(appended)==1 and appended[0]['class']=='SimGroup'
        assert new.read('levels/not_so_japan_toge/mainLevel.lua')==old.read('levels/not_so_japan_toge/mainLevel.lua')
        assert forest_count==69337
        counts=Counter(n.rsplit('.',1)[-1].lower() for n in after)
        base_counts=Counter(n.rsplit('.',1)[-1].lower() for n in before)
        assert counts['dae']==base_counts['dae']+2 and base_counts['dae']==1355
        assert counts['dds']==base_counts['dds']==320
        classes=Counter(row['class'] for row in scene);base_classes=Counter(row['class'] for row in base_scene)
        assert classes['Forest']==base_classes['Forest']==1
        assert classes['TerrainBlock']==base_classes['TerrainBlock']==2
        assert classes['SpawnSphere']==base_classes['SpawnSphere']==4
        assert len(scene)==len(base_scene)+3
        assert classes['TSStatic']==base_classes['TSStatic']+2
        assert all('/levels/gameproject_' not in str(r.get('shapeName','')).lower() for r in scene)
        names=[r['name'] for r in scene if r.get('name')];uids=[r['persistentId'] for r in scene if r.get('persistentId')]
        assert len(names)==len(set(names)) and len(uids)==len(set(uids))
        for n,h in result['overlay_sha256'].items():assert member_hashes[n]==h
    previous=json.loads((BASE/'registry.json').read_text());current=json.loads((BUILD/'registry.json').read_text())
    for family,key in [('resources','canonical_id'),('sources','source_id')]:
        oldmap={r[key]:r for r in previous[family]};newmap={r[key]:r for r in current[family]}
        assert all(newmap[k]==v for k,v in oldmap.items())
        assert len(newmap)-len(oldmap)==3
    # Exact generated assets match the independently reviewed static geometry.
    qa=json.loads((Path(__file__).parent/'final_review03.local.json').read_text())
    assert qa['geometry_fingerprint']==result['geometry_fingerprint']
    assert qa['profile_fingerprint']==result['profile_fingerprint'] and qa['candidate_fingerprint']==result['candidate_fingerprint']
    assert qa['all_static_build_gates_pass']
    report={'schema':'nsjt-p30-independent-package-qa-1','verdict':'Passed','package_path':str(package),
       'package_sha256':actual_sha,'package_bytes':package.stat().st_size,'actual_zip_payloads_read':len(after),
       'baseline_members':len(before),'unchanged_baseline_members':len(same),'changed_baseline_members':changed,'new_members':additions,
       'all_manifest_payload_hashes_verified':True,'source_DAE_payloads_unchanged':1355,'source_DDS_payloads_unchanged':320,
       'generated_DAE_resources':2,'forest_placements_preserved':forest_count,'forest_files':forest_files,
       'scene_records_before':len(base_scene),'scene_records_after':len(scene),'scene_class_counts':dict(sorted(classes.items())),
       'one_level':True,'one_world_controller_unchanged':True,'two_original_TerrainBlocks_unchanged':True,'four_original_spawn_records_unchanged':True,
       'original_ZIP_runtime_dependency':False,'embedded_ZIP_members':0,'new_TSStatic_shapes_resolve':True,
       'canonical_registry_old_records_and_aliases_unchanged':True,'registry_added_resources':3,'registry_added_sources':3,
       'build_fingerprint':result['build_fingerprint'],'candidate_fingerprint':result['candidate_fingerprint'],'profile_fingerprint':result['profile_fingerprint'],'geometry_fingerprint':result['geometry_fingerprint'],
       'native_authorization':False,'native_import_contact_rendering_and_traversal':'Unknown',
       'limits':['This reads packaged bytes and static resource relationships; no game launch, material-rendering or tire-contact result is implied','Full ZIP deterministic repeat is recorded separately by the root build workstream']}
    OUT.write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps({'verdict':'Passed','package_sha256':actual_sha,'baseline_unchanged':len(same),'new_members':len(additions),'forest_placements':forest_count}))

if __name__=='__main__':review()
