"""Independent deterministic-output comparison; no build/runtime writes."""
import argparse
import hashlib
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent
def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def records(base):return {p.relative_to(base).as_posix():sha(p) for p in base.rglob('*') if p.is_file()}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('accepted',type=Path);parser.add_argument('repeat',type=Path);args=parser.parse_args()
    a=records(args.accepted);b=records(args.repeat)
    missing=sorted(set(a)-set(b));extra=sorted(set(b)-set(a));changed=sorted(p for p in set(a)&set(b) if a[p]!=b[p])
    result={'verdict':'Passed exact deterministic repeat' if not(missing or extra or changed) else 'Repeat mismatch','accepted':str(args.accepted),'repeat':str(args.repeat),'accepted_files':len(a),'repeat_files':len(b),'missing':missing,'extra':extra,'changed':changed,'all_files_identical':a==b,'accepted_manifest_sha256':sha(args.accepted/'manifest.json'),'repeat_manifest_sha256':sha(args.repeat/'manifest.json'),'independent_source_QA_report_sha256':sha(OUT/'results_release03.local.json'),'scope':'Static filesystem/hash comparison only; no native, profile or build mutation'}
    (OUT/'repeat_review.local.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,indent=2))
    if a!=b:raise SystemExit(1)
