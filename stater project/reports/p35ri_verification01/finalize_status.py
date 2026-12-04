"""Record successful Forest gate and fresh unapproved integrated boundary."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(r'D:\NotSoJapanToge_Geodata\p35r\integrated_verification01')
result=json.loads((OUT/'result.json').read_text())
if result['tests_passed']!=79 or result['profile_exists'] or result['new_staging_or_launch']:raise ValueError('Final status not established')
notice=('**P3.5R native Forest Passed / corrected integrated candidate ready offline (2026-11-27):** '
        'Both reference starts consumed, exit0; six originalForest cases independently '
        'prove columntriplets/unscaledbases and reject allwrongcandidates. Newmeasured '
        'forest_verified02 contract authorizes typed static conversion, not another '
        'game start. Complete integrated01 ZIP SHA73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d '
        '(584032285bytes) preserves1355DAE/2448source records/69337Forest placements '
        'and frozen7.5kmP33 road/landscape, onelevel/Forest/controller, no sourceZIP '
        'dependency or sourcepayload edits.79tests, independent actualpackage/geometry '
        '/runtimeQA and wholeZIPrepeatPassed. Newsourceproof precheck covers2384bases, '
        'allnativeForestcount+sixeffectiveitems,12isolatedrays and continuousdriveguard. '
        'Freshp35ri_runtime01 plan falseapprovals/budgets0, rural_recovered01 absent, '
        'no new staging/start. Current67protectedfiles match latestreference; '
        'historical drift retained. Next exactapproval Bootstrap+conditional '
        'Integrated in P3_5R_INTEGRATED_RUNTIME_PROPOSAL.md. Fullcorrected native '
        'render/contact/traversal remainsUnknown. Prior witnesseligible/ForestUnknown '
        'entries below are history, not current authorization.\n\n')
for filename in ('AGENTS.md','CURRENT_STATUS.md','ROADMAP.md'):
    path=ROOT/filename;raw=path.read_bytes()
    if notice.encode() in raw:raise ValueError('Status already recorded')
    if filename=='AGENTS.md':
        marker=b'## Non-negotiable rules\r\n'
        if marker not in raw:marker=b'## Non-negotiable rules\n'
        if marker not in raw:raise ValueError('Instruction anchor missing')
        raw=raw.replace(marker,marker+notice.encode(),1)
    else:raw=notice.encode()+raw
    path.write_bytes(raw)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
paths=[ROOT/'P3_5R_INTEGRATED_RECOVERY_RESULT.md',ROOT/'P3_5R_INTEGRATED_RUNTIME_PROPOSAL.md',
       ROOT/'P3_5R_FOREST_NATIVE_RESULT.md',ROOT/'P3_5R_INTEGRATED_GEOMETRY_QA02_ADDENDUM.md']
record={'status':'Prepared only','docs':{str(p):sha(p) for p in paths},'native_approval_recorded':False}
dest=OUT/'final_documentation.json'
if dest.exists():raise ValueError('Preserve existing final documentation record')
dest.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
print(json.dumps(record))
