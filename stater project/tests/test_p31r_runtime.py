"""Corrected native scope guards; no game or runtime-profile writes."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import p31r_runtime as r


class CorrectedRuntimeGuards(unittest.TestCase):
    def test_actual_repaired_package_and_independent_pins(self):
        result=r.validate_build()
        self.assertEqual(result['changed_package_members'],2)
        self.assertEqual(result['unchanged_package_members'],2028)
        self.assertEqual(Path(result['package_path']).parent,r.BUILD)

    def test_unreviewed_package_identity_rejected(self):
        with patch.object(r,'load',return_value={'package_sha256':'0'*64,'package_bytes':578086629}):
            with self.assertRaisesRegex(ValueError,'Unreviewed corrected'):r.validate_build()

    def test_actual_contract_is_one_level_and_two_unchanged_consumers(self):
        c=r.contract()
        self.assertEqual(c['mission'],'/levels/not_so_japan_toge/main.level.json')
        self.assertEqual(len(c['instances']),2)
        self.assertEqual([v['collisionType'] for v in c['instances']],['Visible Mesh Final','None'])
        self.assertEqual(c['diagnostic_placement_scope'],[])
        self.assertEqual(r.target_profile(),Path.home()/'BeamNG_P31R/connector01')

    def test_actual_native_error_survives_complete_new_protocol(self):
        text=(ROOT/'reports/p31_runtime01/session_crossing01/runtime/beamng.log').read_text(encoding='utf-8',errors='replace').replace('P31_','P31R_')
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);session=folder/'session';session.mkdir();current=folder/'current';mods=current/'mods';mods.mkdir(parents=True)
            package=mods/'not_so_japan_toge.zip';package.write_bytes(b'fixture');logger=folder/'logger.lua';logger.write_bytes(b'fixture')
            for n in ['protected_before.local.json','protected_after.local.json']:(session/n).write_text('{}')
            plan=folder/'plan.json'
            data={'sessions':{'Crossing':str(session)},'allowed_identical_byte_ini':'fixture.ini',
                  'effective_userpath':str(current),'package':{'destination':str(package),'sha256':r.sha(package)},
                  'logger':{'destination':str(logger),'sha256':r.sha(logger)},'source_archives':[{}]*13,'retention':[]}
            plan.write_text(json.dumps(data))
            with patch.object(r,'PLAN',plan),patch.object(r,'verify_scope'),patch.object(r,'assert_protected'),patch.object(r,'read_runtime_log',return_value=text):
                r.collect(plan,'Crossing')
            failures=json.loads((session/'integrity_closure.local.json').read_text())['test_failures']
            self.assertEqual(sum('invalid_shape_detail_levels:' in v for v in failures),2)
            self.assertFalse(any('diagnostic start/final' in v for v in failures))

    def test_old_approval_schema_does_not_authorize_successor(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);approval=folder/'approval.json';protected=folder/'protected.json';protected.write_text('{}')
            a={'schema':'nsjt-p31-approval-1','approved':True,'phases':list(r.PHASES),'profile':str(r.target_profile()),
               'package_sha256':'package','diagnostic_sha256':'helper','diagnostic_placement_scope':[],
               'continuous_crossing_without_teleport':True,'protected_snapshot_sha256':r.sha(protected)}
            approval.write_text(json.dumps(a))
            p={'authorization':{'Bootstrap':True},'launch_budget':{'Bootstrap':1},'approval_record':str(approval),
               'approval_record_sha256':r.sha(approval),'package':{'sha256':'package'},'logger':{'sha256':'helper'},
               'preparation_protected_snapshot':str(protected)}
            with self.assertRaisesRegex(ValueError,'Approval does not cover'):r.verify_approval(p,'Bootstrap')


if __name__=='__main__':unittest.main()
