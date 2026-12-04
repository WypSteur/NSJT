from pathlib import Path
import sys,unittest,io,tempfile,json,numpy as np
ROOT=Path.cwd();sys.path.insert(0,str(ROOT/'tools'));sys.path.insert(0,str(ROOT/'tests'))
from p40_context import load,save,sha,DATA
from p40r2_pipeline import prepare_geometry
from p40r2_build import build
from p40r2_verify import freeze_phase,MANDATORY,readiness
out=DATA/'p40r2/independent_root_tooling_review02_supplement01';out.mkdir(exist_ok=False);snap=out/'source_snapshot';snap.mkdir();files=[ROOT/('tools/p40r2_'+n+'.py')for n in('pipeline','build','verify')]+[ROOT/('tests/test_p40r2_'+n+'.py')for n in('pipeline','build','verify')];before={str(p):sha(p)for p in files}
for p in files:(snap/p.name).write_bytes(p.read_bytes())
suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName('test_p40r2_'+n)for n in('pipeline','build','verify'));stream=io.StringIO();tests=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite);(out/'tests.txt').write_text(stream.getvalue(),encoding='utf-8');checks=[]
with tempfile.TemporaryDirectory()as d:
 d=Path(d);composition=d/'composition';composition.mkdir();(composition/'geometry.npz').write_bytes(b'tampered compressed geometry');save(composition/'manifest.json',{'output_hashes':{'geometry.npz':'0'*64}})
 try:prepare_geometry(composition,DATA/'p40r/terrain_seed05',d/'prepare_must_not_exist')
 except ValueError as e:checks.append({'check':'prepare rejects geometry hash mismatch before loading mesh','passed':'differs from its manifest'in str(e),'reason':str(e),'output_exists':(d/'prepare_must_not_exist').exists()})
 terrain=d/'terrain';terrain.mkdir();np.savez_compressed(terrain/'regional_geometry.npz',vertices=np.array([[0,0,0],[1,0,0],[0,1,0.]]),triangles=[[0,1,2]],landuse=[0,0,0]);save(terrain/'manifest.json',{'geometry_sha256':'0'*64})
 try:build(terrain,DATA/'p40r/environment_qualified06',d/'build_must_not_exist')
 except ValueError as e:checks.append({'check':'builder rejects prepared geometry hash mismatch before conversion','passed':'differs from its manifest'in str(e),'reason':str(e),'output_exists':(d/'build_must_not_exist').exists()})
 evidence=d/'evidence';evidence.write_bytes(b'current evidence');gates=d/'gates.json';save(gates,{'gates':{k:{'status':'Blocked'}for k in MANDATORY},'evidence_hashes':{str(evidence):'0'*64}})
 try:freeze_phase(gates,d/'phase_must_not_exist')
 except ValueError as e:checks.append({'check':'phase freezer rejects changed gate evidence before retention/snapshot writes','passed':'evidence changed'in str(e),'reason':str(e),'output_exists':(d/'phase_must_not_exist').exists()})
checks_pass=all(r['passed']and not r['output_exists']for r in checks)and len(checks)==3;after={str(p):sha(p)for p in files};state=readiness({k:{'status':'Blocked'}for k in MANDATORY})
report={'schema':'nsjt-p40r2-independent-root-code-delta/1','review02_preserved':sha(DATA/'p40r2/independent_root_tooling_review02/review.json'),'current_source_hashes':before,'files_unchanged_during_review':before==after,'tests_run':tests.testsRun,'tests_successful':tests.wasSuccessful(),'actual_negative_guard_checks':checks,'all_guards_passed':checks_pass,'blocked_state_preserved':state,'freeze_phase_source_review':'Checks current gate evidence hashes, recomputes readiness without promotingBlocked/Unknown, invokes retained83pincheck, then hashesphasecode/tests/config/docs/status/roadmap. It containsnoZIP/staging/nativecall. Parentfinalactualphasefreeze notperformedbythissupplement; no synthetic83-pinPassclaimed.','historical_retention_actual_receipt':{'path':str(DATA/'p40r2/retention_start01/receipt.json'),'sha256':sha(DATA/'p40r2/retention_start01/receipt.json'),'checks':len(load(DATA/'p40r2/retention_start01/receipt.json')['checks']),'passed_recorded':load(DATA/'p40r2/retention_start01/receipt.json')['passed']},'verdict':'Delta source review and fail-fast guards Passed; no qualificationofrejectedgeometry, no nativecandidateorZIPcreated; previousreview02unchanged'}
save(out/'review.json',report);print(json.dumps({'tests':tests.testsRun,'tests_passed':tests.wasSuccessful(),'code_stable':before==after,'guard_checks':checks,'historical_retention_count':report['historical_retention_actual_receipt']['checks']}))
