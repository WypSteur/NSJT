import copy
import json
from pathlib import Path
import sys
import unittest
import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import p30_build as b
from p30_planner import plan_candidate
from p30_contracts import fingerprint
from p30_verification import surface_gate

class ConnectorBuildGateTests(unittest.TestCase):
    def setUp(self):
        self.profile=json.loads((ROOT/'configs/p30_technical_profile.json').read_text())
        self.a=dict(id='a',stage_id='akina',source_consumer='fixture',position_m=[0,0,30],left_edge_m=[0,3.5,30],right_edge_m=[0,-3.5,30],edge_polyline_m=[[0,-3.5,30],[0,3.5,30]],outward_tangent_unit=[1,0,0],surface_normal_unit=[0,0,1])
        self.b=dict(self.a,id='b',stage_id='akagi',position_m=[200,0,30],left_edge_m=[200,-3.5,30],right_edge_m=[200,3.5,30],edge_polyline_m=[[200,3.5,30],[200,-3.5,30]],outward_tangent_unit=[-1,0,0])
        self.c=plan_candidate(self.a,self.b,self.profile)
        self.surface=surface_gate(self.c['frames'],self.a,self.b,self.profile)[0]

    def test_missing_clearance_or_independent_qa_cannot_package(self):
        issues=b.runtime_gate(self.c,self.surface,{}, {}, {})
        self.assertGreaterEqual(len(issues),4)

    def test_evidence_from_other_candidate_is_rejected(self):
        fp=fingerprint(self.c)
        clearance=dict(status='Verified static envelope clearance',candidate_fingerprint='wrong')
        support=dict(status='Verified static generated geometry clearance',candidate_fingerprint=fp,checks={k:True for k in ('support_boundary_clear','closed_pier_volumes_clear','closed_girder_volumes_clear','actual_deck_surface_qualified','fingerprints_match')})
        qa=dict(verdict='Passed',candidate_fingerprint=fp)
        self.assertIn('Clearance evidence does not identify exact candidate',b.runtime_gate(self.c,dict(violations=[]),clearance,support,qa))

    def test_all_evidence_required_even_for_straight_geometry(self):
        fp=fingerprint(self.c)
        clearance=dict(status='Verified static envelope clearance',candidate_fingerprint=fp)
        support=dict(status='Verified static generated geometry clearance',candidate_fingerprint=fp,checks={k:True for k in ('support_boundary_clear','closed_pier_volumes_clear','closed_girder_volumes_clear','actual_deck_surface_qualified','fingerprints_match')})
        qa=dict(verdict='Passed',candidate_fingerprint=fp)
        self.assertEqual(b.runtime_gate(self.c,dict(violations=[]),clearance,support,qa),[])
        blocked=copy.deepcopy(self.c);blocked['violations']=[dict(constraint='source_barrier')]
        self.assertIn('Alignment constraints fail',b.runtime_gate(blocked,dict(violations=[]),clearance,support,qa))

    def test_changed_support_profile_cannot_reuse_old_clearance(self):
        fp=fingerprint(self.c);pf=fingerprint(self.profile)
        clearance=dict(status='Verified static envelope clearance',candidate_fingerprint=fp,profile_fingerprint=pf)
        support=dict(status='Verified static generated geometry clearance',candidate_fingerprint=fp,profile_fingerprint=pf,geometry_fingerprint='g',checks={k:True for k in ('support_boundary_clear','closed_pier_volumes_clear','closed_girder_volumes_clear','actual_deck_surface_qualified','fingerprints_match')})
        qa=dict(verdict='Passed',candidate_fingerprint=fp,profile_fingerprint=pf,geometry_fingerprint='g')
        self.assertEqual(b.runtime_gate(self.c,dict(violations=[]),clearance,support,qa,self.profile,'g'),[])
        changed={**self.profile,'pier_spacing_m':10}
        self.assertIn('Evidence does not identify exact build profile',b.runtime_gate(self.c,dict(violations=[]),clearance,support,qa,changed,'g'))
        self.assertIn('Evidence does not identify exact generated geometry',b.runtime_gate(self.c,dict(violations=[]),clearance,support,qa,self.profile,'other'))

    def test_named_contact_status_without_bounded_details_is_rejected(self):
        fp=fingerprint(self.c)
        clearance=dict(status='Verified static envelope with bounded retained-source junction contacts',candidate_fingerprint=fp)
        support=dict(status='Verified static generated geometry clearance',candidate_fingerprint=fp)
        qa=dict(verdict='Passed',candidate_fingerprint=fp)
        self.assertIn('Retained-source junction contact qualification incomplete',b.runtime_gate(self.c,dict(violations=[]),clearance,support,qa))

    def test_actual_crown_can_fail_fullwidth_while_centerline_stays_unchanged(self):
        route=copy.deepcopy(self.c)
        f=route['frames'][25];f['cross_section']=[f['left'],[f['position'][0],0,31],f['right']]
        result,_=surface_gate(route['frames'],self.a,self.b,self.profile)
        self.assertIn('max_strip_abs_grade',[x['constraint'] for x in result['violations']])
        self.assertIn('max_transverse_abs_crossfall',[x['constraint'] for x in result['violations']])

    def test_scene_overlay_preserves_every_accepted_scene_record(self):
        if not (b.BASE/'not_so_japan_toge.zip').exists():self.skipTest('Private baseline not materialized')
        files,geometry,surface,closure=b.overlay_for(self.c,self.profile,[self.a,self.b])
        self.assertEqual(closure['missing_child_files'],[])
        import zipfile
        with zipfile.ZipFile(b.BASE/'not_so_japan_toge.zip') as z:
            before=z.read(b.GROUP_PATH)
        self.assertTrue(files[b.GROUP_PATH].startswith(before.rstrip(b'\r\n')+b'\n'))
        self.assertEqual(closure['scene_records'],2432)
        self.assertEqual([r['collisionType'] for r in geometry['scene_records']],['Visible Mesh Final','None'])
        registry,bindings=b.register_additions(files,self.c,self.profile)
        self.assertEqual(len(bindings),3);registry.validate()

    def test_actual_all_incident_seam_faces_reject_interior_lip(self):
        path=ROOT/'reports/p30_planning02/conn_5e0e1e56d7608c906504.json'
        if not path.exists():self.skipTest('Private actual route not present')
        route=json.loads(path.read_text())
        ports=[dict(p,**p['world']) for p in json.loads((ROOT/'reports/p30_ports01/catalog.json').read_text())['ports']]
        a=next(p for p in ports if p['id']==route['from_port']);end=next(p for p in ports if p['id']==route['to_port'])
        verified,_=surface_gate(route['frames'],a,end,self.profile)
        self.assertFalse(verified['violations'])
        self.assertAlmostEqual(verified['joints'][1]['max_all_incident_top_face_normal_discontinuity_degrees'],.73176683247,places=5)
        f=route['frames'][-2]
        f['cross_section']=(np.array(f['cross_section'])+[0,0,.2]).tolist()
        rejected,_=surface_gate(route['frames'],a,end,self.profile)
        self.assertIn('seam_normal_discontinuity',[v['constraint'] for v in rejected['violations']])

if __name__=='__main__':unittest.main()
