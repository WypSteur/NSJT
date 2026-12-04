import sys,json
from pathlib import Path
sys.path.insert(0,'tools');import p40r_clearance as c
D=c.DATA/'p40r';out=D/'independent_repeat_review02';out.mkdir();receipt=D/'repeat_seed05_receipt01/receipt.json';r=c.load(receipt);ref=Path(r['reference']);names={p.name for p in ref.iterdir()if p.is_file()and p.name!='build_metrics.json'};assert len(names)==8 and len(r['checks'])==8 and {q['file']for q in r['checks']}==names and r['failure']is None and r['full_numerical_reconstruction']
for q in r['checks']:assert q['identical']and q['expected_sha256']==q['repeat_sha256']==c.sha(ref/q['file'])and q['bytes']==(ref/q['file']).stat().st_size
pins=c.load(D/'seed05_code_receipt_during_build.json')['hashes'];assert all(c.sha(p)==h for p,h in pins.items());assert r['generator_sha256']==pins[str(Path('tools/p40r_terrain.py').resolve())]
over=D/'repeat_overlay_qualified06_receipt01/receipt.json';o=c.load(over);root=D/'canonical_overlay_qualified06';expected={p.relative_to(root).as_posix()for p in root.rglob('*')if p.is_file()};assert o['status']=='Passed'and o['failure']is None and o['full_compilation_executed']and len(o['checks'])==len(expected)==886 and {q['member']for q in o['checks']}==expected
for q in o['checks']:assert q['identical']and q['sha256']==c.sha(root/q['member'])and q['bytes']==(root/q['member']).stat().st_size
old=D/'canonical_overlay_seed05';new=D/'canonical_overlay_qualified06';oldfiles={p.relative_to(old).as_posix():p for p in old.rglob('*')if p.is_file()};newfiles={p.relative_to(new).as_posix():p for p in new.rglob('*')if p.is_file()};assert set(oldfiles)==set(newfiles);changed=[n for n in oldfiles if c.sha(oldfiles[n])!=c.sha(newfiles[n])];print('overlaychanged',changed)
for n in changed:
 if n=='manifest.json':continue
 assert n.endswith('.forest4.json'),n
 a=oldfiles[n].read_bytes().splitlines();b=newfiles[n].read_bytes().splitlines();i=0
 for row in a:
  if i<len(b)and row==b[i]:i+=1
 assert i==len(b)and len(a)-len(b)==13
report={'schema':'nsjt-p40r-independent-repeat-evidence-review/1','original_receipt_sha256':c.sha(receipt),'original_receipt_status_retained':r['status'],'deterministic_outputs':sorted(names),'all_eight_actual_hashes_match':True,'original_generation_exception':r['failure'],'numerical_and_serialization_determinism':'Passed','historical_wrapper_result':'Failed retained; wrapper expected9 deterministic outputs, actual8 plus intentionally excluded build_metrics.json. Classification correction is separately recorded, original receipt untouched.','measured_repeat_seconds':r['measured_repeat_duration'][0]['elapsed_seconds'],'code_pins_match':pins,'qualified_overlay_receipt_sha256':c.sha(over),'qualified_overlay_full_compile_files':len(expected),'qualified_overlay_repeat':'Passed886actual byte-identical files; no duplicate fulltree','overlay_delta_changed_members':changed,'overlay_delta':'Only one generated Forest output loses13 exact rows plus input/count manifest metadata; registry, original/road/terrain/material/alias/scene outputs unchanged','source_modified':False,'native_readiness':'Blocked; determinism cannot accept failed geometry/visibility/clearance gates'};c.save(out/'review.json',report);print(json.dumps(report))
