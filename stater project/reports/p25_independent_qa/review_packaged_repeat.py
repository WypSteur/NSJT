"""Independently repeat pure assembly in memory and verify both actual ZIPs."""
import hashlib
import json
from pathlib import Path
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).parent
sys.path.insert(0,str(ROOT/'tools'))
import p25_build
from p22_registry import canonical_bytes
from p22_import import json_bytes

BUILD=ROOT/'build/p25_combined/release03'
CACHE=ROOT/'build/p25_assets/release01'
REPEAT=ROOT/'reports/p25_release/repeat_not_so_japan_toge.zip'
def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def load(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))

qa_path=OUT/'results_release03.local.json';qa_before=sha(qa_path)
reported=load(ROOT/'reports/p25_release/repeat.local.json');manifest=load(BUILD/'manifest.json')
checks={}
def check(name,condition):
    checks[name]=bool(condition)
    if not condition:raise RuntimeError(name)

check('root_repeat_record_matches_frozen_candidate_and_qa',reported['manifest_sha256']==sha(BUILD/'manifest.json') and reported['registry_sha256']==sha(BUILD/'registry.json') and reported['qa_sha256']==qa_before)
actual_zip=BUILD/'not_so_japan_toge.zip'
actual_sha=sha(actual_zip);repeat_sha=sha(REPEAT)
check('actual_both_zip_bytes_share_pinned_hash',actual_sha==repeat_sha==reported['package_sha256']==reported['repeat_package_sha256']=='60bcd9ecf0e97fb04d30252eb7cdf37f659c3770752b603bd8240f97c492b912')
check('actual_zip_pinned_size',actual_zip.stat().st_size==REPEAT.stat().st_size==571784205)
with zipfile.ZipFile(actual_zip) as archive:
    expected={r['path']:r for r in manifest['files']}
    check('actual_zip_exact2025_member_set',len(archive.namelist())==len(set(archive.namelist()))==len(expected)==2025 and set(archive.namelist())==set(expected))
    check('actual_zip_payloads_match_final_manifest',all(hashlib.sha256(archive.read(member)).hexdigest()==row['sha256'] and archive.getinfo(member).file_size==row['size_bytes'] for member,row in expected.items()))

# The independent reviewer repeats assembly from the pinned source/cache rather
# than treating the coordinator's booleans as independent proof. No output tree.
repeated=p25_build.compile_all(CACHE)
check('independent_repeat_runtime_payload_set_exact',set(repeated['files'])=={r['path'] for r in manifest['files']})
check('independent_repeat_every_payload_hash_exact',all(hashlib.sha256(repeated['files'][r['path']]).hexdigest()==r['sha256'] and len(repeated['files'][r['path']])==r['size_bytes'] for r in manifest['files']))
check('independent_repeat_manifest_bytes_exact',json_bytes(repeated['manifest'])==(BUILD/'manifest.json').read_bytes())
check('independent_repeat_registry_bytes_exact',canonical_bytes(repeated['registry'].to_dict())+b'\n'==(BUILD/'registry.json').read_bytes())
actual_reports={p.stem:p.read_bytes() for p in (BUILD/'manifests').glob('*.json')}
check('independent_repeat_all_report_names_and_bytes_exact',{key:json_bytes(value) for key,value in repeated['reports'].items()}==actual_reports)
metadata_root=BUILD/'source_metadata/akagi'
actual_metadata={p.relative_to(metadata_root).as_posix():p.read_bytes() for p in metadata_root.rglob('*') if p.is_file()}
check('independent_repeat_all_source_metadata_names_and_bytes_exact',repeated['metadata']==actual_metadata)
check('59check_source_QA_report_retained_unchanged',sha(qa_path)==qa_before)
result={'verdict':'Passed independently repeated static assembly and actual ZIP verification; native compatibility Unknown','checks':checks,'checks_passed':sum(checks.values()),'checks_total':len(checks),'manifest_sha256':sha(BUILD/'manifest.json'),'registry_sha256':sha(BUILD/'registry.json'),'source_QA_report_sha256':qa_before,'root_repeat_record_sha256':sha(ROOT/'reports/p25_release/repeat.local.json'),'package_sha256':actual_sha,'repeat_zip_sha256':repeat_sha,'package_size_bytes':actual_zip.stat().st_size,'runtime_payloads':len(repeated['files']),'runtime_payload_bytes':sum(len(b) for b in repeated['files'].values()),'reports':len(repeated['reports']),'metadata_files':len(actual_metadata),'limitations':['Assembly was repeated in memory from the preserved accepted Akina tree and hash-verified Akagi cache; no additional full output tree was written.','Actual repeat ZIP exists and hashes identically. The source611DAE and69337forest comparison remains separately frozen in results_release03.local.json.','No staging, launch, profile/plan/source/code/installation edits performed; not runtime authorization or native acceptance.']}
(OUT/'packaged_repeat_review.local.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result,indent=2))
