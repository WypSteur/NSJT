"""Preservation receipts and explicit offline candidate readiness.

No native launch, profile access or staging. Historical failing records are
inputs, never rewritten. A test count cannot override a blocked geometry gate.
"""
from pathlib import Path
import argparse,json
from p40_context import ROOT,DATA,load,save,sha

MANDATORY=('source_preservation','road_and_junction_preservation','integrated_ownership','integration_boundaries','source_intersections','domain_accuracy','vehicle_clearance','resource_registry_closure','determinism','one_self_contained_level')

def readiness(gates):
    unknown=set(gates)-set(MANDATORY)
    if unknown:raise ValueError('Unrecognized mandatory gate: '+','.join(sorted(unknown)))
    if any(g.get('status')not in('Passed','Blocked','Unknown')for g in gates.values()):raise ValueError('Explicit gate status required')
    missing=[k for k in MANDATORY if k not in gates]
    blocked=[k for k in MANDATORY if k in gates and gates[k]['status']!='Passed']
    return {'native_candidate_ready':not missing and not blocked,'missing_gates':missing,'unpassed_gates':blocked,'native_visual_and_contact_acceptance':'Unknown; static gates cannot establish native behavior','staging_authorized':False,'launch_authorized':False}

def freeze_retention(output):
    output=Path(output)
    if output.exists():raise ValueError('Fresh preservation receipt required')
    previous=DATA/'p40r/verification_final_20261202_01/receipt.json';old=load(previous);checks=[]
    expected={r['path']:r['expected_sha256']for r in old['source_preservation_checks']};expected.update(old['files']);expected[str(previous)]=sha(previous)
    for path,pin in sorted(expected.items()):
        value=sha(path);checks.append({'path':path,'expected_sha256':pin,'actual_sha256':value,'passed':value==pin})
    result={'schema':'nsjt-p40r2-retained-preservation/1','date_local':'2026-12-02','previous_receipt':str(previous),'previous_receipt_sha256':expected[str(previous)],'checks':checks,'passed':all(c['passed']for c in checks),'protected_profile':'No new profile comparison or modification; no native action in this phase','historical_failures':'Retained unchanged; this receipt does not promote previous geometry gates'}
    output.mkdir(parents=True);save(output/'receipt.json',result)
    if not result['passed']:raise ValueError('Retained source/code/report preservation mismatch; actual ledger saved')
    return result

def freeze_phase(gates_path,output):
    output=Path(output);gates_path=Path(gates_path)
    if output.exists():raise ValueError('Fresh phase receipt required')
    gates=load(gates_path);state=readiness(gates['gates'])
    for path,pin in gates['evidence_hashes'].items():
        if sha(path)!=pin:raise ValueError('Final gate evidence changed: '+path)
    retained=freeze_retention(output/'retention')
    files=[*ROOT.glob('tools/p40r2_*.py'),*ROOT.glob('tests/test_p40r2_*.py'),ROOT/'configs/p40r2_world.json',ROOT/'P4_0R2_IMPLEMENTATION.md',ROOT/'P4_0R2_VERIFICATION.md',ROOT/'AGENTS.md',ROOT/'CURRENT_STATUS.md',ROOT/'ROADMAP.md']
    receipt={'schema':'nsjt-p40r2-offline-phase-receipt/1','date_local':'2026-12-02','retention_checks':len(retained['checks']),'retention_passed':retained['passed'],'gates_sha256':sha(gates_path),'gates_path':str(gates_path),'state':state,'files':{str(p):sha(p)for p in sorted(files)},'evidence_hashes':gates['evidence_hashes'],'complete_successor_zip_created':False,'runtime_proposal_created':(ROOT/'P4_0R2_RUNTIME_PROPOSAL.md').exists(),'normal_profile':'No new profile integrity acceptance; no profile/install/native writes in this phase'}
    save(output/'receipt.json',receipt);return receipt

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--retention-output',type=Path);p.add_argument('--phase-output',type=Path);p.add_argument('--gates',type=Path);a=p.parse_args()
    if a.phase_output:
        if not a.gates:p.error('--phase-output requires --gates')
        r=freeze_phase(a.gates,a.phase_output);print(json.dumps({'checks':r['retention_checks'],'retention_passed':r['retention_passed'],'state':r['state']}))
    else:
        if not a.retention_output:p.error('--retention-output or --phase-output required')
        r=freeze_retention(a.retention_output);print(json.dumps({'checks':len(r['checks']),'passed':r['passed']}))
