"""Record exact user approval without staging assets or launching BeamNG."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import p35ri_runtime as r

p = r.load(r.PLAN)
r.preflight(r.PLAN, 'Bootstrap')
if p.get('approval') or any(p['authorization'].values()) or any(p['launch_budget'].values()):
    raise ValueError('Approval already recorded or unexpected gate state')
if any(Path(s).exists() for s in p['sessions'].values()):
    raise ValueError('An attempt already exists')
proposal = ROOT / 'P3_5R_INTEGRATED_RUNTIME_PROPOSAL.md'
if r.sha(proposal) != 'ae073164a284050af6076afcc769c05d7608199882f5ea272615c9bc79b04f1e':
    raise ValueError('Reviewed proposal changed')
approval_dir = r.EVIDENCE / 'approval01'
if approval_dir.exists():
    raise ValueError('Preserve existing approval')
approval_dir.mkdir()
record = {
    'approved': True, 'received_client_date': '2026-11-27', 'user_reply': 'ok',
    'scope_sha256': r.sha(r.EVIDENCE / 'scope.local.json'),
    'proposal_path': str(proposal), 'proposal_sha256': r.sha(proposal),
    'phases': list(r.PHASES), 'maximum_starts_per_phase': 1,
    'integrated_requires_reviewed_bootstrap': True,
    'package_sha256': p['package']['sha256'],
    'logger_sha256': p['logger']['sha256'],
    'contract_sha256': p['contract']['sha256'],
    'execution': 'User-operated native non-elevated PowerShell outside Codex only',
    'limits': [
        'One Bootstrap, then one conditional Integrated start after evidence review',
        'Stock car continuous crossing; bounded camera-only views and local captures',
        'No F7/teleport/editor/retry/automatic transition or coordinator launch',
        'No source/accepted asset, completed/normal-profile, installation, Steam or security edits',
        'Only isolated game data and identical-byte global version-INI timestamp bookkeeping',
        'Stop on failure; preserve all evidence',
    ],
}
approval_path = approval_dir / 'approval.local.json'
r.dump(approval_path, record)
p['approval'] = {'path': str(approval_path), 'sha256': r.sha(approval_path)}
p['authorization'] = {phase: True for phase in r.PHASES}
p['launch_budget'] = {phase: 1 for phase in r.PHASES}
p['status'] = 'Exact user approval received: Bootstrap eligible; Integrated conditional on reviewed Bootstrap. No staging/start by coordinator.'
r.scope(p)
for phase in r.PHASES:
    r.validate_approval(p, phase, True)
r.dump(r.PLAN, p)
result = r.preflight(r.PLAN, 'Bootstrap', True)
r.dump(approval_dir / 'bootstrap_preflight.local.json', result)
notice = (
    '**P3.5R corrected integrated approval received (2026-11-27):** User replied "ok" '
    'to P3_5R_INTEGRATED_RUNTIME_PROPOSAL.md. Approval01 under '
    'D:\\NotSoJapanToge_RuntimeEvidence\\p35ri_runtime01 binds exact proposal/scope, '
    'integrated01 ZIP SHA73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d, '
    'helper and contract. Both one-start budgets recorded; Bootstrap authorized read-only '
    'preflight Passed. Integrated remains conditional on reviewed Bootstrap exit0, isolation, '
    'D3D12, empty mods and integrity. Human-operated native non-elevated PowerShell only; '
    'no coordinator launch, F7/teleport/editor/retry or automatic transition. Fresh '
    'rural_recovered01 profile absent; no staging/start when command issued. '
    'Prior pending-approval text below is historical.\n\n'
)
for filename in ('AGENTS.md', 'CURRENT_STATUS.md', 'ROADMAP.md'):
    path = ROOT / filename
    raw = path.read_bytes()
    if filename == 'AGENTS.md':
        marker = b'## Non-negotiable rules\r\n'
        if marker not in raw:
            marker = b'## Non-negotiable rules\n'
        if marker not in raw:
            raise ValueError('Instruction anchor missing')
        raw = raw.replace(marker, marker + notice.encode(), 1)
    else:
        raw = notice.encode() + raw
    path.write_bytes(raw)
print(json.dumps({'approval': str(approval_path), 'preflight': result,
                  'profile_exists': r.PROFILE.exists(), 'staged_or_launched': False}))
