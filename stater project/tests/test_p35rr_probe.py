"""Exercise bounded capture semantics without interpreting rays as wheel contact."""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p35rr_probe as p
import p35rr_runtime as r


def complete_pairs(c):
    pairs=[('P35RR_BEGIN',{'schema':p.SCHEMA,'read_only':True}),
        ('P35RR_OBSERVATION',{'kind':'context','mission':c['mission'],'forest_managers':1,'terrain_blocks':0})]
    for o in c['objects']:
        row={'kind':'object','id':o['id'],'found':True,'class':o['class'],
            'position_m':o['position'],'scale':o['scale'],'shapeName':o['shapeName'],'collisionType':o['collisionType']}
        if 'rotationMatrix' in o:row['columns']=p.prior.expected_basis(o)
        pairs.append(('P35RR_OBSERVATION',row))
    for q in c['queries']:
        for method in p.METHODS:
            # Deliberately divergent observed methods are valid *evidence*, never
            # automatically a Passed cause or contact verdict.
            row={'kind':'ray','id':q['id'],'method':method,'start_m':q['start_m'],'end_m':q['end_m'],
                'status':'Observed','hit':method=='physics'}
            if method=='physics':row['distance_m']=5
            pairs.append(('P35RR_OBSERVATION',row))
    pairs.append(('P35RR_CAPTURE_COMPLETE',{'queries':20,'methods':3}))
    return pairs


def log(pairs):
    return '\n'.join('1.234|I|'+p.PRODUCER+'| '+m+'|'+json.dumps(v) for m,v in pairs)


class ProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.c=p.make_contract()

    def test_real_contract_repeat_and_source_queries(self):
        self.assertEqual(self.c,p.make_contract())
        source=p.prior.load(p.SOURCE)
        for q in source['probes']:
            a=next(a for a in self.c['queries'] if a['id']==q['id'])
            self.assertEqual(a['start_m'],q['start_m'])
            self.assertEqual(a['end_m'][2],q['start_m'][2]-q['length_m'])

    def test_discriminating_zero_controls_cross_zero(self):
        for name in ('zero_far_a','zero_far_b','zero_far_a_reverse'):
            q=next(q for q in self.c['queries'] if q['id']==name)
            self.assertLess(q['start_m'][2]*q['end_m'][2],0)

    def test_divergence_is_capture_not_cause_or_contact_acceptance(self):
        result=p.evaluate(log(complete_pairs(self.c)),self.c,0)
        self.assertEqual(result['protocol_verdict'],'PassedReadOnlyCapture')
        self.assertEqual(result['cause_verdict'],'Unknown pending comparison review')
        self.assertEqual(result['driving_acceptance'],'Not tested')

    def test_missing_finish_refuses(self):
        self.assertEqual(p.evaluate(log(complete_pairs(self.c)[:-1]),self.c,0)['protocol_verdict'],'Failed')

    def test_duplicate_capture_refuses(self):
        pairs=complete_pairs(self.c)
        self.assertEqual(p.evaluate(log(pairs+pairs),self.c,0)['protocol_verdict'],'Failed')

    def test_physics_nan_refuses(self):
        pairs=complete_pairs(self.c)
        next(row for _,row in pairs if row.get('kind')=='ray')['distance_m']=float('nan')
        self.assertEqual(p.evaluate(log(pairs),self.c,0)['protocol_verdict'],'Failed')

    def test_unavailable_native_method_refuses(self):
        pairs=complete_pairs(self.c)
        next(row for _,row in pairs if row.get('method')=='game_collision')['status']='Unknown'
        self.assertEqual(p.evaluate(log(pairs),self.c,0)['protocol_verdict'],'Failed')

    def test_unexpected_ray_origin_refuses(self):
        pairs=copy.deepcopy(complete_pairs(self.c))
        next(row for _,row in pairs if row.get('kind')=='ray')['start_m'][0]+=1
        self.assertEqual(p.evaluate(log(pairs),self.c,0)['protocol_verdict'],'Failed')

    def test_reordered_ray_observations_refuse(self):
        pairs=complete_pairs(self.c);pairs[5],pairs[6]=pairs[6],pairs[5]
        self.assertEqual(p.evaluate(log(pairs),self.c,0)['protocol_verdict'],'Failed')

    def test_wrong_source_basis_refuses(self):
        pairs=copy.deepcopy(complete_pairs(self.c))
        next(row for _,row in pairs if row.get('columns'))['columns'][0][0]*=-1
        self.assertEqual(p.evaluate(log(pairs),self.c,0)['protocol_verdict'],'Failed')

    def test_negative_exit_refuses(self):
        self.assertEqual(p.evaluate(log(complete_pairs(self.c)),self.c,1)['protocol_verdict'],'Failed')

    def test_changed_protocol_schema_or_completion_counts_refuse(self):
        for key,value,index in (('schema','other',0),('queries',19,-1),('read_only',False,0)):
            pairs=complete_pairs(self.c);pairs[index][1][key]=value
            self.assertEqual(p.evaluate(log(pairs),self.c,0)['protocol_verdict'],'Failed')

    def test_gameengine_hit_must_lie_on_query_segment(self):
        pairs=copy.deepcopy(complete_pairs(self.c))
        row=next(row for _,row in pairs if row.get('method')=='game_collision')
        row.update(hit=True,point_m=[0,0,0],normal=[0,0,1])
        self.assertEqual(p.evaluate(log(pairs),self.c,0)['protocol_verdict'],'Failed')

    def test_unbounded_or_nonfinite_query_refuses(self):
        for value in (float('nan'),100000):
            c=copy.deepcopy(self.c);c['queries'][0]['start_m'][0]=value
            with self.assertRaises(ValueError):p.validate(c)

    def test_approval_and_budget_are_required(self):
        plan={'authorization':dict.fromkeys(r.PHASES,False),'launch_budget':dict.fromkeys(r.PHASES,0)}
        r.approval(plan,'Bootstrap')
        with self.assertRaises(ValueError):r.approval(plan,'Bootstrap',True)
        plan['launch_budget']['Bootstrap']=1
        with self.assertRaises(ValueError):r.approval(plan,'Bootstrap')

    def test_consumed_session_refuses_before_other_checks(self):
        plan={'sessions':{'Observation':'consumed'}}
        with patch.object(r,'load',return_value=plan),patch.object(Path,'exists',return_value=True):
            with self.assertRaisesRegex(ValueError,'Consumed session'):
                r.preflight(r.PLAN,'Observation')

    def test_bootstrap_review_gate_required(self):
        plan={'sessions':{'Observation':'new'},'preparation_protected_snapshot':'reference'}
        with patch.object(r,'load',return_value=plan),patch.object(Path,'exists',return_value=False),\
                patch.object(r,'scope'),patch.object(r,'approval'),patch.object(r,'capacity'),\
                patch.object(r.base,'prior_bootstrap',side_effect=ValueError('Bootstrap coordinator evidence review required')):
            with self.assertRaisesRegex(ValueError,'Bootstrap coordinator'):
                r.preflight(r.PLAN,'Observation',True)


if __name__=='__main__':unittest.main()
