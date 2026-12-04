"""Record implementation verification, never native acceptance or staging."""
import hashlib,json
from pathlib import Path
ROOT=Path(r'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter')
out=Path(__file__).parent
files=['tools/p35ri_collect.py','tools/nsjtP35RIntegrated.lua','tests/test_p35ri_collect.py']
report={'schema':'nsjt-p35ri-protocol-review/1','status':'Implemented; eleven offline protocol tests Passed',
 'code':[{'path':str(ROOT/p),'sha256':hashlib.sha256((ROOT/p).read_bytes()).hexdigest()} for p in files],
 'observations':'Synthetic records are explicit fixtures; retained failed P35I log and actual source/old matrix rejection checked read-only.',
 'source_basis_validation':'Scalar yaw applied to original native column triplets; emitted arrays checked against this independent result.',
 'forest_precheck':'Actual native count69337 plus six source-qualified effective bases, positions, scales, types and shapes; no editor mutation.',
 'preserved_protocol':'Stock same vehicle, ordered checkpoints, position-jump guard, twelve hit/no-hit rays, four delayed views, local screenshots, no wheel-contact inference.',
 'new_protocol':'nsjt-p35r-integrated-contract/2 / GELua.nsjtP35RIntegrated.P35RI',
 'remaining':['Validate actual root-produced diagnostic_contract.json','Independent code review','Fresh explicitly authorized native execution; human driving/contact/visual evidence'],
 'staging_or_game_start':False,'native_acceptance':'Unknown'}
(out/'implementation_review01.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
