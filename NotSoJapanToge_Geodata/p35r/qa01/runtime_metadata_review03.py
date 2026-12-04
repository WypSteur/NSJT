"""Rebind a reviewed, metadata-only fresh evidence scope; no native operations."""
import hashlib,json
from pathlib import Path
ROOT=Path(r'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter')
QA=Path(__file__).parent
def sha(raw):return hashlib.sha256(raw).hexdigest()
old=json.loads((QA/'runtime_review02.json').read_text());old_code={r['path']:r['sha256'] for r in old['code']}
runtime=ROOT/'tools/p35r_runtime.py';native=ROOT/'tools/p35r_native.ps1'
data=runtime.read_bytes()
assert data.count(b'p35r_forest02')==1 and data.count(b'runtime_review03.json')==1
restored=data.replace(b'p35r_forest02',b'p35r_forest01').replace(b'runtime_review03.json',b'runtime_review02.json')
assert sha(restored)==old_code[str(runtime)]
data=native.read_bytes();assert data.count(b'p35r_forest02')==1
assert sha(data.replace(b'p35r_forest02',b'p35r_forest01'))==old_code[str(native)]
for path,h in old_code.items():
    if path not in (str(runtime),str(native)):assert sha(Path(path).read_bytes())==h
build=Path(r'D:\NotSoJapanToge_Geodata\p35r\forest05')
assert sha((build/'nsjt_p35r_forest.zip').read_bytes())==old['package_sha256']
assert sha((build/'manifest.json').read_bytes())==old['manifest_sha256']
assert not Path(r'D:\NotSoJapanToge_Runtime\forest_rotation01').exists()
partial=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p35r_forest01')
assert {p.name for p in partial.iterdir()}=={'discovery.local.json'}
report=dict(old)
report['code']=[{'path':r['path'],'sha256':sha(Path(r['path']).read_bytes())} for r in old['code']]
report['scope_revision']={'change':'Metadata only: fresh evidence p35r_forest02 and runtime_review03 binding',
  'prior_review':str(QA/'runtime_review02.json'),'prior_review_sha256':sha((QA/'runtime_review02.json').read_bytes()),
  'partial_readonly_discovery_preserved':str(partial/'discovery.local.json'),
  'partial_discovery_sha256':sha((partial/'discovery.local.json').read_bytes()),
  'restored_code_hashes_match_previous_review':True,'profile_created':False,'staged_or_launched':False}
destination=QA/'runtime_review03.json'
if destination.exists():raise ValueError('Preserve prior review; require fresh QA output')
destination.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
