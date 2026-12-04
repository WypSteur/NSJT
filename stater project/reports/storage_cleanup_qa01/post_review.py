"""Read-only post-prune independent keeper/absence/metadata integrity review."""
import hashlib
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    out=HERE/'post_cleanup_review.local.json'
    if out.exists():raise RuntimeError('Preserve previous review')
    own=load(HERE/'review.local.json');base=ROOT/'reports/storage_cleanup01'
    proposed=load(base/'deletion_candidates.local.json');execution=load(base/'execution.local.json')
    planpath=Path(proposed['protected_runtime_plan']);plan=load(planpath)
    checks={};details={}
    def check(k,v,detail=None):
        checks[k]=bool(v)
        if detail is not None:details[k]=detail
        if not v:raise RuntimeError(k)
    rows=proposed['files'];expected={r['path']:r for r in rows};deleted={r['path']:r for r in execution['DeletedFiles']}
    check('clean_exact6075_execution_ledger',execution['Failure'] is None and execution['DeletedFileCount']==len(execution['DeletedFiles'])==len(deleted)==len(expected)==6075 and deleted==expected)
    check('every_exact_target_absent',all(not Path(r['path']).exists() for r in rows))
    keepers={r['retained_copy']:(r['sha256'],r['size_bytes']) for r in rows}
    for p,(digest,size) in keepers.items():
        f=Path(p)
        if not f.is_file() or f.stat().st_size!=size or sha(f)!=digest:raise RuntimeError('Keeper actual mismatch '+p)
    check('all4051_kept_copies_actualsha_and_size',len(keepers)==4051)
    unique=[r for c in own['candidates'] for r in c['must_preserve_unique_files']]
    check('unique_old_mainLevel_sha_size_mtime_exact',len(unique)==1 and all(Path(r['path']).is_file() and sha(r['path'])==r['sha256'] and Path(r['path']).stat().st_size==r['size_bytes'] and Path(r['path']).stat().st_mtime_ns==r['mtime_ns'] for r in unique),unique)
    check('active_runtime_plan_actualhash_unchanged',sha(planpath)==own['active_plan_sha256']==proposed['protected_runtime_plan_sha256'] and execution['RuntimePlanUnchanged'] is True)
    check('observation_still_unarmed_unused',plan['authorization']=={'Bootstrap':False,'Observation':False} and plan['launch_budget']['Observation']==0 and not Path(plan['sessions']['Observation']).exists())
    current=Path(plan['effective_userpath']);mods=current/'mods'
    check('no_observation_staging_or_loose_override',{f.name for f in mods.iterdir()}=={'db.json'} and load(mods/'db.json')['mods']=={} and not Path(plan['package']['destination']).exists() and not Path(plan['logger']['destination']).exists() and not (current/'levels').exists() and not (current/'lua').exists())
    check('generated_package_and_helper_actualpins',sha(plan['package']['path'])==plan['package']['sha256'] and sha(plan['logger']['path'])==plan['logger']['sha256'])
    before_sizes={r['path']:r for r in load(base/'project_sizes.local.json')};metadata=[]
    final=ROOT/'build/p25_combined/release03'
    for rel,manifest_count in [('build/p25_combined/release01',14),('build/p25_combined/release02',14),('build/p25r_combined/release02',17)]:
        folder=ROOT/rel;before=before_sizes[str(folder)];removed=[r for r in rows if Path(r['path']).is_relative_to(folder)]
        remaining=[f for f in folder.rglob('*') if f.is_file()]
        check(rel+'_remaining_count_and_bytes_exact',len(remaining)==before['files']-len(removed) and sum(f.stat().st_size for f in remaining)==before['bytes']-sum(r['size_bytes'] for r in removed))
        for child,count in [('manifests',manifest_count),('source_metadata',43)]:
            fs=[f for f in (folder/child).rglob('*') if f.is_file()]
            check(rel+'_'+child+'_all_expected_files_retained',len(fs)==count)
            for f in fs:
                metadata.append({'path':str(f),'size_bytes':f.stat().st_size,'sha256':sha(f)})
                if child=='source_metadata':
                    kept=final/child/f.relative_to(folder/child)
                    if not kept.is_file() or sha(kept)!=sha(f):raise RuntimeError('Source metadata keeper mismatch '+str(f))
        check(rel+'_all_source_metadata_matches_accepted_kept_copy',True)
        check(rel+'_canonical_registry_identities_unchanged',sha(folder/'registry.json')=='56da9665c522a09bb765d00e2291a016e913a7f85574f7d028acecc1787270f7' and len(load(folder/'registry.json')['resources'])==1964)
        check(rel+'_manifest_retained_parseable',len(load(folder/'manifest.json')['files']) in [2025,2026])
        if 'p25r_' in rel:check('repeat_package_retained_pinned_sha',sha(folder/'not_so_japan_toge.zip')=='af2d3ce8992a2ffcb6f0a77af75b6f8c5fb238be5dc310ba27d8106c334e1e9d')
    check('all4036851412_logicalbytes_recorded',int(execution['LogicalDeletedBytes'])==4036851412)
    check('no_recursive_directory_deletion_recorded',execution['NoRecursiveDirectoryDeletion'] is True)
    result={'status':'Post-cleanup independent review Passed; Observation remains separate and unarmed','checks':checks,'passed':sum(checks.values()),'total':len(checks),'failures':[],'details':details,'retained_copy_count':len(keepers),'retained_metadata_fingerprints':metadata,'execution_record_sha256':sha(base/'execution.local.json'),'execution_CFreeBytesBefore':execution['CFreeBytesBefore'],'execution_CFreeBytesAfter':execution['CFreeBytesAfter'],'limits':['Disk free capacity is dynamic; numbers describe execution sampling times.','Rehydrate disposed duplicate materializations before replaying archived full-tree repeat QA. Exact mappings/mtime and kept bytes remain.','The parent separately runs complete current runtime source/engine/retention/toolchain/preparation closure.','Initial generic17manifest assumption for oldintermediate builds was corrected to their14manifests, consistent with exact pre/post counts; no cleanup loss was observed.','No source mutation, staging, game launch, runtime-plan edit or additional cleanup performed by reviewer.']}
    out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps({'passed':result['passed'],'total':result['total'],'keepers':len(keepers),'metadata':len(metadata),'report':str(out)},indent=2))
if __name__=='__main__':main()
