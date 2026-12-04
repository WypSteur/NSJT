import json,hashlib,pathlib
D=pathlib.Path(r'D:\NotSoJapanToge_Geodata\p40r6\independent01');r=json.loads((D/'r5_retention_start01.json').read_text());checks=[]
for row in r['checks']:
 p=pathlib.Path(row['path']);h=hashlib.sha256(p.read_bytes()).hexdigest();checks.append({'path':str(p),'expected_sha256':row['expected_sha256'],'actual_sha256':h,'passed':h==row['expected_sha256']})
result={'schema':'nsjt-p40r6-independent-r5-preservation-recheck/1','checks':checks,'passed':all(c['passed']for c in checks),'scope':'R5 final files/artifacts and pre-R6 snapshots; no new native acceptance'}
(D/'r5_retention_recheck01.json').write_text(json.dumps(result,indent=2)+'\n');print({'checks':len(checks),'passed':result['passed'],'failures':[c['path']for c in checks if not c['passed']]})
