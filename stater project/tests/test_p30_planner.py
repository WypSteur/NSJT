import copy
import json
from pathlib import Path
import sys
import unittest
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import p30_contracts as c
import p30_planner as p

def port(name,x,tangent):
    return dict(id=name,stage_id=name,source_consumer='fixture',position_m=[x,0,30],
        left_edge_m=[x,3.5*tangent,30],right_edge_m=[x,-3.5*tangent,30],
        outward_tangent_unit=[tangent,0,0],surface_normal_unit=[0,0,1])

class PlanningTests(unittest.TestCase):
    def setUp(self):
        self.profile=json.loads((ROOT/'configs/p30_technical_profile.json').read_text())
        self.a=port('a',0,1);self.b=port('b',200,-1)

    def test_quintic_endpoints_and_derivatives(self):
        q,d,dd=p.quintic([0,0,0],[30,10,5],[5,0,1],[0,8,2],[0,1])
        np.testing.assert_allclose(q,[[0,0,0],[30,10,5]])
        np.testing.assert_allclose(d,[[5,0,1],[0,8,2]])
        np.testing.assert_allclose(dd,0,atol=1e-10)

    def test_straight_route_and_exact_edges(self):
        r=p.plan_candidate(self.a,self.b,self.profile)
        self.assertFalse(r['violations']);self.assertAlmostEqual(r['metrics']['length_m'],200)
        np.testing.assert_allclose(r['frames'][0]['cross_section'],[[0,3.5,30],[0,-3.5,30]])
        np.testing.assert_allclose(r['frames'][-1]['cross_section'],[[200,3.5,30],[200,-3.5,30]])
        self.assertEqual(r['native_acceptance'],'Unknown')

    def test_determinism_and_coordinate_sensitive_identity(self):
        r=p.plan_candidate(self.a,self.b,self.profile)
        self.assertEqual(c.canonical(r),c.canonical(p.plan_candidate(self.a,self.b,self.profile)))
        b=copy.deepcopy(self.b)
        for k in ('position_m','left_edge_m','right_edge_m'):b[k][0]+=10
        self.assertNotEqual(r['id'],p.plan_candidate(self.a,b,self.profile)['id'])

    def test_infeasible_grade_rejected(self):
        for k in ('position_m','left_edge_m','right_edge_m'):self.b[k][2]+=100
        r=p.plan_candidate(self.a,self.b,self.profile)
        self.assertEqual(r['feasibility'],'Rejected')
        self.assertIn('longitudinal_grade',[v['constraint'] for v in r['violations']])

    def test_tight_curvature_rejected(self):
        self.profile['min_horizontal_radius_m']=1000
        r=p.plan_candidate(self.a,self.b,self.profile,[[100,50,30]])
        self.assertIn('horizontal_curvature',[v['constraint'] for v in r['violations']])

    def test_nonfinite_and_scaling_rejected(self):
        with self.assertRaises(ValueError):c.rigid_transform([[0,0,0]],dict(translation_m=[0,0,0],scale=2))
        self.profile['width_m']=float('nan')
        with self.assertRaises(ValueError):p.plan_candidate(self.a,self.b,self.profile)

    def test_transform_and_incremental_edges(self):
        t=dict(translation_m=[10,20,30],yaw_degrees=90,scale=1)
        np.testing.assert_allclose(c.rigid_transform([[1,0,0]],t),[[10,21,30]])
        np.testing.assert_allclose(c.rigid_transform([[1,0,0]],t,True),[[0,1,0]],atol=1e-15)
        g={'connections':[dict(id='ab',from_stage='a',to_stage='b'),dict(id='bc',from_stage='b',to_stage='c')]}
        self.assertEqual(c.affected_edges(g,['a']),['ab'])
        transforms={s:t for s in ('a','b','c')}
        k=c.connection_key(self.a,self.b,self.profile,[],transforms,'env')
        transforms['c']={**t,'translation_m':[100,0,0]}
        self.assertEqual(k,c.connection_key(self.a,self.b,self.profile,[],transforms,'env'))

    def test_port_replacement_transform_uses_local_once(self):
        original={'local':copy.deepcopy(self.a),'world':copy.deepcopy(self.a)}
        t=dict(translation_m=[10,20,30],yaw_degrees=90,scale=1)
        placed=c.place_port(original,t)
        np.testing.assert_allclose(placed['world']['position_m'],[10,20,60])
        np.testing.assert_allclose(placed['world']['outward_tangent_unit'],[0,1,0],atol=1e-15)
        self.assertEqual(placed,c.place_port(placed,t))

    def test_actual_crowned_boundary_and_bounded_transition(self):
        catalog=ROOT/'reports/p30_ports01/catalog.json'
        if not catalog.exists():self.skipTest('Private measured port catalog not present')
        ports=[dict(r,**r['world']) for r in json.loads(catalog.read_text())['ports']]
        a=next(r for r in ports if r['id']=='nsjt.port.akina.end.v1')
        b=next(r for r in ports if r['id']=='nsjt.port.akagi.start.v1')
        r=p.plan_candidate(a,b,self.profile,tension=.4)
        end=np.array(r['frames'][-1]['cross_section'])
        for pt in b['edge_polyline_m']:self.assertLess(np.linalg.norm(end-pt,axis=1).min(),1e-10)
        self.assertGreater(len(r['frames'][-2]['cross_section']),2)
        self.assertNotIn('cross_section',r['frames'][len(r['frames'])//2])

if __name__=='__main__':unittest.main()
