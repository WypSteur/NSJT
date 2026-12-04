"""Successor guards exercise actual consumed evidence and boundary failures."""
from pathlib import Path
import json
import sys
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import p31s_runtime as r
from p31_storage_gate import GIB


class SuccessorGuards(unittest.TestCase):
    def test_independent_qa_cannot_be_empty_or_hide_missing_scope(self):
        for q in ({'verdict':'Passed','reviewed_toolchain':[]},
                  {'verdict':'Passed','reviewed_toolchain':[{'path':'unrelated','sha256':'pin'}]}):
            with self.assertRaisesRegex(ValueError,'exact required'):r.validate_qa(q)
        rows=[{'path':p,'sha256':'pin'} for p in r.QA_REQUIRED]
        with patch.object(r,'sha',return_value='changed'):
            with self.assertRaisesRegex(ValueError,'code changed'):r.validate_qa({'verdict':'Passed','reviewed_toolchain':rows})

    def test_consumed_session_rejected_before_expensive_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            evidence=Path(tmp);session=evidence/'session_crossing01';session.mkdir()
            plan=evidence/'plan.json';plan.write_text(json.dumps({'sessions':{'Crossing':str(session)}}))
            with patch.object(r,'EVIDENCE',evidence),patch.object(r,'PLAN',plan),patch.object(r,'verify_scope') as verify:
                with self.assertRaisesRegex(ValueError,'Consumed session'):r.preflight(plan,'Crossing')
            verify.assert_not_called()

    def test_profile_is_disjoint_D_location_and_old_plan_still_consumed(self):
        self.assertEqual(r.target_profile(),Path(r'D:\NotSoJapanToge_Runtime\connector01'))
        self.assertEqual(r.PREP.drive.upper(),'D:');self.assertEqual(r.EVIDENCE.drive.upper(),'D:')
        self.assertFalse(r.target_profile().exists(),'Runtime preparation must not create profile')
        old=r.load(ROOT/'reports/p31r0406_runtime01/plan.local.json')
        self.assertEqual(old['authorization'],{'Bootstrap':False,'Crossing':False})
        self.assertEqual(old['launch_budget'],{'Bootstrap':0,'Crossing':0})

    def test_capacity_rejects_actual_crash_even_with_D_profile(self):
        c=r.load(ROOT/'reports/p31r0406_runtime01/session_crossing01/native_context.local.json')
        p={'profile':str(r.target_profile()),'storage_policy':dict(r.POLICY),'package':{'size_bytes':578086629}}
        with patch.object(r.shutil,'disk_usage',side_effect=lambda d:SimpleNamespace(free=c['CFreeBytes'] if d.startswith('C:') else c['DFreeBytes'])):
            with self.assertRaisesRegex(ValueError,'Storage reserve failed'):r.capacity(p)
        with patch.object(r.shutil,'disk_usage',return_value=SimpleNamespace(free=10*GIB)):
            before=r.capacity(p);after=r.capacity(p,staged=True)
            self.assertEqual(before['required_free_bytes']['D:']-after['required_free_bytes']['D:'],578086629)
            self.assertFalse(after['staged_or_launched'])

    def test_archive_descriptor_passed_without_trimming_rows(self):
        rows=[{'path':'missing','sha256':'pin'},{'path':'present','sha256':'pin2'}]
        d={'path':'resolution','sha256':'digest','evidence_pins':{'qa':'pin'}}
        with patch.object(r,'verify_retention',return_value={'checked':2}) as verify:
            self.assertEqual(r.archive_check(rows,d),{'checked':2})
        verify.assert_called_once_with(rows,'resolution','digest',evidence_pins={'qa':'pin'})

    def test_prior_approval_cannot_authorize_successor(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);approval=folder/'approval.json';protected=folder/'protected.json';protected.write_text('{}')
            approval.write_text(json.dumps({'schema':'nsjt-p31r0406-approval-1','approved':True}))
            p={'authorization':{'Bootstrap':True},'launch_budget':{'Bootstrap':1},'approval_record':str(approval),
               'approval_record_sha256':r.sha(approval),'package':{'sha256':'package'},'logger':{'sha256':'helper'},
               'preparation_protected_snapshot':str(protected),'archive_resolution':{'sha256':'resolution'}}
            with self.assertRaisesRegex(ValueError,'Approval does not cover'):r.verify_approval(p,'Bootstrap')

    def test_actual_cache_write_failure_cannot_pass_collection(self):
        text=r.read_runtime_log(ROOT/'reports/p31r0406_runtime01/session_crossing01/runtime/beamng.log')
        self.assertIn('Unable to write final data',text)
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);session=folder/'session';session.mkdir();current=folder/'current';mods=current/'mods';mods.mkdir(parents=True)
            package=mods/'not_so_japan_toge.zip';package.write_bytes(b'fixture');logger=folder/'logger.lua';logger.write_bytes(b'fixture')
            for n in ('protected_before.local.json','protected_after.local.json'):(session/n).write_text('{}')
            plan=folder/'plan.json';plan.write_text(json.dumps({'sessions':{'Crossing':str(session)},'allowed_identical_byte_ini':'fixture',
                'effective_userpath':str(current),'package':{'destination':str(package),'sha256':r.sha(package)},
                'logger':{'destination':str(logger),'sha256':r.sha(logger)},'source_archives':[{}]*13,'retention':[]}))
            with patch.object(r,'PLAN',plan),patch.object(r,'verify_scope'),patch.object(r,'assert_protected'),patch.object(r,'read_runtime_log',return_value=text):
                result=r.collect(plan,'Crossing')
            self.assertIn('Native shape-cache write failure',result['test_failures'])
            self.assertIn('Required diagnostic start/final evidence incomplete',result['test_failures'])

    def test_source_equivalent_contract_and_package_reused(self):
        c=r.contract();self.assertEqual(c['mission'],'/levels/not_so_japan_toge/main.level.json')
        self.assertEqual([v['collisionType'] for v in c['instances']],['Visible Mesh Final','None'])
        self.assertEqual(c['diagnostic_placement_scope'],[])
        self.assertEqual(r.sha(r.BUILD/'not_so_japan_toge.zip'),'77fd6c91836803652e8bdb70140bb14896c12e0c1f79af3785c39beeac1d5de3')


if __name__=='__main__':unittest.main()
