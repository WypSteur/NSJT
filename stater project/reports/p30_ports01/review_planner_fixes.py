import sys,json,copy
from pathlib import Path
import numpy as np
sys.path.insert(0,'tools')
import p30_contracts as c
import p30_planner as p
import p30_verification as v
profile=json.loads(Path('configs/p30_technical_profile.json').read_text());cat=json.loads(Path('reports/p30_ports01/catalog.json').read_text());ps=[dict(r,**r['world']) for r in cat['ports']];a=ps[1];b=ps[2];checks=[]
for field in ('transition_length_m','max_bank_rate_radians_per_m','lateral_clearance_m','cross_section_transition_m'):
 for bad in (0,-1,float('nan'),float('inf')):
  q=copy.deepcopy(profile);q[field]=bad
  try:c.validate_profile(q);ok=False
  except ValueError:ok=True
  assert ok,(field,bad)
  checks.append({'check':f'{field} rejects {bad}','pass':ok})
q=copy.deepcopy(a);q['surface_normal_unit']=q['outward_tangent_unit']
try:c.validate_port(q);ok=False
except ValueError:ok=True
assert ok;checks.append({'check':'inconsistent port frame rejected','pass':ok})
r=p.plan_candidate(a,b,profile,tension=.4);verified,_=v.surface_gate(r['frames'],a,b,profile)
assert not verified['violations'];checks.append({'check':'actual source-profile fullwidth gate passes declared limits','pass':True})
frames=copy.deepcopy(r['frames']);mid=len(frames)//2;f=frames[mid];left=np.array(f['left']);right=np.array(f['right']);middle=(left+right)/2;middle[2]+=1
f['cross_section']=[left.tolist(),middle.tolist(),right.tolist()];f['cross_section_fractions']=[0,.5,1]
negative,_=v.surface_gate(frames,a,b,profile)
assert {'max_strip_abs_grade','max_transverse_abs_crossfall'}<=set(x['constraint'] for x in negative['violations'])
checks.append({'check':'interior fullwidth crown spike rejected despite unchanged centerline/frame-bank','pass':True})
result={'date':'2026-11-18','independent_checks':checks,'passed':len(checks),'failed':0,'root_findings_closed':['Used profile fields finite positive','Port tangent/normal consistency','Full generated strip grade/transverse crossfall enforcement'],'surface_gate':verified,'seam_direction_report':'reports/p30_ports01/junction_direction_review02.local.json','original_surface_contact_report':'reports/p30_ports01/original_seam_surfaces.local.json','native_acceptance':'Unknown','scope':'Static planner/contracts/surface gate; full collision route clearance independently owned'}
Path('reports/p30_ports01/planner_independent_review02.local.json').write_text(json.dumps(result,indent=2)+'\n');print(len(checks),'independent checks passed')
