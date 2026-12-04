"""Record exact user approval; never stage assets or start the game."""
from pathlib import Path
import json
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import p35rr_runtime as r

p=r.load(r.PLAN)
r.preflight(r.PLAN,'Bootstrap')
if p.get('approval') or any(p['authorization'].values()) or any(p['launch_budget'].values()):
    raise ValueError('Unexpected prior approval/budget; preserve state')
if any(Path(v).exists() for v in p['sessions'].values()):
    raise ValueError('An attempt already exists')
review=r.EVIDENCE/'preparation_review01'
r.base.check_retention(r.load(review/'review_inputs.local.json'))
proposal=ROOT/'P3_5R_RAY_COMPARISON_PROPOSAL.md'
approval_dir=r.EVIDENCE/'approval01'
if approval_dir.exists():raise ValueError('Preserve previous approval')
approval_dir.mkdir()
record={
    'approved':True,'received_client_date':'2026-11-28','user_reply':'ok',
    'scope_sha256':r.sha(r.EVIDENCE/'scope.local.json'),
    'proposal_path':str(proposal),'proposal_sha256':r.sha(proposal),
    'phases':list(r.PHASES),'maximum_starts_per_phase':1,
    'observation_requires_reviewed_bootstrap':True,
    'package_sha256':p['package']['sha256'],'logger_sha256':p['logger']['sha256'],
    'contract_sha256':p['contract']['sha256'],
    'execution':'User-operated native non-elevated PowerShell outside Codex only',
    'limits':[
        'One empty-menu Bootstrap then one conditional stationary Observation after evidence review',
        'Unchanged complete-world ZIP; one read-only20segment/3method capture',
        'No driving, F7/teleport, editor, camera or collision mutations',
        'No original ZIP staging, source/accepted assets, completed/normal profiles, installation, Steam or security edits',
        'Only isolated game data, local logs/memory evidence and identical-byte global version-INI timestamp bookkeeping',
        'Stop on failure; no retries or automatic transition; no coordinator staging/start',
        'Capture completion does not establish cause, finite physical footprint or tire contact',
    ],
}
path=approval_dir/'approval.local.json'
r.dump(path,record)
p['approval']={'path':str(path),'sha256':r.sha(path)}
p['authorization']={k:True for k in r.PHASES}
p['launch_budget']={k:1 for k in r.PHASES}
p['status']='Exact user approval received: Bootstrap eligible; read-only Observation conditional on reviewed Bootstrap. No staging/start by coordinator.'
r.scope(p)
for phase in r.PHASES:r.approval(p,phase,True)
r.dump(r.PLAN,p)
preflight=r.preflight(r.PLAN,'Bootstrap',True)
r.dump(approval_dir/'bootstrap_preflight.local.json',preflight)
notice=(
    '**P3.5R focused ray approval received (2026-11-28):** User replied "ok" to '
    'P3_5R_RAY_COMPARISON_PROPOSAL.md. Approval01 under '
    'D:\\NotSoJapanToge_RuntimeEvidence\\p35rr_rays01 binds exact proposal/scope, '
    'unchanged73e756...f3b0d ZIP and new readonly helper/contract. Both one-start budgets '
    'recorded; Bootstrap authorized read-only preflight Passed. Observation remains '
    'conditional on reviewed Bootstrap exit0/isolation/D3D12/empty mods/integrity. '
    'Native non-elevated human PowerShell only; no coordinator staging/start. '
    'Fresh rural_ray01 absent; no driving/editor/camera/collision changes, retry '
    'or automatic transition. Complete capture cannot approve cause/contact. '
    'Prior false-budget/pending-approval entries below are historical.\n\n'
)
for name in ('AGENTS.md','CURRENT_STATUS.md','ROADMAP.md'):
    file=ROOT/name;raw=file.read_bytes()
    if name=='AGENTS.md':
        marker=b'## Non-negotiable rules\r\n'
        if marker not in raw:marker=b'## Non-negotiable rules\n'
        if marker not in raw:raise ValueError('Instruction anchor missing')
        raw=raw.replace(marker,marker+notice.encode(),1)
    else:raw=notice.encode()+raw
    file.write_bytes(raw)
print(json.dumps({'approval':str(path),'preflight':preflight,'profile_exists':r.PROFILE.exists(),'staged_or_launched':False}))
