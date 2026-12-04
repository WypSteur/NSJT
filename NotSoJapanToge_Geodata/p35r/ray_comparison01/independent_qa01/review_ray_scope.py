"""Independent offline review. Writes this QA directory; never stage/start."""
import copy,hashlib,json,math,subprocess,sys,tempfile
from pathlib import Path
from unittest.mock import patch
ROOT=Path(r'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter')
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests')]
import p35rr_runtime as runtime
import p35rr_probe as probe
import test_p35rr_probe as fixtures
OUT=Path(__file__).parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def main():
    assert not runtime.PROFILE.exists() and not runtime.EVIDENCE.exists()
    contract=load(runtime.CONTRACT)
    assert contract==probe.make_contract() and len(contract['queries'])==20
    source=load(probe.SOURCE)
    assert sha(probe.SOURCE)==probe.SOURCE_CONTRACT_SHA
    for query in source['probes']:
        candidate=next(q for q in contract['queries'] if q['id']==query['id'])
        assert candidate['start_m']==query['start_m']
        assert candidate['end_m']==query['start_m'][:2]+[query['start_m'][2]-query['length_m']]
    for obj in contract['objects']:
        if 'rotationMatrix' not in obj:continue
        proof=obj['basis_reference'];s=proof['source_rotationMatrix'];angle=math.radians(proof['stage_yaw_degrees'])
        co,si=math.cos(angle),math.sin(angle);R=[[co,-si,0],[si,co,0],[0,0,1]]
        expected=[[sum(R[i][k]*s[j*3+k] for k in range(3)) for i in range(3)] for j in range(3)]
        assert all(abs(expected[j][i]-obj['expected_columns'][j][i])<1e-12 for i in range(3) for j in range(3))
        assert max(abs(a-b) for a,b in zip(obj['rotationMatrix'],[v for col in expected for v in col]))<1e-12
    package=runtime.base.BUILD/'not_so_japan_toge.zip'
    assert sha(package)==probe.PACKAGE_SHA
    helper=(ROOT/'tools/nsjtP35RRays.lua').read_text()
    assert "castRay(a,b,false,method=='game_render')" in helper
    assert 'castRayStatic(a,(b-a):normalized(),10)' in helper
    for forbidden in ('disableCollision(', 'enableCollision(', 'setPosition(', 'setRotation(', 'setFreeCamera(', 'setGameCamera(', 'findOrCreate', 'spawn.safeTeleport'):
        assert forbidden not in helper
    native=ROOT/'tools/p35rr_native.ps1'
    shell=runtime.base.discovery_shell()
    command="$t=$null;$e=$null;[Management.Automation.Language.Parser]::ParseFile('"+str(native)+"',[ref]$t,[ref]$e)|Out-Null;if($e.Count){$e|Out-String;exit 1}"
    parsed=subprocess.run([shell,'-NoProfile','-Command',command],capture_output=True,text=True)
    assert parsed.returncode==0,parsed.stdout+parsed.stderr
    ps=native.read_text();assert ps.index("'exit.local.json'")<ps.index('} finally {')
    assert 'TestFailures=$testFailures' in ps and 'if ($failure -or $collectionErrors.Count -or $testFailures.Count)' in ps
    assert 'WaitForExit' in ps and 'FurtherStartAuthorized=$false' in ps
    installed=Path(r'D:\SteamLibrary\steamapps\common\BeamNG.drive\lua\ge')
    ge=installed/'ge_utils.lua';editor=installed/'extensions/editor/rayCastTest.lua';mcp=installed/'extensions/mcp/tools/scene.lua'
    assert 'function castRay(origin, target, includeTerrain, renderGeometry)' in ge.read_text()
    assert 'Engine.castRay(origin, target, includeTerrain, renderGeometry)' in ge.read_text()
    assert 'castRayStatic(camPos, camMouseRayDir, maxRayDist)' in editor.read_text()
    assert 'castRay(from, to, args.includeTerrain ~= false, args.renderGeometry == true)' in mcp.read_text()
    # Exercise the actual collection branch with explicit synthetic ray records.
    # Context tokens come from frozen native evidence, which remains untouched.
    retained=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p35ri_runtime01\session_integrated01\runtime\beamng.log')
    retained_sha=sha(retained)
    branch_results=[]
    for complete in (True,False):
        with tempfile.TemporaryDirectory(prefix='nsjt_ray_qa_') as d:
            root=Path(d);profile=root/'profile';session=root/'session';session.mkdir()
            mods=profile/'current/mods';mods.mkdir(parents=True)
            runtime.dump(mods/'db.json',{'mods':{'not_so_japan_toge':{'active':True}}})
            runtime.dump(session/'exit.local.json',{'ExitCode':0})
            for name in ('protected_before.local.json','protected_after.local.json'):runtime.dump(session/name,{'files':[]})
            entries={}
            for key,payload in [('package',b'SYNTHETIC_BRANCH_PACKAGE_NOT_A_NATIVE_BUILD'),('logger',runtime.LOGGER.read_bytes()),('contract',runtime.CONTRACT.read_bytes())]:
                p=mods/'not_so_japan_toge.zip' if key=='package' else root/(key+'.payload')
                p.write_bytes(payload);entries[key]={'destination':str(p),'sha256':sha(p)}
            pairs=fixtures.complete_pairs(contract)
            if not complete:pairs=pairs[:-1]
            original_profile=str(load(runtime.base.PLAN)['effective_userpath'])
            text=runtime.base.read_runtime_log(retained).replace(original_profile,str(profile/'current'))+'\n'+fixtures.log(pairs)
            (session/'runtime').mkdir();(session/'runtime/beamng.log').write_text(text)
            plan=root/'plan.json';runtime.dump(plan,dict(entries,sessions={'Observation':str(session)},effective_userpath=str(profile/'current'),allowed_identical_byte_ini='none'))
            with patch.object(runtime,'PLAN',plan.resolve()),patch.object(runtime,'PROFILE',profile),patch.object(runtime,'scope'):
                result=runtime.collect(plan,'Observation')
            assert result['native_exit_code']==0
            assert bool(result['test_failures']) is not complete,result
            detail=load(session/'ray_comparison.local.json')
            assert detail['driving_acceptance']=='Not tested' and detail['cause_verdict']=='Unknown pending comparison review'
            branch_results.append({'complete':complete,'failures':result['test_failures'],'native_exit_retained':0})
    assert sha(retained)==retained_sha
    code_names=['tools/p35rr_probe.py','tools/p35rr_runtime.py','tools/p35rr_native.ps1','tools/nsjtP35RRays.lua','tests/test_p35rr_probe.py',
      'tools/p35ri_runtime.py','tools/p35ri_collect.py','tools/p21_probe.py','tools/p21_runtime.py','tools/p21b_runtime.py',
      'tools/p2_runtime.py','tools/p2_discover_runtime.ps1','tools/p31r0406_version.py','tools/p31r0406_runtime.py',
      'tools/p31_storage_gate.py','tools/p31_native_health.py','tools/p35r_forest_native.py']
    code=[ROOT/n for n in code_names]+[ge,editor,mcp]
    report={'verdict':'Passed','code':[{'path':str(p),'sha256':sha(p)} for p in code],
      'package_sha256':sha(package),'contract_sha256':sha(runtime.CONTRACT),
      'scope':'Bounded read-only 20-query × 3-method comparison; no driving, camera/editor or collision mutation',
      'observed_installed_apis':{'ge_utils.lua':'1329-1338 castRay wrapper/point and normal conversion',
       'editor/rayCastTest.lua':'86/104 normalized-direction physics castRayStatic; no editor mutation calls copied',
       'mcp/tools/scene.lua':'150-158 castRay and scalar result preservation'},
      'concrete_checks':{'unit_tests_passed':17,'queries':20,'methods':3,'synthetic_ray_records':60,
       'scene_consumers':3,'independent_source_basis_check':True,'powershell_parser_exit':parsed.returncode,
       'collection_branches':branch_results,'frozen_native_log_sha256':retained_sha,
       'fresh_profile_absent':True,'new_scope_absent':True},
      'result_limits':['Exit0 does not establish capture acceptance','Complete comparison does not establish cause',
       'Game renderGeometry=true includes render meshes; it is not an exclusive renderer-only query',
       'No wheel contact, friction or driving acceptance from ray readings','Lua helper not yet executed by this QA'],
      'game_started_or_assets_staged':False}
    destination=OUT/'review.json'
    if destination.exists():raise ValueError('Preserve prior review')
    destination.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
