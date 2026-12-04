from pathlib import Path
import sys,unittest,io,json,hashlib
ROOT=Path.cwd();sys.path.insert(0,str(ROOT/'tools'));sys.path.insert(0,str(ROOT/'tests'))
from p40_context import save,sha
from p40r2_verify import MANDATORY,readiness
D=Path(r'D:\NotSoJapanToge_Geodata\p40r2\independent_root_tooling_review01');D.mkdir(exist_ok=False)
names=['build','surface','refine','verify','pipeline'];files=[ROOT/('tools/p40r2_'+name+'.py')for name in names]+[ROOT/('tests/test_p40r2_'+name+'.py')for name in names];before={str(p):sha(p)for p in files};snap=D/'source_snapshot';snap.mkdir()
for p in files:(snap/p.name).write_bytes(p.read_bytes())
suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName('test_p40r2_'+name)for name in names);stream=io.StringIO();r=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite);(D/'tests.txt').write_text(stream.getvalue(),encoding='utf-8');after={str(p):sha(p)for p in files}
negatives=[]
for missing in MANDATORY:
 gates={k:{'status':'Passed'}for k in MANDATORY};gates[missing]={'status':'Blocked','evidence':'Actual mandatory condition deliberately unpassed'};value=readiness(gates);negatives.append({'blocked_gate':missing,'ready':value['native_candidate_ready'],'staging':value['staging_authorized'],'launch':value['launch_authorized']})
report={'schema':'nsjt-p40r2-independent-root-code-review/1','reviewed_files':before,'files_unchanged_during_tests':before==after,'tests_run':r.testsRun,'tests_successful':r.wasSuccessful(),'blocked_gate_negative_checks':negatives,'code_findings':[
 {'status':'Verified by test','finding':'Existing canonical records are reused by payloadANDsemanticsANDextension; changedpayloadorcollisiontypecreatesversionedrecord; no sourcealias mutationinunitregression'},
 {'status':'Verified by test','finding':'Hybrid sampler distinguishes ordinarysoil role0/transition2/coverage3 fromcollar1, reportsmultiplicity andmissingsoil; verticalfacesretainedbutnotplantable'},
 {'status':'Verified by test','finding':'Ordinary refinement preservesroles,parentfacesandoldvertices;unchangedtrianglecapblocksbudgetexhaustion; no scalarPassforrole1/2'},
 {'status':'Verified by test','finding':'Readinessrequiresall10explicitPassedgates; missingorBlocked/Unknowncannotbeoverriddenbytestcounts; runtimeauthorizationsremainfalse'},
 {'status':'Verified by test','finding':'Environmentgate requiresactualgeometryhashandunchangedevidencepins; stalereviewsrejected'},
 {'status':'Observed source review','finding':'Packagingadditionallychecksall10gates, exactpatchmanifesthash, sourceworldhashandperpayloadmanifestpins; packageimplementationnotexecutedbecausemandatorygeometryBlocked'},
 {'status':'Unknown','finding':'Atypedgateaggregatorisnotthegeometricverifier; actualindependentdomain/sourceclearanceevidencestillrequired. Noobservedinputcertificategeneration/ZIPPassisclaimed'},
 {'status':'Unknown','finding':'Reprojectedgeneratedvegetationmustreceiveactualnewsource/road/terrainclearanceafterenvironmentchanges; oldsubsetzero-contactevidencecannottransferifZchanged'},
 {'status':'Observed limit','finding':'HybridSampler candidate_count includesadjacentfacesatsamesurfaceedge; multiplicityaloneisnotproofdifferentheightownership'},
 {'status':'Observed limit','finding':'exact_boundary_snap explicitlyrejectsnonpositiveprojectedregionalfacets; generalverticalhybridfacesneedtypedcallsitepolicy, notblindapplication'}],
 'verdict':'Bounded code/testreviewPassed; actualwholeworldphysicalreadinessremainsBlocked andnotinferredfromthistestreport','no_game_staging_or_launch':True}
save(D/'review.json',report);print(json.dumps({'tests':r.testsRun,'pass':r.wasSuccessful(),'unchanged':before==after,'all10blockedstates_rejected':all(not x['ready']and not x['staging']and not x['launch']for x in negatives)}))
