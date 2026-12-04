"""Read-only exact duplicate and active-plan dependency review. No cleanup API."""
from pathlib import Path
import hashlib
import json
import os

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PLAN=ROOT/'reports/p25r_runtime01/plan.local.json'
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def walk(value):
    if isinstance(value,dict):
        for v in value.values():yield from walk(v)
    elif isinstance(value,list):
        for v in value:yield from walk(v)
    elif isinstance(value,str):yield value

def run():
    p=load(PLAN);plan_before=sha(PLAN)
    references={os.path.normcase(s) for s in walk(p) if ':\\' in s or ':/' in s}
    checks={};candidates=[]
    def check(k,v):
        checks[k]=bool(v)
        if not v:raise RuntimeError(k)
    wanted=[
        ('repeat_p25r_tree',ROOT/'build/p25r_combined/release02',ROOT/'build/p25r_combined/release01',set()),
        ('intermediate_p25_tree02',ROOT/'build/p25_combined/release02',ROOT/'build/p25_combined/release03',set()),
        ('intermediate_p25_tree01_duplicate_payloads_only',ROOT/'build/p25_combined/release01',ROOT/'build/p25_combined/release03',{'levels/not_so_japan_toge/mainLevel.lua'}),
    ]
    reference_hashes={}
    for label,old,new,preserve in wanted:
        om=load(old/'manifest.json');nm=load(new/'manifest.json')
        a={r['path']:r for r in om['files']};b={r['path']:r for r in nm['files']}
        check(label+'_exact_member_set',a.keys()==b.keys())
        actual={f.relative_to(old/'engineering_tree').as_posix():f for f in (old/'engineering_tree').rglob('*') if f.is_file()}
        check(label+'_actual_tree_set_matches_manifest',actual.keys()==a.keys())
        rows=[];kept=[]
        for name,f in sorted(actual.items()):
            st=f.stat();digest=sha(f)
            check_key='source_payloads'
            if digest!=a[name]['sha256'] or st.st_size!=a[name]['size_bytes']:raise RuntimeError(label+' actual payload mismatch '+name)
            target=new/'engineering_tree'/name
            if str(target) not in reference_hashes:reference_hashes[str(target)]=sha(target)
            if reference_hashes[str(target)]!=b[name]['sha256']:raise RuntimeError('Recovery source actual payload mismatch '+name)
            row={'path':str(f),'relative_member':name,'sha256':digest,'size_bytes':st.st_size,'mtime_ns':st.st_mtime_ns,'atime_ns':st.st_atime_ns,'recovery_source':str(target)}
            if name in preserve:
                kept.append(row)
            else:
                if digest!=reference_hashes[str(target)]:raise RuntimeError('Not actually duplicate '+str(f))
                if os.path.normcase(str(f)) in references:raise RuntimeError('Direct active plan path '+str(f))
                rows.append(row)
        check(label+'_all_disposable_actual_bytes_equal_recovery_source',True)
        check(label+'_no_disposable_actual_path_referenced_by_plan',all(os.path.normcase(r['path']) not in references for r in rows))
        if label.startswith('repeat'):
            check('retained_repeat_and_primary_zip_exact',sha(old/'not_so_japan_toge.zip')==sha(new/'not_so_japan_toge.zip')=='af2d3ce8992a2ffcb6f0a77af75b6f8c5fb238be5dc310ba27d8106c334e1e9d')
        candidates.append({'label':label,'directory':str(old/'engineering_tree'),'eligible_logical_file_bytes':sum(r['size_bytes'] for r in rows),'eligible_files':len(rows),'eligible_file_inventory':rows,'must_preserve_unique_files':kept,'all_metadata_registry_manifests_and_packages_policy':'Retain in place','active_native_scope_change_required':False,'fresh_full_tree_QA_replay':'Rehydrate before full-tree replay; original archived source/repeat QA stays retained'})
    check('active_plan_bytes_unchanged',sha(PLAN)==plan_before)
    result={'status':'Read-only candidate verification; no deletion or move performed','active_plan_sha256':plan_before,'checks':checks,'passed':sum(checks.values()),'total':len(checks),'candidates':candidates,'total_eligible_logical_bytes':sum(c['eligible_logical_file_bytes'] for c in candidates),'limits':['Logical bytes are measured, not guaranteed filesystem space reclamation. Recheck actual free capacity after any separately authorized cleanup.','No source archive, accepted baseline, current runtime candidate, canonical registry, code, unique log/evidence or approved profile is disposable.','A path not directly in plan arrays is not automatically disposable: current validate_build requires complete P25R release01 and accepted P25 release03 trees.','Do not hard-link immutable accepted inputs to mutable aliases without a separate mechanism review; in-place edits would affect every alias.']}
    out=HERE/'review.local.json'
    if out.exists():raise RuntimeError('Preserve existing review')
    out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'passed':result['passed'],'total':result['total'],'logical_bytes':result['total_eligible_logical_bytes'],'candidates':[{k:c[k] for k in ['label','eligible_files','eligible_logical_file_bytes']} for c in candidates]},indent=2))

if __name__=='__main__':run()
