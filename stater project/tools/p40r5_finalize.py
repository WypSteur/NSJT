"""Add current status without rewriting history, then freeze bounded R5 evidence."""
from pathlib import Path
import argparse,hashlib,json
from p40_context import ROOT,DATA,load,save,sha

PREFIX=(
    '**P4.0R5 bounded offline result (2026-12-03):** Adaptive crossing02 construction verified: '
    '5198.707725 m2,2299 new facets,actual gradients<=1+1e-7,zero internal nonmanifold/open edges '
    'and zero unmatched actual retained frontier edges. Shared generated arrangement and actual finite P33 '
    'references repeat deterministically; source stages/69337Forest/planes/frozen road/history retained. '
    'Complete candidate remains Blocked: sample1822 finite closure/collapsed trial,58 unresolved '
    'nonfoundation/nonForest contacts,and infrastructure04 root141 soil discontinuity. Conserved-root '
    'alternative yields independently reproduced finite-cap/fixed-height contradiction (max0.000154256m), '
    'not global physical impossibility.285 related tests Passed plus40 final R5 assertions. '
    'Partial engineering composition only; no complete ZIP,vegetation rebuild,runtime proposal,staging/start,'
    'cleanup,P5 or roadmap changes. See P4_0R5_IMPLEMENTATION.md and P4_0R5_VERIFICATION.md. '
    'Prior statuses and all successful/failed evidence remain historical.\n\n'
).encode('utf-8')


def status():
    output=DATA/'p40r5/status_prefix01'
    if output.exists():raise ValueError('Status prefix already recorded; no repeat')
    old={r['path']:r['expected_sha256']for r in load(DATA/'p40r5/retention_start01/receipt.json')['checks']}
    files=[]
    for path in (ROOT/'AGENTS.md',ROOT/'CURRENT_STATUS.md'):
        raw=path.read_bytes();pin=hashlib.sha256(raw).hexdigest()
        if pin!=old[str(path)]:raise ValueError('Historical status body changed before additive update')
        files.append({'path':str(path),'historical_body_sha256':pin,'historical_body_bytes':len(raw),
            'prefix_bytes':len(PREFIX),'prefix_sha256':hashlib.sha256(PREFIX).hexdigest()})
    output.mkdir(parents=True);save(output/'receipt.json',{'schema':'nsjt-additive-status-prefix/1','files':files})
    for r in files:
        path=Path(r['path']);path.write_bytes(PREFIX+path.read_bytes())
    return {'status_prefixes':len(files)}


def freeze(output):
    output=Path(output)
    if output.exists():raise ValueError('Fresh final receipt required')
    prefix={r['path']:r for r in load(DATA/'p40r5/status_prefix01/receipt.json')['files']}
    checks=[]
    for row in load(DATA/'p40r5/retention_start01/receipt.json')['checks']:
        path=Path(row['path']);actual=sha(path);expected=row['expected_sha256'];kind='Whole retained file exact'
        if actual!=expected and str(path)in prefix:
            p=prefix[str(path)];raw=path.read_bytes();front=raw[:p['prefix_bytes']];body=raw[p['prefix_bytes']:]
            passed=(hashlib.sha256(body).hexdigest()==expected and len(body)==p['historical_body_bytes']
                and hashlib.sha256(front).hexdigest()==p['prefix_sha256'])
            kind='Historical body exact; current status explicitly prefixed'
        else:passed=actual==expected
        checks.append({'path':str(path),'expected_historical_sha256':expected,'actual_current_sha256':actual,'kind':kind,'passed':passed})
        if not passed:raise ValueError('Retained source/history mismatch: '+str(path))
    comparisons=[]
    for a,b in [('adaptive12/geometry.npz','adaptive_repeat01/geometry.npz'),
                ('adaptive12/local_construction.npz','adaptive_repeat01/local_construction.npz'),
                ('composition03/geometry.npz','composition_repeat01/geometry.npz')]:
        p,q=DATA/'p40r5'/a,DATA/'p40r5'/b;one,two=sha(p),sha(q)
        comparisons.append({'a':str(p),'b':str(q),'sha256':one,'repeat_sha256':two,'passed':one==two})
        if one!=two:raise ValueError('Reconstruction determinism failed')
    files=[*ROOT.glob('P4_0R5_*.md'),*ROOT.glob('tools/p40r5_*.py'),*ROOT.glob('tests/test_p40r5_*.py'),
        *[p for p in (DATA/'p40r5').rglob('*')if p.is_file()and output not in p.parents]]
    report={'schema':'nsjt-p40r5-final-offline-receipt/1','retained_checks':checks,'determinism':comparisons,
        'files':{str(p):sha(p)for p in sorted(set(files))},'runtime_readiness':'Blocked',
        'whole_world_qualified':False,'complete_zip_created':False,'staging':False,'native_start':False,
        'cleanup':False,'P5_started':False,'empty_failed_attempts':[str(DATA/'p40r5/adaptive07')],
        'scope':'Actual local adaptive geometry plus rejected/partial interface and infrastructure constructions; no native or all-world acceptance',
        'mandatory_blockers':['sample1822 active finite closure and rejected collapsed reference facet',
            '58 unresolved nonfoundation/nonForest contact pairs',
            'root141 continuity vs current finite support-cap/conserved-soil construction',
            'final composed coverage/accuracy/clearance and affected generated environment await qualified soil']}
    output.mkdir(parents=True);save(output/'receipt.json',report)
    return {'retained_checks':len(checks),'snapshot_files':len(report['files']),'deterministic_comparisons':len(comparisons),'runtime_readiness':'Blocked'}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--status',action='store_true');p.add_argument('--output');a=p.parse_args()
    print(json.dumps(status()if a.status else freeze(a.output)))
