"""Adversarial guard exercise using in-memory reads only; accepted files untouched."""
from pathlib import Path
import hashlib,json,sys,tempfile
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import p33_resources as resource
from independent_checks import LAND,BASE,LAYER,REPORT,tree_hash
original_sha=resource.sha; original_load=resource.load
qualified=Path(original_load(LAND/'final_static_review.json')['qualified_source_clearance_file'])
parent=Path(tempfile.mkdtemp(prefix='p33_guard_qa_',dir=r'D:\NotSoJapanToge_Geodata\p33'))
before={str(p):tree_hash(p) for p in (LAND,BASE,LAYER)}
cases=[]
def check(name,mode,target,change,expected):
    output=parent/name
    def load(p):
        value=original_load(p)
        if Path(p)==target:change(value)
        return value
    def sha(p):return '0'*64 if Path(p)==target else original_sha(p)
    with patch.object(resource,mode,side_effect=load if mode=='load' else sha):
        try:resource.build_landscape(LAND,BASE,output)
        except ValueError as exc:
            assert expected in str(exc),(name,str(exc))
            assert not output.exists(),name+' wrote output before rejection'
            cases.append({'case':name,'result':'Rejected before output','message':str(exc)})
        else:raise AssertionError(name+' unexpectedly accepted')
check('stale_geometry','sha',LAND/'terrain_geometry.npz',None,'geometry differs')
check('stale_plan','sha',LAND/'terrain_plan.json',None,'plan differs')
check('stale_profile','load',LAND/'terrain_plan.json',lambda x:x['profile'].__setitem__('reference_cross_relief_factor',-999),'profile differs')
check('stale_qualified_evidence','sha',qualified,None,'source evidence changed')
check('different_qualified_geometry','load',qualified,lambda x:x['binding'].__setitem__('geometry_sha256','0'*64),'different geometry or placements')
check('stale_placements','sha',LAND/'placements.json',None,'different geometry or placements')
check('review_unqualified','load',LAND/'final_static_review.json',lambda x:x.__setitem__('unqualified_intersections',1),'not qualified')
check('evidence_unqualified','load',qualified,lambda x:x.__setitem__('unqualified_intersections',['unexpected']),'not qualified')
check('excess_boundary_distance','load',LAND/'final_static_review.json',lambda x:x.__setitem__('maximum_source_boundary_contact_distance_m',.01),'not qualified')
check('shifted_origin','load',LAND/'asset_origin.json',lambda x:x['origin_world_m'].__setitem__(0,x['origin_world_m'][0]+1),'origin differs')
for p,h in before.items():assert tree_hash(Path(p))==h
result={'date':'2026-11-25','generator_sha256':original_sha(ROOT/'tools/p33_resources.py'),'guard_cases':cases,
 'all_ten_cases_rejected_before_output':len(cases)==10,'protected_trees_unchanged':True,
 'method':'In-memory mocked SHA/read perturbations; actual source artifacts not modified',
 'temporary_parent':str(parent),'native':'Unknown'}
(REPORT/'guard_checks.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result,indent=2))
