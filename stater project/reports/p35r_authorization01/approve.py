"""Record the user's exact Bootstrap + conditional Forest Witness approval."""
from pathlib import Path
import json
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import p35r_runtime as r

p=r.load(r.PLAN)
r.preflight(r.PLAN,'Bootstrap')
if p.get('approval') or any(p['authorization'].values()) or any(p['launch_budget'].values()):
    raise ValueError('Approval already recorded or unexpected gate state')
if any(Path(s).exists() for s in p['sessions'].values()):raise ValueError('An attempt already exists')
proposal=ROOT/'P3_5R_FOREST_RUNTIME_PROPOSAL.md'
approval_dir=r.EVIDENCE/'approval01'
if approval_dir.exists():raise ValueError('Preserve existing approval')
approval_dir.mkdir()
record={'approved':True,'received_client_date':'2026-11-27','user_reply':'ok',
        'scope_sha256':r.sha(r.EVIDENCE/'scope.local.json'),
        'proposal_path':str(proposal),'proposal_sha256':r.sha(proposal),
        'phases':['Bootstrap','Witness'],'maximum_starts_per_phase':1,
        'witness_requires_reviewed_bootstrap':True,
        'package_sha256':p['package']['sha256'],
        'execution':'User-operated native non-elevated PowerShell outside Codex only',
        'limits':['No driving/editor/teleportation or integrated-world session',
                  'No original ZIP staging or normal/completed-profile/installation/Steam/security changes',
                  'Stop on failure; no retries or automatic phase transition']}
approval_path=approval_dir/'approval.local.json';r.dump(approval_path,record)
p['approval']={'path':str(approval_path),'sha256':r.sha(approval_path)}
p['authorization']={phase:True for phase in r.PHASES}
p['launch_budget']={phase:1 for phase in r.PHASES}
p['status']='Exact user approval received: Bootstrap eligible; Witness conditional on reviewed Bootstrap. No staging/start by coordinator.'
r.scope(p)
for phase in r.PHASES:r.approval(p,phase,True)
r.dump(r.PLAN,p)
result=r.preflight(r.PLAN,'Bootstrap',True)
r.dump(approval_dir/'bootstrap_preflight.local.json',result)
notice=('**P3.5R exact native approval received (2026-11-27):** User replied "ok" '
        'to P3_5R_FOREST_RUNTIME_PROPOSAL.md: one Bootstrap plus one conditional '
        '18-item Forest Witness, forest05 ZIP SHA8a175a97c226eedc30cd1a301ddac22334ab83556458c2fab51c2f15a2ec6e9c. '
        'Approval01 binds exact proposal/scope under D:\\NotSoJapanToge_RuntimeEvidence\\p35r_forest02. '
        'Both one-start budgets recorded; Bootstrap authorized readonly preflightPassed. '
        'Witness blocked until coordinator reviews Bootstrap exit0/isolation/D3D12/empty mods/integrity. '
        'Human-operated native non-elevated PowerShell only. No coordinator launch, '
        'no driving/editor/retry/automatic transition. Profile absent/no staging/start '
        'when command issued. Prior falsebudget text below is historical preparation state.\n\n')
for filename in ('AGENTS.md','CURRENT_STATUS.md','ROADMAP.md'):
    path=ROOT/filename;raw=path.read_bytes()
    if filename=='AGENTS.md':
        marker=b'## Non-negotiable rules\r\n'
        if marker not in raw:marker=b'## Non-negotiable rules\n'
        if marker not in raw:raise ValueError('Instruction anchor missing')
        raw=raw.replace(marker,marker+notice.encode(),1)
    else:raw=notice.encode()+raw
    path.write_bytes(raw)
print(json.dumps({'approval':str(approval_path),'preflight':result,
                  'profile_exists':r.PROFILE.exists(),'staged_or_launched':False}))
