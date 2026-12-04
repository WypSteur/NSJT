"""Independent bounded runtime-boundary review; never stages or starts BeamNG."""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import p25r_runtime as r

def main():
    result={'scope':'Independent static/read-only runtime safety review; no game/staging','checks':{},'details':{}}
    def check(k,v,detail=None):
        result['checks'][k]=bool(v)
        if detail is not None:result['details'][k]=detail
    p=r.load(r.PLAN);before=r.PLAN.read_bytes()
    check('fresh_root_absent',not r.target_profile().exists())
    check('all_start_budgets_unapproved_zero',p['authorization']=={'Bootstrap':False,'Observation':False} and p['launch_budget']=={'Bootstrap':0,'Observation':0})
    check('exact_suppression_flags_and_Bin64',p['argv']==['-userpath',str(r.target_profile()),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener'] and Path(p['cwd'])==Path(p['executable']).parent and Path(p['cwd']).name=='Bin64')
    check('visual_only_no_diagnostic_placement',p['visual_only'] is True and p['diagnostic_placement_scope']==[] and p['original_zip_runtime_dependency'] is False)
    preflight=r.preflight(r.PLAN,'Bootstrap')
    check('actual_bootstrap_preflight_readonly_unapproved',preflight['authorized'] is False and preflight['launch_budget']==0 and preflight['staged_or_launched'] is False)
    check('preflight_plan_bytes_and_profile_unchanged',before==r.PLAN.read_bytes() and not r.target_profile().exists())
    with patch.object(r,'verify_scope'),patch.object(r,'validate_build',return_value=r.load(r.BUILD/'package.local.json')):
        try:r.preflight(r.PLAN,'Observation')
        except ValueError as e:check('actual_observation_rejects_absent_reviewed_bootstrap','Bootstrap coordinator evidence review' in str(e),str(e))
        else:check('actual_observation_rejects_absent_reviewed_bootstrap',False)
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        a={'schema':'nsjt-p25r-approval-1','approved':True,'phases':list(r.PHASES),'profile':str(r.target_profile()),'package_sha256':p['package']['sha256'],'diagnostic_sha256':p['logger']['sha256'],'diagnostic_placement_scope':[]}
        active=copy.deepcopy(p);active['authorization']['Bootstrap']=True;active['launch_budget']['Bootstrap']=1
        ap=Path(tmp)/'approval.json'
        def save(a):
            ap.write_text(json.dumps(a),encoding='utf-8');active['approval_record']=str(ap);active['approval_record_sha256']=r.sha(ap)
        save(a);r.verify_approval(active,'Bootstrap')
        check('pure_approval_validator_accepts_exact_new_scope',True)
        failures=0
        for field,bad in [('schema','nsjt-p25-approval-1'),('profile',str(Path(p['profile']).parent/'combined01')),('package_sha256','0'*64),('diagnostic_sha256','0'*64),('diagnostic_placement_scope',['akagi_default']),('phases',['Bootstrap'])]:
            changed=copy.deepcopy(a);changed[field]=bad;save(changed)
            try:r.verify_approval(active,'Bootstrap')
            except ValueError:failures+=1
        check('rejects_old_or_different_approval_all6_cases',failures==6)
    shell=shutil.which('powershell') or shutil.which('pwsh')
    if not shell:raise RuntimeError('PowerShell unavailable; cannot claim wrapper rejection test')
    rejected=subprocess.run([shell,'-NoProfile','-File',str(ROOT/'tools/p25r_native.ps1'),'-Phase','Bootstrap'],capture_output=True,text=True)
    check('actual_wrapper_without_approval_rejects_before_mutation',rejected.returncode!=0 and 'Renewed explicit approval' in rejected.stdout+rejected.stderr and before==r.PLAN.read_bytes() and not r.target_profile().exists() and not Path(p['sessions']['Bootstrap']).exists())
    parse_code="$t=$null; $e=$null; [System.Management.Automation.Language.Parser]::ParseFile($args[0],[ref]$t,[ref]$e) | Out-Null; if($e.Count){$e|ForEach-Object{Write-Output $_};exit 1}"
    # PowerShell -Command script arguments are positional only when using an
    # explicit script block; use a single-quoted verified path for this parser.
    target=str(ROOT/'tools/p25r_native.ps1').replace("'","''")
    command="$t=$null; $e=$null; [System.Management.Automation.Language.Parser]::ParseFile('"+target+"',[ref]$t,[ref]$e) | Out-Null; if($e.Count){$e|ForEach-Object{Write-Output $_};exit 1}"
    parsed=subprocess.run([shell,'-NoProfile','-Command',command],capture_output=True,text=True)
    check('native_PowerShell_parser_no_errors',parsed.returncode==0,parsed.stdout+parsed.stderr)
    wrapper=(ROOT/'tools/p25r_native.ps1').read_text(encoding='utf-8')
    check('one_StartProcess_and_budget_consume_before_staging',wrapper.count('Start-Process')==1 and wrapper.index('$plan.authorization.$Phase=$false')<wrapper.index('[IO.File]::Copy($plan.package.path,$zipDest,$false)')<wrapper.index('Start-Process'))
    check('exit_evidence_before_optional_memory_reporting',wrapper.index("'exit.local.json'")<wrapper.index("'process_memory.local.json'"))
    helper=r.LOGGER.read_text(encoding='utf-8')
    executable='\n'.join(line for line in helper.splitlines() if not line.lstrip().startswith('--'))
    forbidden=['safeTeleport(','setPosition(','setField(','setHidden(','setValue(','createObject(','queueLuaCommand(','startCapture(','setGpuTimingOverlayVisible(']
    check('helper_executable_code_no_scene_camera_material_or_profile_setters',not any(s in executable for s in forbidden))
    check('helper_one_shot_ordered_view_gate_and_explicit_unknown',all(s in helper for s in ['used[label]','map overview must be first','close map observation required before 3D','missing views stay Unknown','Single manual snapshot while console is open']))
    production=(r.BUILD/'engineering_tree/levels/not_so_japan_toge/mainLevel.lua').read_text(encoding='utf-8')
    check('diagnostic_helper_not_autoloaded_by_production_controller','nsjtP25rVisual' not in production)
    check('exact11_pinned_visual_candidates',len(r.load(r.PREP/'visual_contracts.local.json')['candidates'])==11)
    check('manual_review_still_required_for_visual_and_native_error_acceptance','Unknown until image/view/human review' in Path(r.__file__).read_text(encoding='utf-8') and 'Unknown until preserved log review' in Path(r.__file__).read_text(encoding='utf-8'))
    result['passed']=sum(result['checks'].values());result['total']=len(result['checks']);result['failures']=[k for k,v in result['checks'].items() if not v]
    result['pins']={str(f):r.sha(f) for f in [r.PLAN,r.LOGGER,ROOT/'tools/p25r_runtime.py',ROOT/'tools/p25r_native.ps1',ROOT/'tools/p25r_visual_template.lua']}
    result['limitations']=['No engine launched, no runtime profile created and no package staged.','Read-only getter availability is observed in installed call sites, not newly runtime-verified.','No screenshot or circle causation claim, and no new physical contact acceptance.','Unknown or missing views remain Unknown even if native loading and integrity pass.']
    output=HERE/'runtime_review.local.json'
    if output.exists():raise RuntimeError('Preserve earlier review output')
    output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result,indent=2))
    if result['failures']:raise SystemExit(1)

if __name__=='__main__':main()
