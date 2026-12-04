from pathlib import Path
import sys,json
root=Path(r'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter');sys.path.insert(0,str(root/'tools'))
import p35r2_contract as c
import p35r2_runtime as r
p=Path(r'D:\NotSoJapanToge_Geodata\p35r2\camera_review02\final_review.json')
assert c.sha(p)=='3a42a160744135194c717e5268bde392000a1d399e0852f4570f52589a255dc6',c.sha(p)
review=c.load(p);r.check_retention(review['files']);report=c.load(r.QA)
report['independent_camera_review']={'path':str(p),'sha256':c.sha(p),'verdict':review['verdict']}
by={row['path']:row for row in report['installed_code']}
for row in review['files']:
    path=Path(row['path'])
    if path.is_relative_to(r.EXE.parents[1]/'lua'):
        by[str(path)]={'path':str(path),'sha256':row['sha256']}
report['installed_code']=list(by.values())
report['limitations']+=review['limitations']
r.dump(r.QA,report);r.validate_qa()
print(json.dumps({'final_receipt':str(r.QA),'sha256':c.sha(r.QA),'installed_code_count':len(by),'camera_review_sha256':c.sha(p)}))

