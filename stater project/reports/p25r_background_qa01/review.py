"""Independent source/archive and exact scene-only background-policy review."""
import base64
import collections
import hashlib
import json
from pathlib import Path,PurePosixPath
import sys
import zipfile
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tools'))
from p2_runtime import protected_snapshot
from p21b_runtime import assert_protected
OLD=ROOT/'build/p25r_combined/release01';NEW=ROOT/'build/p25r_background/release01'

def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def payload_hash(z,n):
    with z.open(n) as f:return hashlib.file_digest(f,'sha256').hexdigest()
def fingerprints(folder):
    return [{'path':str(p),'size_bytes':p.stat().st_size,'mtime_ns':p.stat().st_mtime_ns,'sha256':sha(p)} for p in sorted(folder.rglob('*')) if p.is_file()]
def main():
    output=OUT/'review.local.json'
    if output.exists():raise RuntimeError('Preserve independent review')
    planpath=ROOT/'reports/p25r_runtime01/plan.local.json';plan=load(planpath);plan_sha=sha(planpath)
    current=Path(plan['profile']);profile_before=fingerprints(current)
    pkg=load(NEW/'package.local.json');ledger=load(NEW/'source_disposition_overlay.json');revised=load(NEW/'manifest.json');original=load(OLD/'manifest.json')
    repeat=load(NEW/'repeat.local.json');checks={};details={}
    def check(k,v,detail=None):
        checks[k]=bool(v)
        if detail is not None:details[k]=detail
        if not v:raise RuntimeError(k)
    check('input_revised_registry_and_source_pins',sha(OLD/'not_so_japan_toge.zip')=='af2d3ce8992a2ffcb6f0a77af75b6f8c5fb238be5dc310ba27d8106c334e1e9d' and sha(NEW/'not_so_japan_toge.zip')==pkg['sha256']=='af1f50d1fe49974f175f446c95513f2c25bc805226d59c917e35361ca19d35b7' and sha(NEW/'registry.json')==sha(OLD/'registry.json')=='56da9665c522a09bb765d00e2291a016e913a7f85574f7d028acecc1787270f7')
    check('pinned_revised_manifest_and_overlay',sha(NEW/'manifest.json')==pkg['manifest_sha256']=='08162bcacd3e98fa69990335eccc229cb94cb7ed23779c81528ad61edcccce68' and sha(NEW/'source_disposition_overlay.json')==pkg['source_disposition_overlay_sha256'])
    check('native_acceptance_not_claimed',pkg['runtime_authorized'] is False and pkg['native_visual_result']=='Unknown' and 'Unknown' in revised['background_policy_revision']['native_visual_result'])
    removed={r['generated_name']:r for r in ledger['excluded_instances']};removed_ids={r['persistentId'] for r in removed.values()}
    check('exact8_unique_instance_ids_four_each_stage',len(removed)==len(removed_ids)==len(ledger['excluded_instances'])==8 and collections.Counter(r['stage'] for r in removed.values())=={'akina':4,'akagi':4})
    expected={r['path']:r for r in original['files']};actual={r['path']:r for r in revised['files']}
    with zipfile.ZipFile(OLD/'not_so_japan_toge.zip') as za,zipfile.ZipFile(NEW/'not_so_japan_toge.zip') as zb:
        an=za.namelist();bn=zb.namelist()
        check('same2026_unique_members_one_level',len(an)==len(bn)==len(set(bn))==2026 and set(an)==set(bn)==set(expected)==set(actual) and all(n.startswith('levels/not_so_japan_toge/') for n in bn))
        changed=[];scene={};original_scene={};source_rows={};outside_refs=[]
        for n in bn:
            ah=payload_hash(za,n);bh=payload_hash(zb,n)
            if ah!=expected[n]['sha256'] or bh!=actual[n]['sha256'] or za.getinfo(n).file_size!=expected[n]['size_bytes'] or zb.getinfo(n).file_size!=actual[n]['size_bytes']:raise RuntimeError('Actual archive payload/manifest mismatch '+n)
            if ah!=bh:changed.append(n)
            if n.endswith('/items.level.json'):
                before=za.read(n);after=zb.read(n);bl=before.splitlines(keepends=True);al=after.splitlines(keepends=True)
                source_rows[n]=bl;rows=[json.loads(x) for x in bl if x.strip()];original_scene[n]=rows
                scene[n]=[json.loads(x) for x in al if x.strip()]
                filtered=[x for x in bl if not x.strip() or json.loads(x)['name'] not in removed]
                if b''.join(filtered)!=after:raise RuntimeError('Nonpolicy serialized line change '+n)
                restored=list(al)
                for row in sorted([r for r in removed.values() if r['generated_member']==n],key=lambda r:r['generated_line_before_exclusion']):
                    raw=base64.b64decode(row['serialized_line_base64'],validate=True);position=row['generated_line_before_exclusion']-1
                    if bl[position]!=raw or hashlib.sha256(raw).hexdigest()!=row['serialized_line_sha256'] or json.loads(raw)!=row['generated_record_retained']:raise RuntimeError('Removed-line ledger mismatch')
                    restored.insert(position,raw)
                if b''.join(restored)!=before:raise RuntimeError('Exact source reconstruction fails '+n)
            if n.lower().endswith(('.json','.lua','.cs','.js','.txt','.jbeam','.prefab','.mission')):
                t=zb.read(n).decode('utf-8-sig',errors='replace');hits=[x for x in set(removed)|removed_ids if x in t]
                if hits:outside_refs.append({'member':n,'identities':hits})
        check('every_actual_archive_member_matches_both_manifests',True)
        check('only_two_scene_members_changed',sorted(changed)==sorted(ledger['changed_scene_members'])==sorted(pkg['changed_payloads']) and len(changed)==2,changed)
        check('all2024_other_payloads_byte_equivalent',len(bn)-len(changed)==2024)
        check('all_retained_scene_lines_exact_and_removed_lines_reversible',True)
        check('all_runtime_text_has_zero_exact_removed_names_or_UUIDs',not outside_refs,outside_refs)
        records=[r for rs in scene.values() for r in rs];oldrecords=[r for rs in original_scene.values() for r in rs]
        names={r['name']:r for r in records};ids=[r['persistentId'] for r in records if r.get('persistentId')];classes=collections.Counter(r['class'] for r in records)
        check('2429_active_scene_and2355_TSStatic',len(records)==2429 and len(oldrecords)==2437 and classes['TSStatic']==2355 and sum(r['class']=='TSStatic' for r in oldrecords)==2363)
        check('no_scene_name_or_persistent_ID_collision',len(names)==len(records) and len(ids)==len(set(ids)))
        check('all8_policy_excluded_only_no_other_object_change',set(r['name'] for r in oldrecords)-set(names)==set(removed) and all(r['name'] not in names or names[r['name']]==r for r in oldrecords))
        groups={};locations={}
        for n,rs in scene.items():
            for r in rs:
                locations[r['name']]=PurePosixPath(n).parent
                if r['class']=='SimGroup':groups[r['name']]=PurePosixPath(n).parent/r['name']
        check('all20_scene_group_children_and_parents_closed',len(groups)==20 and all(str(p/'items.level.json') in scene for p in groups.values()) and all(not r.get('__parent') or r['__parent'] in groups and locations[r['name']]==groups[r['__parent']] for r in records))
        cloud='p25_akagi_c311f6c0187efd790aa4';cloudpath=str(groups[cloud]/'items.level.json')
        check('native_verified_empty_cloud_child_retained_zero_bytes',zb.read(cloudpath)==b'')
        check('global_ownership_forest_terrain_cloud_spawn_counts_retained',all(classes[k]==v for k,v in [('Forest',1),('TerrainBlock',2),('CloudLayer',3),('SpawnSphere',4),('LevelInfo',1),('TimeOfDay',1),('ScatterSky',1)]))
        selector=json.loads(zb.read('levels/not_so_japan_toge/info.json'));spawns=[]
        if 'defaultSpawnPointName' in selector:spawns.append(selector['defaultSpawnPointName'])
        spawns += [r['objectname'] for r in selector.get('spawnPoints',[]) if 'objectname' in r]
        check('selector_spawn_reference_closure',all(s in names and names[s]['class']=='SpawnSphere' for s in spawns))
        forest_members=[n for n in bn if '/forest/' in n or '/forest_type/' in n]
        check('all_forest_partitions_types_andplacements_untouched',bool(forest_members) and all(payload_hash(za,n)==payload_hash(zb,n) for n in forest_members) and revised['combined_original_counts']['forest']==69337 and revised['combined_original_counts']['forest_types']==35)
        check('all_DAE_DDS_terrain_geometry_and_collision_payloads_untouched',all(payload_hash(za,n)==payload_hash(zb,n) for n in bn if n.lower().endswith(('.dae','.dds','.ter'))))
        check('one_world_controller_and_no_sourceZIP_dependency',[n for n in bn if n.endswith('/mainLevel.lua')]==['levels/not_so_japan_toge/mainLevel.lua'] and revised['source_zip_runtime_dependencies']==[] and not any(n.lower().endswith('.zip') for n in bn))
    source_errors=[];source_details=[]
    for stage,key in [('akina','gameproject_akina_day_dry'),('akagi','gameproject_akagi')]:
        with zipfile.ZipFile(ROOT.parent/'Initial D The Arcade Map Ports'/(key+'.zip')) as z:
            by_lower={n.lower():n for n in z.namelist()}
            for row in [r for r in removed.values() if r['stage']==stage]:
                member,line=row['source_reference'].rsplit(':',1);src=json.loads(z.read(by_lower[member.lower()]).decode('utf-8-sig').splitlines()[int(line)-1]);dst=row['generated_record_retained']
                if src['class']!='TSStatic' or src.get('collisionType')!='None' or 'distantview' not in src.get('shapeName','').lower():source_errors.append(row['generated_name'])
                for f in ['rotationMatrix','scale','isRenderEnabled','hidden','collisionType','decalType','playAmbient','useInstanceRenderData']:
                    if (f in src)!=(f in dst) or src.get(f)!=dst.get(f):source_errors.append(row['generated_name']+':'+f)
                translation=[0,0,0] if stage=='akina' else [4760.9279,0,0]
                if dst.get('position')!=[x+y for x,y in zip(src['position'],translation)]:source_errors.append(row['generated_name']+':position')
                source_details.append({'source_reference':row['source_reference'],'generated_name':row['generated_name'],'source_class':src['class'],'source_collisionType':src.get('collisionType'),'source_shape':src['shapeName']})
    check('8_source_dispositions_are_actual_noncolliding_distant_instances',not source_errors,source_errors)
    dispositions=ledger['source_scene_dispositions']
    check('all2448_source_records_explicitly_accounted',dispositions=={'active_original_source_records':2428,'unified_original_world_owners':12,'approved_inactive_distant_instances':8,'total_accounted_original_records':2448,'test_only_active_witness_records':1})
    check('repeat_record_consistent_actual_repeat_reported',repeat['actual_repeat_written'] is True and repeat['package_sha256']==repeat['repeat_package_sha256']==pkg['sha256'] and repeat['size_bytes']==pkg['size_bytes'] and repeat['pure_manifest_overlay_ledger_repeat_equal'] is True and repeat['temporary_directory_removed'] is True)
    for field,count in [('source_archives',13),('engine_code',39),('toolchain',21),('preparation_records',7)]:
        check(field+'_scope_count_retained',len(plan[field])==count)
        for row in plan[field]:
            if 'archive' in row:
                with zipfile.ZipFile(row['archive']) as z:b=z.read(row['member'])
                if hashlib.sha256(b).hexdigest()!=row['sha256'] or len(b)!=row['bytes']:raise RuntimeError('Frozen installed member changed')
            elif sha(row['path'])!=row['sha256']:raise RuntimeError('Frozen source/engine/tool/prep changed '+row['path'])
        check(field+'_actual_hashes_retained',True)
    discovery=load(Path(plan['sessions']['Observation'])/'discovery_after.local.json');protected=protected_snapshot(discovery)
    assert_protected(load(Path(plan['sessions']['Observation'])/'protected_after.local.json'),protected,plan['allowed_identical_byte_ini'])
    check('protected66_current_matches_closedObservation',len(protected['files'])==66)
    check('closed_profile_all_file_bytes_size_mtime_unchanged_duringQA',profile_before==fingerprints(current))
    check('completed_plan_unchanged_both_authorizations_consumed',sha(planpath)==plan_sha and plan['authorization']=={'Bootstrap':False,'Observation':False} and plan['launch_budget']=={'Bootstrap':0,'Observation':0})
    result={'status':'Passed strict static policy derivative verification; new native rendering outcome Unknown','checks':checks,'passed':sum(checks.values()),'total':len(checks),'failures':[],'details':details,'package_sha256':pkg['sha256'],'package_bytes':pkg['size_bytes'],'input_package_sha256':pkg['input_package_sha256'],'changed_runtime_members':changed,'active_classes':dict(classes),'source_details':source_details,'source_record_dispositions':dispositions,'closed_profile_file_count':len(profile_before),'closed_profile_snapshot':profile_before,'repeat_evidence':{'record':str(NEW/'repeat.local.json'),'record_sha256':sha(NEW/'repeat.local.json'),'reported_actual_repeat_sha256':repeat['repeat_package_sha256'],'scope':'Reviewed completed actual-repeat record consistent with first ZIP. Temporary repeat already removed; reviewer did not independently re-read its deleted bytes.'},'limits':['Policy excludes8sceneinstances; allassets retained. Do not call complete active original-stage scenery reproduction after this explicit policy.','Exact removed names and UUIDs are absent from all runtime text; arbitrary unproven engine dependencies cannot be invented from this scan.','Native cloud-file fix belongs to accepted previous package. New policy visual effect, remaining planes, culling and source-equivalent appearance remain Unknown until separately authorized observation.','OldP25Rwrapper expects11presentcandidates and oldpackagepin; it cannot be used unchanged for this derivative. Botholdauthorizations consumed.','No staging, launch, game/profile/install/source edit or additional cleanup performed.']}
    output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps({'passed':result['passed'],'total':result['total'],'package_sha256':pkg['sha256'],'changed':changed,'profile_files':len(profile_before),'report':str(output)},indent=2))
if __name__=='__main__':main()
