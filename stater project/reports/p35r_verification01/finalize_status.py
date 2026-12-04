"""Record latest offline boundary; preserve every previous history entry."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(r'D:\NotSoJapanToge_Geodata\p35r\verification01')
notice=('**P3.5R recovery / next native boundary (2026-11-27):** '
        '42 tests and independent QA pass within bounded offline scope. New typed '
        'native scene contract /2 recompiles 2395 source spatial records,97 parking '
        'records and2 approved finite-plane consumers in D:\\NotSoJapanToge_Geodata\\p35r\\scene02. '
        'All2448 source dispositions/1355original DAE/69337forest placements and '
        'frozen P33 road/landscape remain retained; Parking origin regression0/17/0 '
        '(source/failed/corrected), no vegetation removal. Forest JSON native rotation '
        'stillUnknown; complete corrected runtime packageBlocked. Fresh forest05 '
        '18-item witness SHA8a175a97c226eedc30cd1a301ddac22334ab83556458c2fab51c2f15a2ec6e9c '
        '(6961968bytes) and guarded native procedure reviewed. Freshp35r_forest02 '
        'plan has both approvalsfalse/budgets0; Bootstrap readonly preflightPassed, '
        'forest_rotation01 profileabsent/no staging/start. Current67file protected '
        'reference reviewed; historical13changed+1added/zero-removed drift retained '
        'without attribution/restoration. Initial readonly discovery01 refused an '
        'already-open normalgame, retained; user then closedgame, no nativeattempt '
        'consumed. Next exactapproval: Bootstrap+conditional readonly ForestWitness '
        'only in P3_5R_FOREST_RUNTIME_PROPOSAL.md. No integrateddriving/retry authorized. '
        'See P3_5R_VERIFICATION.md; older entries below are history.\n\n')
for filename in ('AGENTS.md','CURRENT_STATUS.md','ROADMAP.md'):
    path=ROOT/filename;raw=path.read_bytes()
    if notice.encode() in raw:raise ValueError('Current boundary already recorded')
    if filename=='AGENTS.md':
        marker=b'## Non-negotiable rules\r\n'
        if marker not in raw:marker=b'## Non-negotiable rules\n'
        if marker not in raw:raise ValueError('Instruction anchor absent')
        new=raw.replace(marker,marker+notice.encode(),1)
    else:new=notice.encode()+raw
    path.write_bytes(new)
docs=sorted(ROOT.glob('P3_5R_*.md'))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
manifest={str(p):sha(p) for p in docs}
manifest.update({str(ROOT/n):sha(ROOT/n) for n in ('AGENTS.md','CURRENT_STATUS.md','ROADMAP.md')})
destination=OUT/'documentation_hashes.json'
if destination.exists():raise ValueError('Fresh documentation review required')
destination.write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'documents':len(docs),'historical_entries_retained':True,'new_native_authorization':False}))
