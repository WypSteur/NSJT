import json,hashlib,pathlib
O=pathlib.Path(r'D:\NotSoJapanToge_Geodata\p40r7\independent01');receipt=pathlib.Path(r'D:\NotSoJapanToge_Geodata\p40r6\final_verification01\receipt.json')
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
r=json.loads(receipt.read_text());expected=dict(r['files']);expected.update({x['path']:x['actual_current_sha256']for x in r['retained_checks']});expected[str(receipt)]=sha(receipt);checks=[]
for p,h in expected.items():
 actual=sha(p);checks.append({'path':p,'expected_sha256':h,'actual_sha256':actual,'passed':h==actual})
report={'schema':'nsjt-p40r7-independent-retention-start/1','previous_receipt':str(receipt),'previous_receipt_sha256':expected[str(receipt)],'checks':checks,'passed':all(c['passed']for c in checks),'scope':'R6 final files and retained CURRENT refs before R7 additive status; no source/native claim beyond exact pins'}
(O/'r6_retention_start01.json').write_text(json.dumps(report,indent=2)+'\n');print({'checks':len(checks),'passed':report['passed'],'failures':[c['path']for c in checks if not c['passed']]})
