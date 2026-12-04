import json, hashlib, pathlib, sys
root=pathlib.Path(r'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter')
out=pathlib.Path(r'D:\NotSoJapanToge_Geodata\p40r6\independent01')
prior=pathlib.Path(r'D:\NotSoJapanToge_Geodata\p40r5\final_verification01\receipt.json')
def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
r=json.loads(prior.read_text()); checks=[]
for p,h in r['files'].items():
    actual=sha(p); checks.append({'path':p,'expected_sha256':h,'actual_sha256':actual,'passed':h==actual})
for row in r['retained_checks']:
    p=row['path']; h=row['actual_current_sha256']; actual=sha(p)
    checks.append({'path':p,'expected_sha256':h,'actual_sha256':actual,'passed':h==actual})
result={'schema':'nsjt-p40r6-independent-r5-preservation/1','previous_receipt':str(prior),'previous_receipt_sha256':sha(prior),'checks':checks,'passed':all(c['passed'] for c in checks),'scope':'R5 final files and retained current snapshots; no new native/source claim'}
(out/'r5_retention_start01.json').write_text(json.dumps(result,indent=2)+'\n')
print({'checks':len(checks),'passed':result['passed'],'failures':[r['path'] for r in checks if not r['passed']]})
