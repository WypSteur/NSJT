"""Record completed static preparation, leaving all runtime budgets at zero."""
from pathlib import Path
import json
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import p35rr_runtime as r

p=r.load(r.PLAN)
if any(p['authorization'].values()) or any(p['launch_budget'].values()) or p['approval'] is not None or r.PROFILE.exists():
    raise ValueError('Preparation must not authorize or materialize a runtime profile')
qa=r.load(r.QA)
geom=Path(r'D:\NotSoJapanToge_Geodata\p35r\integrated_stop_geometry02\result.json')
g=r.load(geom)
if (g['status']!='Passed bounded finite geometry isolation' or g['contract_sha256']!=r.sha(r.CONTRACT)
        or g['package_sha256']!=r.probe.PACKAGE_SHA or not g['frozen_session22files_unchanged']
        or g['counts']['source_queries_unchanged']!=12 or g['counts']['finite_empty_new_queries']!=8):
    raise ValueError('Independent exact-query geometry review missing')
preflight=r.preflight(r.PLAN,'Bootstrap')
out=r.EVIDENCE/'preparation_review01'
if out.exists():raise ValueError('Preserve previous preparation review')
out.mkdir()
pins=r.base.fingerprints([r.PLAN,r.EVIDENCE/'scope.local.json',r.QA,r.CONTRACT,
    geom,geom.parent/'query_clearance.json',geom.parent/'input_hashes.json',
    ROOT/'P3_5R_RAY_COMPARISON_PROPOSAL.md',ROOT/'P3_5R_INTEGRATED_NATIVE_RESULT.md'])
r.dump(out/'review_inputs.local.json',pins)
result={'date':'2026-11-28','status':'Static preparation Passed; exact runtime approval pending',
    'preflight':preflight,'package_unchanged':r.probe.PACKAGE_SHA,'queries':20,'methods':3,
    'independent_toolchain_qa':'Passed','independent_query_geometry_qa':'Passed bounded finite geometry isolation',
    'protected_comparison':r.load(r.EVIDENCE/'historical_protected_comparison.local.json'),
    'capacity':r.load(r.EVIDENCE/'capacity_preparation.local.json'),
    'staging_or_launch':False,'profile_exists':r.PROFILE.exists(),
    'cause':'Unknown pending separately approved native observation','driving':'Not tested'}
r.dump(out/'result.local.json',result)
notice=(
    '**P3.5R focused ray comparison prepared (2026-11-28):** Corrected integrated session remains '
    'Stopped/exit0 with two Akina z0 physics-ray mismatches; source bases and Forest checks retained. '
    'Independent finite geometry puts failing rays1.999944m/2.641279m outside the plane; cause Unknown. '
    'New p35rr_rays01 scope reuses identical73e756...f3b0d ZIP, no new asset conversion/build. '
    'Read-only20segments x3installed raymethods, including independently cleared farz0/reverse controls; '
    '17tests, independent toolchain QA and actual geometry/query isolation Passed. Fresh rural_ray01 absent; '
    'both approvalsfalse/budgets0, read-only Bootstrap preflightPassed, no staging/start. '
    '67current watched protected files match prior snapshot; capacity Passed, historical drift retained. '
    'Next exact scope Bootstrap+conditional stationary Observation in P3_5R_RAY_COMPARISON_PROPOSAL.md. '
    'No driving, editor/camera/collision changes, retry or geometry workaround. '
    'Protocol completion cannot approve cause or tire contact. All prior profiles/tools/evidence unchanged.\n\n'
)
for name in ('AGENTS.md','CURRENT_STATUS.md','ROADMAP.md'):
    path=ROOT/name;raw=path.read_bytes()
    if name=='AGENTS.md':
        marker=b'## Non-negotiable rules\r\n'
        if marker not in raw:marker=b'## Non-negotiable rules\n'
        if marker not in raw:raise ValueError('Instruction anchor missing')
        raw=raw.replace(marker,marker+notice.encode(),1)
    else:raw=notice.encode()+raw
    path.write_bytes(raw)
print(json.dumps({'review':str(out),'preflight':preflight,'profile_exists':False,'staging_or_launch':False}))
