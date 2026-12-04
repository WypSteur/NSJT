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

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--retention-output',type=Path,required=True);a=p.parse_args();r=freeze_retention(a.retention_output);print(json.dumps({'checks':len(r['checks']),'passed':r['passed']}))
